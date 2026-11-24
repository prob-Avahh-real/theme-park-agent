"""预测引擎 - 人流和等待时间预测"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from collections import deque

from models import Park, Attraction


class PredictorEngine:
    """预测引擎"""
    
    def __init__(self, park: Park):
        self.park = park
        self.history_buffer = 50  # 保留历史数据点数量
    
    def predict_wait_time(
        self, 
        attraction_id: str, 
        minutes_ahead: int = 30
    ) -> Dict:
        """预测设施未来等待时间"""
        att = self.park.attractions.get(attraction_id)
        if not att:
            return {"error": "Attraction not found"}
        
        # 获取历史数据
        history = att.wait_time_history
        if len(history) < 3:
            # 历史数据不足，使用简单预测
            return {
                "attraction": att.name,
                "current_wait": att.current_wait_time,
                "predicted_wait": att.current_wait_time,
                "confidence": 0.3,
                "method": "current_baseline",
            }
        
        # 提取等待时间序列
        wait_times = [w for _, w in history]
        
        # 简单趋势预测
        recent = wait_times[-10:] if len(wait_times) >= 10 else wait_times
        
        # 计算趋势
        if len(recent) >= 2:
            trend = (recent[-1] - recent[0]) / len(recent)
            
            # 预测 = 当前值 + 趋势 * 时间步数
            predicted = recent[-1] + trend * (minutes_ahead / 10)
            predicted = max(5, min(180, predicted))  # 限制范围
            
            # 基于历史波动计算置信度
            if len(recent) >= 3:
                std = np.std(recent)
                confidence = max(0.3, 1 - std / 60)  # 波动越大置信度越低
            else:
                confidence = 0.5
        else:
            predicted = att.current_wait_time
            confidence = 0.3
        
        return {
            "attraction": att.name,
            "current_wait": att.current_wait_time,
            "predicted_wait": int(predicted),
            "minutes_ahead": minutes_ahead,
            "confidence": round(confidence, 2),
            "trend": round(trend, 2) if 'trend' in dir() else 0,
            "method": "trend_analysis",
        }
    
    def predict_visitor_flow(
        self,
        start_time: datetime,
        end_time: datetime,
        interval_minutes: int = 30
    ) -> List[Dict]:
        """预测园区人流趋势"""
        predictions = []
        current = start_time
        
        # 基于时间曲线的简单预测
        while current <= end_time:
            hour = current.hour + current.minute / 60
            
            # 使用典型的人流曲线
            predicted_count = self._estimate_visitors_by_hour(hour)
            
            predictions.append({
                "timestamp": current.isoformat(),
                "predicted_visitors": predicted_count,
                "hour": hour,
            })
            
            current += timedelta(minutes=interval_minutes)
        
        return predictions
    
    def _estimate_visitors_by_hour(self, hour: float) -> int:
        """基于时间估算在园人数"""
        max_capacity = self.park.max_capacity
        
        if hour < 9 or hour > 21.5:
            return 0
        elif 9 <= hour < 11:
            return int(max_capacity * 0.3 * (hour - 9) / 2)
        elif 11 <= hour < 14:
            return int(max_capacity * 0.6 + max_capacity * 0.1 * np.sin((hour - 11) * np.pi / 3))
        elif 14 <= hour < 17:
            return int(max_capacity * 0.5)
        elif 17 <= hour < 20:
            return int(max_capacity * 0.7)
        else:
            return int(max_capacity * 0.7 * (21.5 - hour) / 1.5)
    
    def predict_zone_congestion(
        self,
        minutes_ahead: int = 30
    ) -> Dict[str, Dict]:
        """预测各区域拥堵情况"""
        predictions = {}
        
        # 获取预测的园区总人数
        future_time = datetime.now() + timedelta(minutes=minutes_ahead)
        predicted_total = self._estimate_visitors_by_hour(
            future_time.hour + future_time.minute / 60
        )
        
        # 按比例分配到各区域
        current_total = self.park.current_visitors
        if current_total > 0:
            scale_factor = predicted_total / current_total
        else:
            scale_factor = 1
        
        for zone_id, zone in self.park.zones.items():
            predicted_visitors = int(zone.current_visitors * scale_factor)
            predicted_density = zone.density * scale_factor
            
            # 预测拥堵等级
            if predicted_density < 10:
                level = 0
            elif predicted_density < 30:
                level = 1
            elif predicted_density < 50:
                level = 2
            else:
                level = 3
            
            predictions[zone_id] = {
                "zone_name": zone.name,
                "predicted_visitors": predicted_visitors,
                "predicted_density": round(predicted_density, 2),
                "congestion_level": level,
                "status": ["畅通", "正常", "拥挤", "拥堵"][level],
            }
        
        return predictions
    
    def get_capacity_alert_forecast(self, hours_ahead: int = 2) -> Optional[Dict]:
        """预测容量超限预警"""
        future_time = datetime.now() + timedelta(hours=hours_ahead)
        predicted_visitors = self._estimate_visitors_by_hour(
            future_time.hour + future_time.minute / 60
        )
        
        utilization = predicted_visitors / self.park.max_capacity
        
        if utilization > 0.85:
            return {
                "alert_type": "capacity_forecast",
                "predicted_time": future_time.isoformat(),
                "predicted_visitors": predicted_visitors,
                "max_capacity": self.park.max_capacity,
                "predicted_utilization": round(utilization, 3),
                "severity": "high" if utilization > 0.95 else "medium",
                "message": f"预计{hours_ahead}小时后园区将达到{utilization*100:.0f}%承载量",
            }
        
        return None
    
    def get_peak_hours_forecast(self) -> List[Dict]:
        """预测高峰时段"""
        peaks = []
        
        # 检查一天中的高峰时段
        peak_hours = [12, 13, 18, 19]  # 典型高峰
        
        for hour in peak_hours:
            estimated = self._estimate_visitors_by_hour(hour)
            utilization = estimated / self.park.max_capacity
            
            if utilization > 0.7:
                peaks.append({
                    "hour": hour,
                    "estimated_visitors": estimated,
                    "utilization": round(utilization, 3),
                    "severity": "high" if utilization > 0.8 else "medium",
                })
        
        return sorted(peaks, key=lambda x: x["utilization"], reverse=True)
