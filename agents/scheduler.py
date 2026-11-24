"""调度Agent - 设施运力调度优化"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import math

from .base import BaseAgent, AgentRecommendation, AgentAction
from models import Park, Attraction, AttractionStatus


class SchedulerAgent(BaseAgent):
    """设施调度Agent - 优化设施运力和运营策略"""
    
    def __init__(self, park: Park):
        super().__init__(park, "scheduler", "设施调度Agent")
        self.schedule_changes: List[Dict] = []  # 调度变更历史
        self.capacity_adjustments: Dict[str, int] = {}  # 容量调整记录
    
    def analyze(self) -> List[AgentRecommendation]:
        """分析并提出调度优化建议"""
        recommendations = []
        
        # 1. 检查运力不足设施，提出增加运力建议
        capacity_recs = self._analyze_capacity_needs()
        recommendations.extend(capacity_recs)
        
        # 2. 分析低需求设施，提出减运建议
        reduce_recs = self._analyze_capacity_reduction()
        recommendations.extend(reduce_recs)
        
        # 3. 检查运营时间安排优化
        schedule_recs = self._analyze_schedule_optimization()
        recommendations.extend(schedule_recs)
        
        # 4. 员工调配建议
        staff_recs = self._analyze_staff_allocation()
        recommendations.extend(staff_recs)
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.priority, reverse=True)
        
        return recommendations
    
    def _analyze_capacity_needs(self) -> List[AgentRecommendation]:
        """分析需要增加运力的设施"""
        recommendations = []
        
        for att_id, att in self.park.attractions.items():
            if att.status != AttractionStatus.OPERATING:
                continue
            
            # 计算当前利用率
            utilization = att.get_utilization()
            wait_time = att.current_wait_time
            
            # 判断是否需要增加运力
            if wait_time > 90 and utilization > 0.8:
                # 计算建议增加的运力
                recommended_increase = self._calculate_capacity_increase(att)
                
                rec = AgentRecommendation(
                    recommendation_type="increase_capacity",
                    title=f"增加 {att.name} 运力",
                    description=f"{att.name}当前等待{wait_time}分钟，利用率{utilization*100:.1f}%。"
                               f"建议增加运力{recommended_increase['vehicles']}辆车次或"
                               f"{recommended_increase['staff']}名操作人员。"
                               f"预计可将等待时间降至{recommended_increase['predicted_wait']}分钟。",
                    priority=5 if wait_time > 120 else 4,
                    metrics={
                        "attraction": att.name,
                        "current_wait": wait_time,
                        "utilization": round(utilization, 2),
                        "suggested_vehicles": recommended_increase["vehicles"],
                        "suggested_staff": recommended_increase["staff"],
                        "predicted_wait": recommended_increase["predicted_wait"],
                    },
                    actions=[
                        AgentAction(
                            action_type="add_vehicles",
                            target=att_id,
                            parameters={
                                "count": recommended_increase["vehicles"],
                                "reason": "high_wait_time",
                            },
                            priority=5 if wait_time > 120 else 4,
                            reason="减少等待时间"
                        ),
                        AgentAction(
                            action_type="add_staff",
                            target=att_id,
                            parameters={
                                "count": recommended_increase["staff"],
                                "role": "operator",
                            },
                            priority=4,
                            reason="提升运营效率"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _calculate_capacity_increase(self, att: Attraction) -> Dict:
        """计算建议的运力增加量"""
        current_capacity = att.capacity
        current_wait = att.current_wait_time
        
        # 目标等待时间：60分钟
        target_wait = 60
        
        # 需要的容量 = 当前容量 * (当前等待 / 目标等待)
        needed_capacity = current_capacity * (current_wait / target_wait)
        capacity_increase = needed_capacity - current_capacity
        
        # 转换为实际建议
        vehicles = max(1, int(capacity_increase / 20))  # 假设每辆车约20人/小时
        staff = max(1, int(vehicles * 0.5))  # 每2辆车配1人
        
        predicted_wait = int(current_wait * (current_capacity / needed_capacity))
        
        return {
            "vehicles": vehicles,
            "staff": staff,
            "predicted_wait": predicted_wait,
            "capacity_increase": int(capacity_increase),
        }
    
    def _analyze_capacity_reduction(self) -> List[AgentRecommendation]:
        """分析可以减少运力的设施"""
        recommendations = []
        
        for att_id, att in self.park.attractions.items():
            if att.status != AttractionStatus.OPERATING:
                continue
            
            utilization = att.get_utilization()
            wait_time = att.current_wait_time
            
            # 低利用率且等待时间短
            if utilization < 0.3 and wait_time < 15:
                rec = AgentRecommendation(
                    recommendation_type="reduce_capacity",
                    title=f"优化 {att.name} 运力配置",
                    description=f"{att.name}当前利用率仅{utilization*100:.1f}%，等待时间{wait_time}分钟。"
                               f"建议适当减少运力配置，将资源调配至其他高需求设施。",
                    priority=2,
                    metrics={
                        "attraction": att.name,
                        "utilization": round(utilization, 2),
                        "current_wait": wait_time,
                        "potential_savings": "20-30%运力",
                    },
                    actions=[
                        AgentAction(
                            action_type="reduce_vehicles",
                            target=att_id,
                            parameters={
                                "reduction_pct": 0.25,
                                "reason": "low_demand",
                            },
                            priority=2,
                            reason="优化资源配置"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _analyze_schedule_optimization(self) -> List[AgentRecommendation]:
        """分析运营时间安排优化"""
        recommendations = []
        
        # 分析设施开放时间的合理性
        current_hour = datetime.now().hour
        
        # 检查是否有设施应该在此时段延长开放
        for att_id, att in self.park.attractions.items():
            if att.status == AttractionStatus.CLOSED:
                # 检查是否应该开放
                zone = self.park.zones.get(att.zone_id)
                if zone and zone.get_congestion_level() >= 2:
                    # 该区域拥挤，此设施可以分流
                    rec = AgentRecommendation(
                        recommendation_type="extend_hours",
                        title=f"提前开放 {att.name}",
                        description=f"{att.name}当前关闭，但所属{zone.name}区域拥挤。"
                                   f"建议提前开放该设施以分散客流。",
                        priority=4,
                        metrics={
                            "attraction": att.name,
                            "zone": zone.name,
                            "zone_congestion": zone.get_congestion_level(),
                        },
                        actions=[
                            AgentAction(
                                action_type="open_early",
                                target=att_id,
                                parameters={
                                    "delay_minutes": 0,
                                    "staff_check": True,
                                },
                                priority=4,
                                reason="分流拥挤区域"
                            )
                        ]
                    )
                    recommendations.append(rec)
        
        return recommendations
    
    def _analyze_staff_allocation(self) -> List[AgentRecommendation]:
        """分析员工调配建议"""
        recommendations = []
        
        # 找出高需求区域
        high_demand_zones = [
            zone for zone in self.park.zones.values()
            if zone.get_congestion_level() >= 2
        ]
        
        # 找出低需求区域
        low_demand_zones = [
            zone for zone in self.park.zones.values()
            if zone.get_congestion_level() <= 1
        ]
        
        if high_demand_zones and low_demand_zones:
            # 建议从低需求区域调配员工至高需求区域
            source_zone = low_demand_zones[0]
            target_zone = high_demand_zones[0]
            
            rec = AgentRecommendation(
                recommendation_type="staff_reallocation",
                title="员工区域调配建议",
                description=f"建议将部分员工从{source_zone.name}（畅通）"
                           f"调配至{target_zone.name}（拥挤）。"
                           f"预计可提升目标区域服务效率20%。",
                priority=3,
                metrics={
                    "source_zone": source_zone.name,
                    "target_zone": target_zone.name,
                    "source_congestion": source_zone.get_congestion_level(),
                    "target_congestion": target_zone.get_congestion_level(),
                    "suggested_count": 3,
                },
                actions=[
                    AgentAction(
                        action_type="reallocate_staff",
                        target="staff_pool",
                        parameters={
                            "from_zone": source_zone.id,
                            "to_zone": target_zone.id,
                            "count": 3,
                            "roles": ["queue_management", "guest_services"],
                        },
                        priority=3,
                        reason="平衡区域服务能力"
                    )
                ]
            )
            recommendations.append(rec)
        
        return recommendations
    
    def execute_action(self, action: AgentAction) -> bool:
        """执行调度相关的动作"""
        if action.action_type in ["add_vehicles", "reduce_vehicles"]:
            # 记录运力调整
            adjustment = {
                "timestamp": datetime.now().isoformat(),
                "type": action.action_type,
                "target": action.target,
                "parameters": action.parameters,
            }
            self.schedule_changes.append(adjustment)
            
            # 模拟运力调整效果
            att = self.park.attractions.get(action.target)
            if att:
                if action.action_type == "add_vehicles":
                    count = action.parameters.get("count", 1)
                    att.capacity += count * 20  # 每辆车约20人/小时
                elif action.action_type == "reduce_vehicles":
                    reduction = action.parameters.get("reduction_pct", 0.2)
                    att.capacity = int(att.capacity * (1 - reduction))
            
            return True
        
        elif action.action_type == "open_early":
            att = self.park.attractions.get(action.target)
            if att:
                att.status = AttractionStatus.OPERATING
                self.schedule_changes.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "early_open",
                    "attraction": action.target,
                })
            return True
        
        return False
    
    def get_schedule_summary(self) -> Dict:
        """获取调度汇总信息"""
        operating_count = sum(
            1 for a in self.park.attractions.values()
            if a.status == AttractionStatus.OPERATING
        )
        
        total_capacity = sum(
            a.capacity for a in self.park.attractions.values()
            if a.status == AttractionStatus.OPERATING
        )
        
        return {
            "operating_attractions": operating_count,
            "total_attractions": len(self.park.attractions),
            "total_capacity": total_capacity,
            "schedule_changes_today": len(self.schedule_changes),
            "capacity_adjustments": self.capacity_adjustments,
        }
