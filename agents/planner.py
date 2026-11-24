"""规划Agent - 游客动线规划"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import heapq

from .base import BaseAgent, AgentRecommendation, AgentAction
from models import Park, Attraction, AttractionStatus


class PlannerAgent(BaseAgent):
    """动线规划Agent - 优化游客流动"""
    
    def __init__(self, park: Park):
        super().__init__(park, "planner", "动线规划Agent")
        self.active_routes: Dict[str, List[str]] = {}  # 推荐的活跃路线
        self.route_history: List[Dict] = []
    
    def analyze(self) -> List[AgentRecommendation]:
        """分析并提出动线优化建议"""
        recommendations = []
        
        # 1. 分析当前园区瓶颈，提出绕行建议
        bypass_recs = self._analyze_bypass_routes()
        recommendations.extend(bypass_recs)
        
        # 2. 分析低利用率设施，提出引流建议
        redirect_recs = self._analyze_low_utilization()
        recommendations.extend(redirect_recs)
        
        # 3. 分析最优动线策略
        flow_recs = self._analyze_optimal_flow()
        recommendations.extend(flow_recs)
        
        # 4. 动态路径推荐（基于实时状态）
        dynamic_recs = self._generate_dynamic_routes()
        recommendations.extend(dynamic_recs)
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.priority, reverse=True)
        
        return recommendations
    
    def _analyze_bypass_routes(self) -> List[AgentRecommendation]:
        """分析并生成绕行路线建议"""
        recommendations = []
        
        # 找出高拥堵区域
        congested_zones = [
            zone for zone in self.park.zones.values()
            if zone.get_congestion_level() >= 2
        ]
        
        if len(congested_zones) >= 2:
            # 多个区域拥堵，需要整体绕行策略
            bypass_zones = self._find_bypass_zones(congested_zones)
            
            if bypass_zones:
                rec = AgentRecommendation(
                    recommendation_type="bypass_strategy",
                    title="启用园区绕行动线",
                    description=f"检测到{len(congested_zones)}个区域拥堵，"
                               f"建议启动绕行动线，引导游客通过{bypass_zones[0]['name']}等区域。",
                    priority=4,
                    metrics={
                        "congested_zones": [z.name for z in congested_zones],
                        "suggested_bypass": [z["name"] for z in bypass_zones],
                    },
                    actions=[
                        AgentAction(
                            action_type="activate_bypass",
                            target="park",
                            parameters={
                                "bypass_zones": [z["id"] for z in bypass_zones],
                                "avoid_zones": [z.id for z in congested_zones],
                            },
                            priority=4,
                            reason="分散拥堵区域客流"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _find_bypass_zones(self, congested_zones: List) -> List[Dict]:
        """找到可以作为绕行的低拥堵区域"""
        bypass_candidates = []
        
        for zone_id, zone in self.park.zones.items():
            if zone not in congested_zones and zone.get_congestion_level() <= 1:
                # 计算该区域的吸引力
                attractions = [self.park.attractions[a] for a in zone.attractions 
                              if a in self.park.attractions]
                avg_wait = sum(a.current_wait_time for a in attractions) / len(attractions) if attractions else 999
                
                bypass_candidates.append({
                    "id": zone_id,
                    "name": zone.name,
                    "congestion": zone.get_congestion_level(),
                    "avg_wait": avg_wait,
                    "score": 100 - zone.density - avg_wait,  # 综合评分
                })
        
        # 按评分排序
        bypass_candidates.sort(key=lambda x: x["score"], reverse=True)
        return bypass_candidates[:2]  # 返回前2个
    
    def _analyze_low_utilization(self) -> List[AgentRecommendation]:
        """分析低利用率设施，提出引流建议"""
        recommendations = []
        
        # 找出利用率低的设施
        low_util_atts = [
            att for att in self.park.attractions.values()
            if att.get_utilization() < 0.3 and att.status == AttractionStatus.OPERATING
        ]
        
        # 找出高等待时间的设施
        high_wait_atts = [
            att for att in self.park.attractions.values()
            if att.current_wait_time > 60
        ]
        
        if low_util_atts and high_wait_atts:
            # 可以将高等待设施的游客引导至低利用率设施
            
            for low_att in low_util_atts[:2]:  # 处理前2个
                best_match = None
                best_score = 0
                
                for high_att in high_wait_atts:
                    # 相似度评分：类型相同或刺激程度相近
                    score = 0
                    if low_att.type == high_att.type:
                        score += 30
                    if abs(low_att.thrill_level - high_att.thrill_level) <= 1:
                        score += 20
                    
                    # 距离惩罚
                    _, distance = self.park.get_shortest_path(low_att.zone_id, high_att.zone_id)
                    score -= distance * 5
                    
                    if score > best_score:
                        best_score = score
                        best_match = high_att
                
                if best_match:
                    rec = AgentRecommendation(
                        recommendation_type="redirect_to_low_util",
                        title=f"引导游客从 {best_match.name} 至 {low_att.name}",
                        description=f"{best_match.name}当前等待{best_match.current_wait_time}分钟，"
                                   f"而{low_att.name}仅需{low_att.current_wait_time}分钟。"
                                   f"两项目类型相似，建议引导部分游客转移。",
                        priority=3,
                        metrics={
                            "from_attraction": best_match.name,
                            "to_attraction": low_att.name,
                            "wait_diff": best_match.current_wait_time - low_att.current_wait_time,
                            "walk_time": distance,
                        },
                        actions=[
                            AgentAction(
                                action_type="suggest_alternative",
                                target=best_match.id,
                                parameters={
                                    "alternative": low_att.id,
                                    "reason": "shorter_wait",
                                },
                                priority=3,
                                reason="分流至高等待设施"
                            )
                        ]
                    )
                    recommendations.append(rec)
        
        return recommendations
    
    def _analyze_optimal_flow(self) -> List[AgentRecommendation]:
        """分析最优客流分布策略"""
        recommendations = []
        
        # 分析各区域当前分布与理想分布的差距
        total_visitors = self.park.current_visitors
        ideal_distribution = self._calculate_ideal_distribution()
        
        adjustments = []
        for zone_id, ideal_pct in ideal_distribution.items():
            zone = self.park.zones.get(zone_id)
            if not zone:
                continue
            
            current_pct = zone.current_visitors / total_visitors if total_visitors > 0 else 0
            diff = ideal_pct - current_pct
            
            if abs(diff) > 0.1:  # 差异超过10%
                adjustments.append({
                    "zone_id": zone_id,
                    "zone_name": zone.name,
                    "current_pct": current_pct,
                    "ideal_pct": ideal_pct,
                    "diff": diff,
                    "action": "increase" if diff > 0 else "decrease",
                })
        
        if adjustments:
            # 找出最需要调整的区域
            adjustments.sort(key=lambda x: abs(x["diff"]), reverse=True)
            top_adjust = adjustments[0]
            
            rec = AgentRecommendation(
                recommendation_type="flow_optimization",
                title=f"调整客流分布 - {top_adjust['zone_name']}",
                description=f"{top_adjust['zone_name']}当前占比{top_adjust['current_pct']*100:.1f}%，"
                           f"建议占比{top_adjust['ideal_pct']*100:.1f}%。"
                           f"需要{top_adjust['action']}该区域客流。",
                priority=3,
                metrics={
                    "target_zone": top_adjust["zone_name"],
                    "current_percentage": round(top_adjust["current_pct"] * 100, 1),
                    "target_percentage": round(top_adjust["ideal_pct"] * 100, 1),
                    "adjustment": top_adjust["diff"],
                },
                actions=[
                    AgentAction(
                        action_type="adjust_flow",
                        target=top_adjust["zone_id"],
                        parameters={
                            "target_percentage": top_adjust["ideal_pct"],
                            "method": "signage_and_staff_guidance",
                        },
                        priority=3,
                        reason="优化客流分布"
                    )
                ]
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _calculate_ideal_distribution(self) -> Dict[str, float]:
        """计算理想的客流分布比例"""
        # 基于各区域容量和设施吸引力计算理想分布
        weights = {}
        total_weight = 0
        
        for zone_id, zone in self.park.zones.items():
            # 基于容量
            base_weight = zone.max_capacity
            
            # 基于设施吸引力调整
            for att_id in zone.attractions:
                if att_id in self.park.attractions:
                    att = self.park.attractions[att_id]
                    # 吸引力 = 容量 * (6 - 刺激度) / 6 （家庭友好型更受欢迎）
                    attraction_weight = att.capacity * (6 - att.thrill_level) / 6
                    base_weight += attraction_weight * 0.1
            
            weights[zone_id] = base_weight
            total_weight += base_weight
        
        # 归一化
        return {z: w / total_weight for z, w in weights.items()}
    
    def _generate_dynamic_routes(self) -> List[AgentRecommendation]:
        """生成基于实时状态的动态路线建议"""
        recommendations = []
        
        # 生成从入口开始的推荐路线
        entry_zones = [z for z in self.park.zones.keys()]
        if not entry_zones:
            return recommendations
        
        # 获取热门设施列表
        popular_atts = sorted(
            [a for a in self.park.attractions.values() if a.status == AttractionStatus.OPERATING],
            key=lambda x: x.current_wait_time,
            reverse=True
        )[:5]
        
        if len(popular_atts) >= 3:
            # 计算最优游玩顺序
            optimal_route = self._calculate_optimal_sequence(
                [a.id for a in popular_atts],
                list(self.park.zones.keys())[0]
            )
            
            route_names = [self.park.attractions[a_id].name for a_id in optimal_route 
                          if a_id in self.park.attractions]
            
            if len(route_names) >= 3:
                rec = AgentRecommendation(
                    recommendation_type="dynamic_route",
                    title="推荐热门项目最优游玩路线",
                    description=f"基于当前等待时间，推荐路线："
                               f"{' → '.join(route_names)}。"
                               f"该路线可最小化总体等待和步行时间。",
                    priority=3,
                    metrics={
                        "route": route_names,
                        "estimated_total_wait": sum(
                            self.park.attractions[a_id].current_wait_time 
                            for a_id in optimal_route if a_id in self.park.attractions
                        ),
                    },
                    actions=[
                        AgentAction(
                            action_type="publish_route",
                            target="digital_signage",
                            parameters={
                                "route": optimal_route,
                                "route_name": "热门项目快通路线",
                            },
                            priority=2,
                            reason="在数字标牌展示推荐路线"
                        )
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _calculate_optimal_sequence(self, attractions: List[str], start: str) -> List[str]:
        """使用贪心算法计算最优设施访问顺序"""
        if not attractions:
            return []
        
        remaining = set(attractions)
        route = [start] if start in self.park.zones else []
        current = start
        
        while remaining:
            best_next = None
            best_score = float('inf')
            
            for att_id in remaining:
                if att_id not in self.park.attractions:
                    continue
                
                att = self.park.attractions[att_id]
                
                # 计算到达成本
                if current in self.park.zones:
                    _, walk_time = self.park.get_shortest_path(current, att.zone_id)
                elif current in self.park.attractions:
                    _, walk_time = self.park.get_shortest_path(
                        self.park.attractions[current].zone_id, att.zone_id
                    )
                else:
                    walk_time = 10
                
                # 综合成本 = 步行时间 + 等待时间
                cost = walk_time + att.current_wait_time
                
                if cost < best_score:
                    best_score = cost
                    best_next = att_id
            
            if best_next is None:
                break
            
            remaining.remove(best_next)
            route.append(best_next)
            current = best_next
        
        return route
    
    def execute_action(self, action: AgentAction) -> bool:
        """执行规划相关的动作"""
        if action.action_type == "activate_bypass":
            bypass_zones = action.parameters.get("bypass_zones", [])
            self.active_routes["bypass"] = bypass_zones
            
            self.route_history.append({
                "timestamp": datetime.now().isoformat(),
                "type": "bypass_activated",
                "zones": bypass_zones,
            })
            return True
        
        elif action.action_type == "publish_route":
            route = action.parameters.get("route", [])
            route_name = action.parameters.get("route_name", "推荐路线")
            self.active_routes[route_name] = route
            
            self.route_history.append({
                "timestamp": datetime.now().isoformat(),
                "type": "route_published",
                "name": route_name,
                "route": route,
            })
            return True
        
        return False
    
    def get_active_routes(self) -> Dict[str, List[str]]:
        """获取当前活跃的推荐路线"""
        return self.active_routes
    
    def get_optimal_route_from_location(
        self, 
        current_location: str, 
        target_attractions: List[str]
    ) -> List[str]:
        """从指定位置出发的最优路线"""
        return self._calculate_optimal_sequence(target_attractions, current_location)
