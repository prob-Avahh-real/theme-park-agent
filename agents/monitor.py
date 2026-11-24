"""监控Agent - 实时监控园区状态"""
from typing import List, Dict, Optional
from datetime import datetime

from .base import BaseAgent, AgentRecommendation, AgentAction
from models import Park, Attraction, Zone, AttractionStatus


class MonitorAgent(BaseAgent):
    """监控Agent"""
    
    # 阈值配置
    HIGH_WAIT_THRESHOLD = 90          # 高等待时间阈值（分钟）
    CROWD_DENSITY_THRESHOLD = 40      # 高人流密度阈值（人/百平米）
    CAPACITY_WARNING_THRESHOLD = 0.85   # 容量预警阈值
    ATTRACTION_DOWN_THRESHOLD = 3     # 同时停运设施预警数量
    
    def __init__(self, park: Park):
        super().__init__(park, "monitor", "实时监控Agent")
        self.alerts: List[Dict] = []
        self.alert_history: List[Dict] = []
    
    def analyze(self) -> List[AgentRecommendation]:
        """分析园区状态并生成监控建议"""
        recommendations = []
        
        # 1. 检查高等待时间设施
        high_wait_recs = self._check_high_wait_times()
        recommendations.extend(high_wait_recs)
        
        # 2. 检查区域拥挤度
        crowd_recs = self._check_crowd_density()
        recommendations.extend(crowd_recs)
        
        # 3. 检查设施停运情况
        down_recs = self._check_attraction_status()
        recommendations.extend(down_recs)
        
        # 4. 检查园区整体容量
        capacity_rec = self._check_park_capacity()
        if capacity_rec:
            recommendations.append(capacity_rec)
        
        # 5. 识别热点瓶颈
        bottleneck_recs = self._identify_bottlenecks()
        recommendations.extend(bottleneck_recs)
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.priority, reverse=True)
        
        return recommendations
    
    def _check_high_wait_times(self) -> List[AgentRecommendation]:
        """检查高等待时间设施"""
        recommendations = []
        
        high_wait_atts = [
            att for att in self.park.attractions.values()
            if att.current_wait_time > self.HIGH_WAIT_THRESHOLD
        ]
        
        if len(high_wait_atts) >= 3:
            # 多个设施高等待 - 系统级问题
            avg_wait = sum(a.current_wait_time for a in high_wait_atts) / len(high_wait_atts)
            
            rec = AgentRecommendation(
                recommendation_type="high_wait_system",
                title="多处设施等待时间过长",
                description=f"当前有{len(high_wait_atts)}个设施等待时间超过{self.HIGH_WAIT_THRESHOLD}分钟，"
                           f"平均等待时间{avg_wait:.0f}分钟。建议启动客流分流措施。",
                priority=5 if avg_wait > 120 else 4,
                metrics={
                    "affected_attractions": len(high_wait_atts),
                    "avg_wait_time": round(avg_wait, 1),
                    "max_wait_time": max(a.current_wait_time for a in high_wait_atts),
                },
                actions=[
                    AgentAction(
                        action_type="distribute_crowd",
                        target="park",
                        parameters={"strategy": "activate_alternative_routes"},
                        priority=5,
                        reason="分散高等待区域客流"
                    ),
                    AgentAction(
                        action_type="increase_capacity",
                        target="high_wait_attractions",
                        parameters={"method": "add_vehicles_or_staff"},
                        priority=4,
                        reason="提升高等待设施运力"
                    )
                ]
            )
            recommendations.append(rec)
        
        # 单个设施超高等待
        for att in high_wait_atts:
            if att.current_wait_time > 120:
                rec = AgentRecommendation(
                    recommendation_type="extreme_wait",
                    title=f"{att.name} 等待时间过长",
                    description=f"{att.name}当前等待时间{att.current_wait_time}分钟，"
                               f"队列长度约{att.queue_length}人。建议启动虚拟排队或限流。",
                    priority=5,
                    metrics={
                        "attraction": att.name,
                        "wait_time": att.current_wait_time,
                        "queue_length": att.queue_length,
                    },
                    actions=[
                        AgentAction(
                            action_type="virtual_queue",
                            target=att.id,
                            parameters={"return_time_buffer": 30},
                            priority=5,
                            reason="启动虚拟排队缓解现场压力"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _check_crowd_density(self) -> List[AgentRecommendation]:
        """检查区域拥挤度"""
        recommendations = []
        
        crowded_zones = [
            zone for zone in self.park.zones.values()
            if zone.density > self.CROWD_DENSITY_THRESHOLD or zone.is_overcrowded()
        ]
        
        for zone in crowded_zones:
            congestion_level = zone.get_congestion_level()
            
            if congestion_level >= 3:  # 拥堵
                rec = AgentRecommendation(
                    recommendation_type="zone_congestion",
                    title=f"{zone.name} 区域严重拥堵",
                    description=f"{zone.name}当前游客数{zone.current_visitors}人，"
                               f"密度{zone.density:.1f}人/百平米，已达到拥堵级别。"
                               f"建议立即采取限流措施并引导游客前往其他区域。",
                    priority=5,
                    metrics={
                        "zone": zone.name,
                        "visitors": zone.current_visitors,
                        "density": round(zone.density, 2),
                        "congestion_level": congestion_level,
                    },
                    actions=[
                        AgentAction(
                            action_type="zone_limit",
                            target=zone.id,
                            parameters={"limit_type": "entry_restriction"},
                            priority=5,
                            reason="限制进入拥堵区域"
                        ),
                        AgentAction(
                            action_type="redirect",
                            target="visitors",
                            parameters={
                                "from_zone": zone.id,
                                "suggest_alternatives": True
                            },
                            priority=4,
                            reason="引导游客前往其他区域"
                        )
                    ]
                )
                recommendations.append(rec)
            elif congestion_level == 2:  # 拥挤
                rec = AgentRecommendation(
                    recommendation_type="zone_crowded",
                    title=f"{zone.name} 区域人流拥挤",
                    description=f"{zone.name}当前密度{zone.density:.1f}人/百平米，处于拥挤状态。",
                    priority=3,
                    metrics={
                        "zone": zone.name,
                        "visitors": zone.current_visitors,
                        "density": round(zone.density, 2),
                    },
                    actions=[
                        AgentAction(
                            action_type="redirect",
                            target="visitors",
                            parameters={"from_zone": zone.id},
                            priority=3,
                            reason="轻度引导分流"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _check_attraction_status(self) -> List[AgentRecommendation]:
        """检查设施停运情况"""
        recommendations = []
        
        down_attractions = [
            att for att in self.park.attractions.values()
            if att.status in [AttractionStatus.CLOSED, AttractionStatus.MAINTENANCE, 
                             AttractionStatus.TEMPORARY_STOP]
        ]
        
        if len(down_attractions) >= self.ATTRACTION_DOWN_THRESHOLD:
            # 多个设施停运
            rec = AgentRecommendation(
                recommendation_type="multiple_down",
                title=f"{len(down_attractions)}个设施当前停运",
                description=f"当前有{len(down_attractions)}个设施处于非运营状态，"
                           f"可能影响整体接待能力。建议评估是否需要调整运营策略。",
                priority=4,
                metrics={
                    "down_count": len(down_attractions),
                    "down_attractions": [a.name for a in down_attractions],
                    "total_attractions": len(self.park.attractions),
                },
                actions=[
                    AgentAction(
                        action_type="assess_impact",
                        target="park",
                        parameters={"down_attractions": [a.id for a in down_attractions]},
                        priority=4,
                        reason="评估停运影响"
                    )
                ]
            )
            recommendations.append(rec)
        
        # 停运的热门设施（特别关注）
        for att in down_attractions:
            if att.current_wait_time > 60:  # 之前是高人气
                rec = AgentRecommendation(
                    recommendation_type="popular_down",
                    title=f"热门设施 {att.name} 停运",
                    description=f"高人气设施{att.name}当前停运，可能导致客流转移至其他设施，"
                               f"加剧其他区域拥挤。",
                    priority=4,
                    metrics={
                        "attraction": att.name,
                        "status": att.status.value,
                    },
                    actions=[
                        AgentAction(
                            action_type="monitor_redirect",
                            target="other_attractions",
                            parameters={"affected_by": att.id},
                            priority=3,
                            reason="监控客流转移情况"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _check_park_capacity(self) -> Optional[AgentRecommendation]:
        """检查园区整体容量"""
        utilization = self.park.current_visitors / self.park.max_capacity
        
        if utilization > self.CAPACITY_WARNING_THRESHOLD:
            return AgentRecommendation(
                recommendation_type="park_capacity",
                title="园区接近最大承载量",
                description=f"当前在园人数{self.park.current_visitors}人，"
                           f"达到最大容量{self.park.max_capacity}的{utilization*100:.1f}%。"
                           f"建议考虑限流措施。",
                priority=5 if utilization > 0.95 else 4,
                metrics={
                    "current_visitors": self.park.current_visitors,
                    "max_capacity": self.park.max_capacity,
                    "utilization": round(utilization, 3),
                },
                actions=[
                    AgentAction(
                        action_type="entry_limit",
                        target="park_entrance",
                        parameters={"limit_type": "pause_entry"},
                        priority=5 if utilization > 0.95 else 4,
                        reason="限制入园人数"
                    )
                ]
            )
        return None
    
    def _identify_bottlenecks(self) -> List[AgentRecommendation]:
        """识别瓶颈区域"""
        recommendations = []
        
        # 找出连续多个高等待时间的区域
        for zone_id, zone in self.park.zones.items():
            zone_attractions = [
                self.park.attractions[a_id] for a_id in zone.attractions
                if a_id in self.park.attractions
            ]
            
            if len(zone_attractions) >= 2:
                high_wait_count = sum(1 for a in zone_attractions 
                                      if a.current_wait_time > 60)
                
                if high_wait_count >= len(zone_attractions) * 0.5:
                    rec = AgentRecommendation(
                        recommendation_type="zone_bottleneck",
                        title=f"{zone.name} 成为瓶颈区域",
                        description=f"{zone.name}内{len(zone_attractions)}个设施中"
                                   f"{high_wait_count}个等待时间超过60分钟，"
                                   f"形成区域瓶颈。",
                        priority=4,
                        metrics={
                            "zone": zone.name,
                            "total_attractions": len(zone_attractions),
                            "high_wait_count": high_wait_count,
                        },
                        actions=[
                            AgentAction(
                                action_type="bypass_route",
                                target=zone_id,
                                parameters={"suggest_alternative_zones": True},
                                priority=4,
                                reason="建议游客绕行瓶颈区域"
                            )
                        ]
                    )
                    recommendations.append(rec)
        
        return recommendations
    
    def execute_action(self, action: AgentAction) -> bool:
        """执行监控相关的动作"""
        # 监控Agent主要提供建议，不直接执行物理动作
        # 记录动作日志
        self.alert_history.append({
            "timestamp": datetime.now().isoformat(),
            "action": action.action_type,
            "target": action.target,
            "parameters": action.parameters,
        })
        return True
    
    def get_heatmap_data(self) -> Dict:
        """获取热力图数据"""
        return {
            "zones": {
                zone_id: {
                    "name": zone.name,
                    "x": zone.position_x,
                    "y": zone.position_y,
                    "density": zone.density,
                    "visitors": zone.current_visitors,
                    "level": zone.get_congestion_level(),
                }
                for zone_id, zone in self.park.zones.items()
            },
            "attractions": {
                att_id: {
                    "name": att.name,
                    "x": att.position_x,
                    "y": att.position_y,
                    "wait_time": att.current_wait_time,
                    "status": att.status.value,
                }
                for att_id, att in self.park.attractions.items()
            }
        }
    
    def get_current_alerts(self) -> List[Dict]:
        """获取当前活跃预警"""
        return [
            {
                "type": rec.recommendation_type,
                "title": rec.title,
                "priority": rec.priority,
                "description": rec.description,
            }
            for rec in self.recommendations
            if rec.priority >= 4
        ]
