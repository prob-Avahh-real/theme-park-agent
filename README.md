# theme-park-agent（主题公园多 Agent 运营调控仿真）

面向大型主题公园（上海迪士尼 / 北京环球影城）客流预测、排队均衡与应急调度的多 Agent 仿真系统实验原型（FastAPI + Streamlit + NetworkX，位于 `experiments/theme-park-agent`）。

## 核心架构

- `models/` & `data/`：园区拓扑图、热门游乐设施容量建模与实时客流状态生成器
- `agents/`：四类协同智能体——`MonitorAgent`（态势感知）、`PlannerAgent`（策略规划）、`SchedulerAgent`（运力与导流调度）、`EmergencyAgent`（突发事件响应）
- `engine/`：`PredictorEngine`（排队等待时间预测）与 `OptimizerEngine`（全局体验优化）
- `main.py` & `dashboard.py`：FastAPI REST 接口与 Streamlit 可视化运营看板
- `tests/test_agent.py`：园区工厂初始化、多 Agent 协同调控与预测引擎单元测试

## 目标平台（Target 判定）

- **移动端**：不适用（园区后台 API 与桌面运营调控大屏）
- **智能硬件**：不适用

## 快速运行与验证

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 API 服务与可视化看板
uvicorn main:app --reload --port 8000
streamlit run dashboard.py

# 运行自动化单元测试
python3 -m unittest discover -s tests -p "test_*.py"
```
