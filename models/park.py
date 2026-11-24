"""园区模型"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from datetime import datetime, time
import networkx as nx

from .attraction import Attraction, AttractionStatus
from .zone import Zone


@dataclass
class Park:
    """主题公园"""
    code: str                     # 园区代码
    name: str                     # 园区名称
    
    # 组成元素
    attractions: Dict[str, Attraction] = field(default_factory=dict)
    zones: Dict[str, Zone] = field(default_factory=dict)
    
    # 拓扑图（用于路径规划）
    graph: nx.Graph = field(default_factory=nx.Graph)
    
    # 运营时间
    open_time: time = field(default_factory=lambda: time(9, 0))
    close_time: time = field(default_factory=lambda: time(21, 0))
    max_capacity: int = 40000     # 最大承载量
    
    # 实时状态
    current_visitors: int = 0     # 当前在园人数
    entry_count: int = 0          # 今日入园人数
    exit_count: int = 0           # 今日出园人数
    
    # 运营规则
    rules: Dict = field(default_factory=dict)
    
    def build_graph(self):
        """构建园区拓扑图"""
        self.graph.clear()
        
        # 添加区域节点
        for zone_id, zone in self.zones.items():
            self.graph.add_node(zone_id, type="zone", data=zone)
        
        # 添加设施节点
        for att_id, att in self.attractions.items():
            self.graph.add_node(att_id, type="attraction", data=att)
            # 连接到所属区域
            self.graph.add_edge(att_id, att.zone_id, weight=2)  # 2分钟步行
        
        # 添加区域间连接
        if "zone_connections" in self.rules:
            for zone1, zone2, walk_time in self.rules["zone_connections"]:
                if zone1 in self.zones and zone2 in self.zones:
                    self.graph.add_edge(zone1, zone2, weight=walk_time)
    
    def get_shortest_path(self, start: str, end: str) -> Tuple[List[str], float]:
        """获取最短路径（A*算法）"""
        try:
            path = nx.shortest_path(self.graph, start, end, weight="weight")
            distance = nx.shortest_path_length(self.graph, start, end, weight="weight")
            return path, distance
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return [], float('inf')
    
    def get_optimal_route(
        self, 
        target_attractions: List[str],
        current_location: str,
        consider_wait_time: bool = True
    ) -> List[str]:
        """
        获取最优游玩路线（简化TSP）
        使用贪心算法+动态规划近似
        """
        if not target_attractions:
            return []
        
        remaining = set(target_attractions)
        route = [current_location]
        current = current_location
        
        while remaining:
            best_next = None
            best_score = float('inf')
            
            for att_id in remaining:
                if att_id not in self.attractions:
                    continue
                    
                # 计算综合成本 = 步行时间 + 等待时间
                _, walk_time = self.get_shortest_path(current, att_id)
                
                if consider_wait_time:
                    att = self.attractions[att_id]
                    wait_time = att.current_wait_time
                else:
                    wait_time = 0
                
                score = walk_time + wait_time
                
                if score < best_score:
                    best_score = score
                    best_next = att_id
            
            if best_next is None:
                break
            
            remaining.remove(best_next)
            route.append(best_next)
            current = best_next
        
        return route
    
    def get_zone_congestion_map(self) -> Dict[str, dict]:
        """获取区域拥堵地图"""
        return {
            zone_id: {
                "name": zone.name,
                "congestion_level": zone.get_congestion_level(),
                "congestion_status": zone.get_congestion_status(),
                "current_visitors": zone.current_visitors,
                "density": zone.density,
            }
            for zone_id, zone in self.zones.items()
        }
    
    def get_attraction_status_summary(self) -> Dict:
        """获取设施状态汇总"""
        total = len(self.attractions)
        operating = sum(1 for a in self.attractions.values() if a.status == AttractionStatus.OPERATING)
        closed = sum(1 for a in self.attractions.values() if a.status == AttractionStatus.CLOSED)
        maintenance = sum(1 for a in self.attractions.values() if a.status == AttractionStatus.MAINTENANCE)
        
        avg_wait = sum(a.current_wait_time for a in self.attractions.values()) / total if total > 0 else 0
        
        high_wait = [a.to_dict() for a in self.attractions.values() if a.current_wait_time > 60]
        
        return {
            "total": total,
            "operating": operating,
            "closed": closed,
            "maintenance": maintenance,
            "avg_wait_time": round(avg_wait, 1),
            "high_wait_attractions": sorted(high_wait, key=lambda x: x["current_wait_time"], reverse=True)[:5],
        }
    
    def is_at_capacity(self) -> bool:
        """判断园区是否已满"""
        return self.current_visitors >= self.max_capacity * 0.95
    
    def get_overall_status(self) -> str:
        """获取整体运营状态"""
        utilization = self.current_visitors / self.max_capacity
        if utilization < 0.5:
            return "舒适"
        elif utilization < 0.7:
            return "正常"
        elif utilization < 0.85:
            return "繁忙"
        else:
            return "拥挤"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "code": self.code,
            "name": self.name,
            "current_visitors": self.current_visitors,
            "entry_count": self.entry_count,
            "exit_count": self.exit_count,
            "max_capacity": self.max_capacity,
            "utilization": round(self.current_visitors / self.max_capacity, 2),
            "overall_status": self.get_overall_status(),
            "zone_count": len(self.zones),
            "attraction_count": len(self.attractions),
        }


class ParkFactory:
    """园区工厂"""
    
    @staticmethod
    def create_park(park_type: str) -> Park:
        """创建指定类型的园区"""
        if park_type == "disneyland":
            from config import disneyland as config
        elif park_type == "universal":
            from config import universal as config
        else:
            raise ValueError(f"Unknown park type: {park_type}")
        
        # 创建园区
        park = Park(
            code=config.PARK_CODE,
            name=config.PARK_NAME,
            open_time=ParkFactory._parse_time(config.OPERATION_RULES["open_time"]),
            close_time=ParkFactory._parse_time(config.OPERATION_RULES["close_time"]),
            max_capacity=config.OPERATION_RULES["max_capacity"],
            rules={
                "zone_connections": config.ZONE_CONNECTIONS,
                **config.OPERATION_RULES,
            }
        )
        
        # 创建区域
        for zone_config in config.ZONES:
            pos = zone_config.get("position", {})
            zone = Zone(
                id=zone_config["id"],
                name=zone_config["name"],
                attractions=zone_config.get("attractions", []),
                position_x=pos.get("x", 0),
                position_y=pos.get("y", 0),
            )
            park.zones[zone.id] = zone
        
        # 创建设施
        for att_name, att_config in config.ATTRACTIONS.items():
            att_id = att_name  # 使用名称作为ID
            
            # 获取区域位置
            zone_id = att_config.get("zone", "")
            zone = park.zones.get(zone_id)
            
            att = Attraction(
                id=att_id,
                name=att_name,
                type=att_config["type"],
                zone_id=zone_id,
                capacity=att_config["capacity"],
                duration=att_config["duration"],
                thrill_level=att_config["thrill_level"],
                has_fastpass=att_config.get("genie_plus", False) or att_config.get("express_pass", False),
                position_x=zone.position_x + 10 if zone else 0,
                position_y=zone.position_y + 10 if zone else 0,
            )
            park.attractions[att_id] = att
        
        # 构建拓扑图
        park.build_graph()
        
        return park
    
    @staticmethod
    def _parse_time(time_str: str) -> time:
        """解析时间字符串"""
        parts = time_str.split(":")
        return time(int(parts[0]), int(parts[1]))
