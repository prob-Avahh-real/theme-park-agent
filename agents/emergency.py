"""应急Agent - 处理突发事件和应急响应"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from enum import Enum

from .base import BaseAgent, AgentRecommendation, AgentAction
from models import Park, Attraction, Zone, AttractionStatus


class EmergencyLevel(str, Enum):
    """应急级别"""
    LOW = "low"           # 低级 - 一般事件
    MEDIUM = "medium"     # 中级 - 需要关注
    HIGH = "high"         # 高级 - 需要响应
    CRITICAL = "critical" # 紧急 - 立即响应


class EmergencyAgent(BaseAgent):
    """应急Agent - 处理突发事件"""
    
    # 应急阈值
    CRITICAL_CAPACITY = 0.98    # 临界容量
    EVACUATION_DENSITY = 80     # 疏散密度阈值
    
    def __init__(self, park: Park):
        super().__init__(park, "emergency", "应急响应Agent")
        self.emergency_history: List[Dict] = []
        self.active_emergencies: List[Dict] = []
        self.evacuation_plans: Dict[str, Dict] = {}
    
    def analyze(self) -> List[AgentRecommendation]:
        """分析并生成应急响应建议"""
        recommendations = []
        
        # 1. 检查是否需要启动疏散
        evacuation_recs = self._check_evacuation_need()
        recommendations.extend(evacuation_recs)
        
        # 2. 检查设施故障应急
        failure_recs = self._check_attraction_failures()
        recommendations.extend(failure_recs)
        
        # 3. 检查容量超限应急
        capacity_recs = self._check_capacity_emergency()
        recommendations.extend(capacity_recs)
        
        # 4. 检查天气/环境应急
        weather_recs = self._check_environmental_risks()
        recommendations.extend(weather_recs)
        
        # 按优先级排序（紧急事件优先）
        recommendations.sort(key=lambda x: x.priority, reverse=True)
        
        return recommendations
    
    def _check_evacuation_need(self) -> List[AgentRecommendation]:
        """检查是否需要启动疏散"""
        recommendations = []
        
        # 检查各区域密度
        for zone_id, zone in self.park.zones.items():
            if zone.density > self.EVACUATION_DENSITY:
                # 该区域需要疏散
                evacuation_plan = self._generate_evacuation_plan(zone_id)
                
                rec = AgentRecommendation(
                    recommendation_type="evacuation",
                    title=f"【紧急】启动 {zone.name} 区域疏散",
                    description=f"{zone.name}区域密度已达{zone.density:.1f}人/百平米，"
                               f"超过安全阈值{self.EVACUATION_DENSITY}。"
                               f"必须立即启动疏散程序。建议疏散至"
                               f"{', '.join(evacuation_plan['safe_zones'])}。",
                    priority=5,
                    metrics={
                        "zone": zone.name,
                        "current_density": zone.density,
                        "threshold": self.EVACUATION_DENSITY,
                        "affected_visitors": zone.current_visitors,
                        "safe_zones": evacuation_plan["safe_zones"],
                    },
                    actions=[
                        AgentAction(
                            action_type="initiate_evacuation",
                            target=zone_id,
                            parameters=evacuation_plan,
                            priority=5,
                            reason="区域密度超限，需紧急疏散"
                        ),
                        AgentAction(
                            action_type="alert_security",
                            target="security_team",
                            parameters={
                                "level": EmergencyLevel.CRITICAL,
                                "location": zone_id,
                            },
                            priority=5,
                            reason="通知安保人员协助疏散"
                        )
                    ]
                )
                recommendations.append(rec)
                
                # 记录活跃应急
                self.active_emergencies.append({
                    "type": "evacuation",
                    "zone": zone_id,
                    "started_at": datetime.now().isoformat(),
                    "status": "active",
                })
        
        return recommendations
    
    def _generate_evacuation_plan(self, zone_id: str) -> Dict:
        """生成疏散计划"""
        zone = self.park.zones.get(zone_id)
        if not zone:
            return {}
        
        # 找出安全的疏散目标区域
        safe_zones = []
        for z_id, z in self.park.zones.items():
            if z_id != zone_id and z.density < 30:  # 低密度区域
                # 计算距离
                _, distance = self.park.get_shortest_path(zone_id, z_id)
                safe_zones.append({
                    "id": z_id,
                    "name": z.name,
                    "distance": distance,
                    "capacity": z.max_capacity - z.current_visitors,
                })
        
        # 按距离排序
        safe_zones.sort(key=lambda x: x["distance"])
        
        # 生成疏散路线
        evacuation_routes = []
        for target in safe_zones[:2]:  # 使用最近的2个安全区域
            path, _ = self.park.get_shortest_path(zone_id, target["id"])
            evacuation_routes.append({
                "to_zone": target["name"],
                "path": path,
                "estimated_time": len(path) * 2,  # 2分钟每段
            })
        
        return {
            "from_zone": zone.name,
            "safe_zones": [z["name"] for z in safe_zones[:3]],
            "evacuation_routes": evacuation_routes,
            "estimated_duration": 15,  # 预计疏散时间15分钟
        }
    
    def _check_attraction_failures(self) -> List[AgentRecommendation]:
        """检查设施故障并生成应急建议"""
        recommendations = []
        
        # 检查正在运行的设施突然故障
        recent_failures = [
            att for att in self.park.attractions.values()
            if att.status == AttractionStatus.TEMPORARY_STOP
        ]
        
        for att in recent_failures:
            # 检查该设施是否有大量游客滞留
            if att.queue_length > 100:
                rec = AgentRecommendation(
                    recommendation_type="ride_failure",
                    title=f"【应急】{att.name} 设施故障，游客滞留",
                    description=f"{att.name}发生临时故障，"
                               f"现场滞留约{att.queue_length}名游客。"
                               f"需要立即安排疏散并安抚游客。",
                    priority=5,
                    metrics={
                        "attraction": att.name,
                        "queue_length": att.queue_length,
                        "estimated_affected": att.queue_length,
                    },
                    actions=[
                        AgentAction(
                            action_type="evacuate_queue",
                            target=att.id,
                            parameters={
                                "method": "controlled_exit",
                                "staff_required": 5,
                            },
                            priority=5,
                            reason="疏散滞留游客"
                        ),
                        AgentAction(
                            action_type="issue_compensation",
                            target="guest_services",
                            parameters={
                                "affected_attraction": att.id,
                                "compensation_type": "fastpass",
                            },
                            priority=4,
                            reason="提供补偿方案"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _check_capacity_emergency(self) -> List[AgentRecommendation]:
        """检查容量超限紧急情况"""
        recommendations = []
        
        utilization = self.park.current_visitors / self.park.max_capacity
        
        if utilization > self.CRITICAL_CAPACITY:
            rec = AgentRecommendation(
                recommendation_type="capacity_critical",
                title="【紧急】园区达到临界容量",
                description=f"园区当前承载量已达{utilization*100:.1f}%，"
                           f"超过临界值{self.CRITICAL_CAPACITY*100:.0f}%。"
                           f"必须立即采取限流措施，停止游客入园。",
                priority=5,
                metrics={
                    "current_visitors": self.park.current_visitors,
                    "max_capacity": self.park.max_capacity,
                    "utilization": round(utilization, 3),
                },
                actions=[
                    AgentAction(
                        action_type="halt_entry",
                        target="park_entrance",
                        parameters={
                            "reason": "critical_capacity",
                            "message": "园区已达最大承载量，请稍后再入园",
                        },
                        priority=5,
                        reason="停止入园"
                    ),
                    AgentAction(
                        action_type="alert_management",
                        target="park_management",
                        parameters={
                            "level": EmergencyLevel.CRITICAL,
                            "situation": "capacity_overflow",
                        },
                        priority=5,
                        reason="通知管理层"
                    )
                ]
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _check_environmental_risks(self) -> List[AgentRecommendation]:
        """检查环境风险"""
        recommendations = []
        
        # 模拟天气变化影响
        # 实际系统中会从天气API获取数据
        
        # 假设检测到即将降雨
        outdoor_attractions = [
            att for att in self.park.attractions.values()
            if att.type in ["coaster", "water_ride", "carousel"] 
            and att.status == AttractionStatus.OPERATING
        ]
        
        if len(outdoor_attractions) >= 3:
            # 建议关闭室外设施
            rec = AgentRecommendation(
                recommendation_type="weather_alert",
                title="【预警】天气变化，准备关闭室外设施",
                description=f"检测到天气变化风险，建议准备关闭{len(outdoor_attractions)}个室外设施。"
                           f"需提前通知游客并引导至室内项目。",
                priority=3,
                metrics={
                    "affected_attractions": len(outdoor_attractions),
                    "outdoor_names": [a.name for a in outdoor_attractions[:5]],
                },
                actions=[
                    AgentAction(
                        action_type="prepare_closure",
                        target="outdoor_attractions",
                        parameters={
                            "attractions": [a.id for a in outdoor_attractions],
                            "reason": "weather",
                        },
                        priority=3,
                        reason="天气应急准备"
                    ),
                    AgentAction(
                        action_type="activate_indoor_routes",
                        target="planner_agent",
                        parameters={
                            "priority": "indoor_only",
                        },
                        priority=3,
                        reason="激活室内路线"
                    )
                ]
            )
            recommendations.append(rec)
        
        return recommendations
    
    def execute_action(self, action: AgentAction) -> bool:
        """执行应急相关的动作"""
        if action.action_type == "initiate_evacuation":
            # 记录应急事件
            emergency_record = {
                "timestamp": datetime.now().isoformat(),
                "type": "evacuation",
                "target": action.target,
                "parameters": action.parameters,
            }
            self.emergency_history.append(emergency_record)
            
            # 存储疏散计划
            self.evacuation_plans[action.target] = action.parameters
            
            return True
        
        elif action.action_type == "halt_entry":
            # 记录限流措施
            self.emergency_history.append({
                "timestamp": datetime.now().isoformat(),
                "type": "entry_halt",
                "reason": action.parameters.get("reason"),
            })
            return True
        
        elif action.action_type == "evacuate_queue":
            att = self.park.attractions.get(action.target)
            if att:
                # 清空队列
                att.queue_length = 0
                att.current_wait_time = 0
                
                self.emergency_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "queue_evacuation",
                    "attraction": action.target,
                })
            return True
        
        return False
    
    def get_emergency_status(self) -> Dict:
        """获取应急状态汇总"""
        return {
            "active_emergencies": len(self.active_emergencies),
            "total_today": len(self.emergency_history),
            "evacuation_plans_active": len(self.evacuation_plans),
            "recent_events": self.emergency_history[-5:] if self.emergency_history else [],
        }
    
    def resolve_emergency(self, emergency_type: str, target: str) -> bool:
        """解决应急事件"""
        # 从活跃列表中移除
        self.active_emergencies = [
            e for e in self.active_emergencies
            if not (e["type"] == emergency_type and e["zone"] == target)
        ]
        
        # 如果疏散完成，移除疏散计划
        if emergency_type == "evacuation" and target in self.evacuation_plans:
            del self.evacuation_plans[target]
        
        return True
