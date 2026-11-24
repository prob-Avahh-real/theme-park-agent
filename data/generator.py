"""模拟数据生成器"""
import random
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Optional
from models import Park, Attraction, AttractionStatus, Zone


class DataGenerator:
    """模拟园区数据生成器"""
    
    def __init__(self, park: Park, seed: Optional[int] = None):
        self.park = park
        self.random = random.Random(seed)
        self.np_random = np.random.RandomState(seed)
        
        # 每个设施的基础人气系数（0-1）
        self.popularity = {}
        for att_id in park.attractions:
            # 基于刺激程度、是否支持快速通行等综合计算
            att = park.attractions[att_id]
            base = 0.3 + att.thrill_level * 0.1
            if att.has_fastpass:
                base += 0.2
            self.popularity[att_id] = min(0.9, base + self.random.uniform(-0.1, 0.1))
    
    def update_park_state(self, current_time: Optional[datetime] = None):
        """更新整个园区状态"""
        if current_time is None:
            current_time = datetime.now()
        
        # 计算当前时间在园人数（基于时间曲线）
        self._update_visitor_count(current_time)
        
        # 更新各设施状态
        self._update_attractions(current_time)
        
        # 更新区域人流
        self._update_zones()
    
    def _update_visitor_count(self, current_time: datetime):
        """更新在园人数"""
        # 获取当前小时
        hour = current_time.hour + current_time.minute / 60
        
        # 开园时间通常是9点，闭园21点
        # 人流曲线：开园后上升，中午高峰，下午稍降，傍晚再高峰，闭园前下降
        
        base_capacity = self.park.max_capacity
        
        if hour < 9 or hour > 21.5:
            target_visitors = 0
        elif 9 <= hour < 11:
            # 开园后逐步进入
            target_visitors = int(base_capacity * 0.3 * (hour - 9) / 2)
        elif 11 <= hour < 14:
            # 午间高峰
            target_visitors = int(base_capacity * 0.6 + base_capacity * 0.1 * np.sin((hour - 11) * np.pi / 3))
        elif 14 <= hour < 17:
            # 下午稍降
            target_visitors = int(base_capacity * 0.5)
        elif 17 <= hour < 20:
            # 傍晚高峰
            target_visitors = int(base_capacity * 0.7)
        else:
            # 闭园前下降
            target_visitors = int(base_capacity * 0.7 * (21.5 - hour) / 1.5)
        
        # 添加随机波动
        noise = self.np_random.normal(0, base_capacity * 0.05)
        target_visitors = max(0, int(target_visitors + noise))
        
        # 平滑过渡（模拟连续变化）
        old_count = self.park.current_visitors
        new_count = int(old_count * 0.7 + target_visitors * 0.3)
        
        self.park.current_visitors = new_count
        self.park.entry_count = max(self.park.entry_count, new_count)
    
    def _update_attractions(self, current_time: datetime):
        """更新各设施状态"""
        hour = current_time.hour + current_time.minute / 60
        
        # 计算园区整体繁忙度
        park_busy_ratio = self.park.current_visitors / self.park.max_capacity
        
        for att_id, att in self.park.attractions.items():
            # 随机故障（低概率）
            if self.random.random() < 0.01:
                if self.random.random() < 0.5:
                    att.status = AttractionStatus.TEMPORARY_STOP
                else:
                    att.status = AttractionStatus.MAINTENANCE
            else:
                # 恢复正常
                if att.status in [AttractionStatus.TEMPORARY_STOP, AttractionStatus.MAINTENANCE]:
                    if self.random.random() < 0.3:  # 30%概率恢复
                        att.status = AttractionStatus.OPERATING
            
            if att.status != AttractionStatus.OPERATING:
                att.current_wait_time = 0
                att.queue_length = 0
                continue
            
            # 计算等待时间
            pop = self.popularity.get(att_id, 0.5)
            
            # 基础等待时间 = 人气 * 园区繁忙度 * 设施容量
            base_wait = pop * park_busy_ratio * 120  # 最大约2小时
            
            # 设施特定因素
            # 过山车类在下午更忙
            if "过山车" in att.name or att.type == "coaster":
                if 14 <= hour < 18:
                    base_wait *= 1.3
            
            # 热门项目（哈利波特、飞跃地平线等）
            if pop > 0.7:
                base_wait *= 1.2
            
            # 添加随机波动
            noise = self.np_random.normal(0, 10)
            wait_time = max(5, int(base_wait + noise))
            
            # 确保不超过合理范围
            wait_time = min(wait_time, 180)  # 最高3小时
            
            att.update_wait_time(wait_time, current_time)
            
            # 估算排队人数
            att.queue_length = int(wait_time * att.capacity / 60)
            att.daily_riders += int(att.capacity * (1 - wait_time / 200))  # 粗略估算
    
    def _update_zones(self):
        """更新区域人流分布"""
        # 将总游客分配到各区域
        total_visitors = self.park.current_visitors
        
        # 计算各区域吸引力权重
        weights = {}
        for zone_id, zone in self.park.zones.items():
            # 基于设施吸引力计算区域权重
            zone_pop = 0
            for att_id in zone.attractions:
                if att_id in self.popularity:
                    zone_pop += self.popularity[att_id]
            weights[zone_id] = max(0.1, zone_pop)
        
        # 归一化并分配游客
        total_weight = sum(weights.values())
        for zone_id, zone in self.park.zones.items():
            ratio = weights.get(zone_id, 0.1) / total_weight
            
            # 添加随机波动
            ratio *= (1 + self.np_random.normal(0, 0.1))
            ratio = max(0.05, min(0.5, ratio))  # 限制范围
            
            zone.current_visitors = int(total_visitors * ratio)
            
            # 计算密度（假设每个区域约5000平米）
            zone.density = zone.current_visitors / 50  # 人/百平米
    
    def simulate_visitor_flow(
        self, 
        start_time: datetime,
        end_time: datetime,
        interval_minutes: int = 5
    ) -> Dict:
        """模拟一段时间内的游客流动"""
        results = []
        current = start_time
        
        while current <= end_time:
            self.update_park_state(current)
            
            snapshot = {
                "timestamp": current.isoformat(),
                "visitor_count": self.park.current_visitors,
                "attractions": {
                    att_id: {
                        "wait_time": att.current_wait_time,
                        "queue_length": att.queue_length,
                        "status": att.status.value,
                    }
                    for att_id, att in self.park.attractions.items()
                },
                "zones": {
                    zone_id: {
                        "visitors": zone.current_visitors,
                        "density": zone.density,
                    }
                    for zone_id, zone in self.park.zones.items()
                }
            }
            results.append(snapshot)
            
            current += timedelta(minutes=interval_minutes)
        
        return {"simulation": results}
    
    def generate_alert(self) -> Optional[Dict]:
        """生成随机预警事件"""
        alerts = [
            {
                "type": "high_wait",
                "level": "warning",
                "message": f"{self.random.choice(list(self.park.attractions.keys()))} 等待时间超过90分钟",
            },
            {
                "type": "crowd_density",
                "level": "warning", 
                "message": f"{self.random.choice(list(self.park.zones.keys()))} 区域人流密度过高",
            },
            {
                "type": "attraction_down",
                "level": "error",
                "message": f"{self.random.choice(list(self.park.attractions.keys()))} 设施临时停运",
            },
            {
                "type": "weather",
                "level": "info",
                "message": "预计未来1小时有降雨，室外项目可能受影响",
            },
        ]
        
        if self.random.random() < 0.3:  # 30%概率生成预警
            return self.random.choice(alerts)
        return None
