"""优化引擎 - 园区运营优化"""
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import networkx as nx
import numpy as np

from models import Park, Attraction, Zone


class OptimizerEngine:
    """运营优化引擎"""
    
    def __init__(self, park: Park):
        self.park = park
    
    def optimize_attraction_opening(self) -> List[Dict]:
        """优化设施开放顺序"""
        recommendations = []
        
        # 分析当前开园情况
        current_hour = datetime.now().hour
        
        # 策略：开园时优先开放远离入口的高人气设施
        if 9 <= current_hour < 11:
            # 找出高人气但可能还未完全开放的设施
            popular_closed = [
                att for att in self.park.attractions.values()
                if att.current_wait_time > 60  # 高人气指标
            ]
            
            for att in popular_closed[:3]:
                zone = self.park.zones.get(att.zone_id)
                if zone and zone.density < 20:  # 区域人少
                    recommendations.append({
                        "attraction": att.name,
                        "zone": zone.name,
                        "reason": "区域人流低但设施热门，建议引导游客前往",
                        "action": "promote_zone",
                        "priority": 3,
                    })
        
        return recommendations
    
    def calculate_optimal_staff_allocation(self) -> Dict[str, int]:
        """计算最优员工配置"""
        allocation = {}
        
        total_staff = 100  # 假设总员工数
        
        # 基于各区域需求分配
        zone_weights = {}
        total_weight = 0
        
        for zone_id, zone in self.park.zones.items():
            # 权重 = 游客数 * 拥堵程度
            congestion_factor = zone.get_congestion_level() + 1
            weight = zone.current_visitors * congestion_factor
            zone_weights[zone_id] = weight
            total_weight += weight
        
        # 分配员工
        if total_weight > 0:
            for zone_id, weight in zone_weights.items():
                ratio = weight / total_weight
                allocation[zone_id] = int(total_staff * ratio)
        
        return allocation
    
    def find_capacity_balance_point(self) -> Dict:
        """找到容量平衡点（理论最大接待效率）"""
        operating_atts = [
            att for att in self.park.attractions.values()
            if att.status.value == "operating"
        ]
        
        total_theoretical_capacity = sum(att.capacity for att in operating_atts)
        
        # 考虑等待时间折损
        efficiency_factor = 1.0
        high_wait_count = sum(1 for att in operating_atts if att.current_wait_time > 60)
        if high_wait_count > len(operating_atts) * 0.3:
            efficiency_factor = 0.85
        
        effective_capacity = total_theoretical_capacity * efficiency_factor
        
        return {
            "theoretical_capacity": total_theoretical_capacity,
            "effective_capacity": int(effective_capacity),
            "efficiency_factor": round(efficiency_factor, 2),
            "operating_attractions": len(operating_atts),
            "bottleneck_count": high_wait_count,
        }
    
    def suggest_visitor_distribution_strategy(self) -> Dict:
        """建议游客分布策略"""
        # 分析当前分布 vs 理想分布
        current_dist = {}
        ideal_dist = {}
        adjustments = []
        
        total_visitors = self.park.current_visitors
        if total_visitors == 0:
            return {"strategy": "insufficient_data"}
        
        # 计算理想分布（基于设施容量）
        total_capacity = sum(
            self.park.attractions[a].capacity 
            for zone in self.park.zones.values()
            for a in zone.attractions if a in self.park.attractions
        )
        
        for zone_id, zone in self.park.zones.items():
            zone_capacity = sum(
                self.park.attractions[a].capacity 
                for a in zone.attractions if a in self.park.attractions
            )
            
            current_pct = zone.current_visitors / total_visitors
            ideal_pct = zone_capacity / total_capacity if total_capacity > 0 else 0
            
            current_dist[zone_id] = round(current_pct, 3)
            ideal_dist[zone_id] = round(ideal_pct, 3)
            
            diff = ideal_pct - current_pct
            if abs(diff) > 0.05:  # 差异超过5%
                adjustments.append({
                    "zone": zone.name,
                    "current_percentage": round(current_pct * 100, 1),
                    "ideal_percentage": round(ideal_pct * 100, 1),
                    "adjustment_needed": round(diff * 100, 1),
                    "action": "increase" if diff > 0 else "decrease",
                })
        
        # 按调整需求排序
        adjustments.sort(key=lambda x: abs(x["adjustment_needed"]), reverse=True)
        
        return {
            "strategy": "redistribute_by_capacity",
            "current_distribution": current_dist,
            "ideal_distribution": ideal_dist,
            "priority_adjustments": adjustments[:3],
            "overall_balance_score": 1 - sum(abs(a["adjustment_needed"]) for a in adjustments) / 200,
        }
    
    def get_optimization_summary(self) -> Dict:
        """获取优化建议汇总"""
        return {
            "capacity_analysis": self.find_capacity_balance_point(),
            "staff_allocation": self.calculate_optimal_staff_allocation(),
            "distribution_strategy": self.suggest_visitor_distribution_strategy(),
            "opening_optimization": self.optimize_attraction_opening(),
        }
