"""Agent基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime

from models import Park


@dataclass
class AgentAction:
    """Agent执行的动作"""
    action_type: str              # 动作类型
    target: str                   # 目标对象
    parameters: Dict[str, Any]    # 参数
    priority: int = 1             # 优先级 1-5
    reason: str = ""              # 执行原因


@dataclass
class AgentRecommendation:
    """Agent的建议"""
    recommendation_type: str      # 建议类型
    title: str                    # 标题
    description: str              # 详细描述
    priority: int = 1             # 优先级 1-5 (5最高)
    actions: List[AgentAction] = None  # 建议执行的动作
    metrics: Dict[str, Any] = None    # 相关指标
    
    def __post_init__(self):
        if self.actions is None:
            self.actions = []
        if self.metrics is None:
            self.metrics = {}


class BaseAgent(ABC):
    """Agent基类"""
    
    def __init__(self, park: Park, agent_id: str, agent_name: str):
        self.park = park
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.enabled = True
        self.last_run = None
        self.recommendations: List[AgentRecommendation] = []
    
    @abstractmethod
    def analyze(self) -> List[AgentRecommendation]:
        """分析当前状态并生成建议"""
        pass
    
    @abstractmethod
    def execute_action(self, action: AgentAction) -> bool:
        """执行动作"""
        pass
    
    def run(self) -> List[AgentRecommendation]:
        """运行Agent"""
        if not self.enabled:
            return []
        
        self.last_run = datetime.now()
        recommendations = self.analyze()
        self.recommendations = recommendations
        return recommendations
    
    def get_status(self) -> Dict:
        """获取Agent状态"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "enabled": self.enabled,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "recommendation_count": len(self.recommendations),
        }
    
    def enable(self):
        """启用Agent"""
        self.enabled = True
    
    def disable(self):
        """禁用Agent"""
        self.enabled = False
