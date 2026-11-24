"""园区区域模型"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class Zone:
    """园区区域"""
    id: str                       # 区域ID
    name: str                     # 区域名称
    attractions: List[str] = field(default_factory=list)  # 设施ID列表
    position_x: float = 0.0       # 地图位置X
    position_y: float = 0.0       # 地图位置Y
    
    # 实时状态
    current_visitors: int = 0     # 当前游客数
    density: float = 0.0          # 人流密度（人/百平方米）
    
    # 容量限制
    max_capacity: int = 5000      # 最大承载量
    alert_threshold: float = 0.8  # 预警阈值（0-1）
    
    def get_congestion_level(self) -> int:
        """获取拥堵等级 0-3"""
        if self.density < 10:
            return 0  # 畅通
        elif self.density < 30:
            return 1  # 正常
        elif self.density < 50:
            return 2  # 拥挤
        else:
            return 3  # 拥堵
    
    def is_overcrowded(self) -> bool:
        """判断是否超载"""
        return self.current_visitors > self.max_capacity * self.alert_threshold
    
    def get_congestion_status(self) -> str:
        """获取拥堵状态描述"""
        level = self.get_congestion_level()
        status_map = {
            0: "畅通",
            1: "正常", 
            2: "拥挤",
            3: "拥堵"
        }
        return status_map.get(level, "未知")
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "attractions": self.attractions,
            "position": {"x": self.position_x, "y": self.position_y},
            "current_visitors": self.current_visitors,
            "density": round(self.density, 2),
            "congestion_level": self.get_congestion_level(),
            "congestion_status": self.get_congestion_status(),
            "max_capacity": self.max_capacity,
        }
