"""游乐设施模型"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class AttractionType(str, Enum):
    """设施类型"""
    COASTER = "coaster"           # 过山车
    DARK_RIDE = "dark_ride"       # 黑暗骑乘
    WATER_RIDE = "water_ride"     # 水上项目
    THEATER = "theater"           # 剧场/影院
    SPINNER = "spinner"           # 旋转类
    CAROUSEL = "carousel"         # 旋转木马
    SHOOTER = "shooter"           # 射击类
    THRILL = "thrill"             # 刺激类
    FLYING_THEATER = "flying_theater"  # 飞行影院


class AttractionStatus(str, Enum):
    """设施运行状态"""
    OPERATING = "operating"       # 正常运行
    CLOSED = "closed"             # 关闭
    MAINTENANCE = "maintenance"   # 维护中
    TEMPORARY_STOP = "temporary_stop"  # 临时停运
    HIGH_WAIT = "high_wait"       # 高等待时间


@dataclass
class Attraction:
    """游乐设施"""
    id: str                       # 设施ID
    name: str                     # 设施名称
    type: AttractionType          # 设施类型
    zone_id: str                  # 所属区域ID
    capacity: int                 # 每小时容量
    duration: int                 # 游玩时长（分钟）
    thrill_level: int             # 刺激程度 1-5
    
    # 快速通行配置
    has_fastpass: bool = False    # 是否支持快速通行
    fastpass_capacity: float = 0.2  # 快速通行占比
    
    # 实时状态
    status: AttractionStatus = field(default=AttractionStatus.OPERATING)
    current_wait_time: int = 0    # 当前等待时间（分钟）
    queue_length: int = 0         # 当前排队人数
    
    # 位置（用于地图显示）
    position_x: float = 0.0
    position_y: float = 0.0
    
    # 历史数据
    wait_time_history: List[tuple] = field(default_factory=list)  # (timestamp, wait_time)
    
    # 运营统计
    daily_riders: int = 0         # 今日接待人数
    downtime_minutes: int = 0     # 今日停运时长
    
    def update_wait_time(self, wait_time: int, timestamp: Optional[datetime] = None):
        """更新等待时间"""
        self.current_wait_time = wait_time
        if timestamp is None:
            timestamp = datetime.now()
        self.wait_time_history.append((timestamp, wait_time))
        # 只保留最近100条记录
        if len(self.wait_time_history) > 100:
            self.wait_time_history = self.wait_time_history[-100:]
    
    def get_predicted_wait_time(self, minutes_ahead: int = 30) -> int:
        """预测未来等待时间（简单实现）"""
        if not self.wait_time_history:
            return self.current_wait_time
        
        # 基于最近历史趋势简单预测
        recent = [w for _, w in self.wait_time_history[-10:]]
        if len(recent) < 3:
            return self.current_wait_time
        
        avg = sum(recent) / len(recent)
        trend = (recent[-1] - recent[0]) / len(recent)
        predicted = avg + trend * (minutes_ahead / 10)
        return max(0, int(predicted))
    
    def get_utilization(self) -> float:
        """计算设施利用率（0-1）"""
        if self.capacity == 0:
            return 0.0
        # 基于排队人数估算利用率
        effective_wait = max(0, self.current_wait_time - self.duration)
        estimated_riders = self.queue_length + (effective_wait * self.capacity / 60)
        return min(1.0, estimated_riders / self.capacity)
    
    def is_high_demand(self) -> bool:
        """判断是否高需求设施"""
        return self.current_wait_time > 60 or self.queue_length > self.capacity * 0.5
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value if isinstance(self.type, Enum) else str(self.type),
            "zone_id": self.zone_id,
            "capacity": self.capacity,
            "duration": self.duration,
            "thrill_level": self.thrill_level,
            "status": self.status.value,
            "current_wait_time": self.current_wait_time,
            "queue_length": self.queue_length,
            "utilization": round(self.get_utilization(), 2),
            "position": {"x": self.position_x, "y": self.position_y},
            "daily_riders": self.daily_riders,
        }
