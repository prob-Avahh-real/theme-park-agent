# theme-park-agent（实验原型）

主题公园（上海迪士尼 / 北京环球影城）运营调控多 Agent 仿真 API 与可视化看板实验（FastAPI + Streamlit + NetworkX）。

## 用途与 Target 判定

| 平台 | 需要? | 方式 |
|------|-------|------|
| 移动端 | 不适用 | 园区运营后台 FastAPI 服务与桌面 Streamlit 调控看板 |
| 智能硬件 | 不适用 | 客流排队预测与调度仿真，无穿戴硬件输入 |

## 命令

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
streamlit run dashboard.py
```

## Harness / Loop（助手）

- 遵循根 `/Users/skat/AGENTS.md`：**Harness Engineering** + **Loop Engineering**
- 实验仿真目录：当前缺少 `pytest` 自动化测试（诚实保留 `no test sensor` 缺口），后续改动优先补 Agent 单元测试

## 验证环 / Done

```bash
python3 -m py_compile main.py dashboard.py
```

**Done 示例**：Python 模块编译无语法错误，`/api/parks/disneyland/status` 与看板可正常初始化园区状态。
