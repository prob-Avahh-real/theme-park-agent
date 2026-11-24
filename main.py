"""FastAPI入口 - 主题公园运营调控Agent系统API"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from models import Park, ParkFactory
from data import DataGenerator
from agents import MonitorAgent, PlannerAgent, SchedulerAgent, EmergencyAgent
from engine import PredictorEngine, OptimizerEngine

app = FastAPI(
    title="主题公园运营调控Agent系统",
    description="迪士尼/环球影城园区运营智能调控API",
    version="1.0.0",
)

# 启用CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 存储园区实例
parks: Dict[str, Park] = {}
data_generators: Dict[str, DataGenerator] = {}
agents: Dict[str, Dict] = {}
engines: Dict[str, Dict] = {}


def initialize_park(park_type: str) -> Park:
    """初始化园区"""
    if park_type not in parks:
        park = ParkFactory.create_park(park_type)
        parks[park_type] = park
        
        # 初始化数据生成器
        data_generators[park_type] = DataGenerator(park)
        
        # 初始化Agents
        agents[park_type] = {
            "monitor": MonitorAgent(park),
            "planner": PlannerAgent(park),
            "scheduler": SchedulerAgent(park),
            "emergency": EmergencyAgent(park),
        }
        
        # 初始化引擎
        engines[park_type] = {
            "predictor": PredictorEngine(park),
            "optimizer": OptimizerEngine(park),
        }
        
        # 生成初始数据
        data_generators[park_type].update_park_state()
    
    return parks[park_type]


# ===== API Models =====

class ParkInfo(BaseModel):
    code: str
    name: str
    current_visitors: int
    max_capacity: int
    utilization: float
    overall_status: str


class AttractionStatus(BaseModel):
    id: str
    name: str
    wait_time: int
    status: str
    utilization: float


class ZoneStatus(BaseModel):
    id: str
    name: str
    visitors: int
    density: float
    congestion_level: int
    status: str


class Recommendation(BaseModel):
    type: str
    title: str
    description: str
    priority: int
    metrics: Dict


# ===== API Endpoints =====

@app.get("/")
async def root():
    return {
        "message": "主题公园运营调控Agent系统",
        "version": "1.0.0",
        "endpoints": [
            "/api/parks",
            "/api/parks/{park_type}/status",
            "/api/parks/{park_type}/attractions",
            "/api/parks/{park_type}/zones",
            "/api/parks/{park_type}/heatmap",
            "/api/parks/{park_type}/recommendations",
            "/api/parks/{park_type}/predictions",
        ],
    }


@app.get("/api/parks")
async def list_parks():
    """列出支持的园区"""
    return {
        "parks": [
            {"code": "disneyland", "name": "上海迪士尼"},
            {"code": "universal", "name": "北京环球影城"},
        ]
    }


@app.get("/api/parks/{park_type}/status")
async def get_park_status(park_type: str):
    """获取园区整体状态"""
    if park_type not in ["disneyland", "universal"]:
        raise HTTPException(status_code=404, detail="园区类型不存在")
    
    park = initialize_park(park_type)
    
    # 更新数据
    data_generators[park_type].update_park_state()
    
    return {
        "park": park.to_dict(),
        "attraction_summary": park.get_attraction_status_summary(),
        "zone_congestion": park.get_zone_congestion_map(),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/attractions")
async def get_attractions(
    park_type: str,
    zone: Optional[str] = None,
    status: Optional[str] = None,
):
    """获取设施列表及状态"""
    if park_type not in parks:
        initialize_park(park_type)
    
    park = parks[park_type]
    
    attractions = []
    for att_id, att in park.attractions.items():
        if zone and att.zone_id != zone:
            continue
        if status and att.status.value != status:
            continue
        
        attractions.append(att.to_dict())
    
    # 按等待时间排序
    attractions.sort(key=lambda x: x["current_wait_time"], reverse=True)
    
    return {
        "attractions": attractions,
        "count": len(attractions),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/zones")
async def get_zones(park_type: str):
    """获取区域状态"""
    if park_type not in parks:
        initialize_park(park_type)
    
    park = parks[park_type]
    
    zones = [zone.to_dict() for zone in park.zones.values()]
    
    # 按拥堵等级排序
    zones.sort(key=lambda x: x["congestion_level"], reverse=True)
    
    return {
        "zones": zones,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/heatmap")
async def get_heatmap(park_type: str):
    """获取园区热力图数据"""
    if park_type not in parks:
        initialize_park(park_type)
    
    monitor_agent = agents[park_type]["monitor"]
    heatmap_data = monitor_agent.get_heatmap_data()
    
    return {
        "heatmap": heatmap_data,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/recommendations")
async def get_recommendations(
    park_type: str,
    agent: Optional[str] = None,
    min_priority: int = Query(1, ge=1, le=5),
):
    """获取调控建议"""
    if park_type not in parks:
        initialize_park(park_type)
    
    all_recommendations = []
    
    # 运行指定Agent或所有Agent
    target_agents = [agent] if agent else ["monitor", "planner", "scheduler", "emergency"]
    
    for agent_name in target_agents:
        if agent_name in agents[park_type]:
            agent_instance = agents[park_type][agent_name]
            recs = agent_instance.run()
            
            for rec in recs:
                if rec.priority >= min_priority:
                    all_recommendations.append({
                        "agent": agent_name,
                        "type": rec.recommendation_type,
                        "title": rec.title,
                        "description": rec.description,
                        "priority": rec.priority,
                        "metrics": rec.metrics,
                        "actions": [
                            {
                                "type": a.action_type,
                                "target": a.target,
                                "priority": a.priority,
                                "reason": a.reason,
                            }
                            for a in rec.actions
                        ],
                    })
    
    # 按优先级排序
    all_recommendations.sort(key=lambda x: x["priority"], reverse=True)
    
    return {
        "recommendations": all_recommendations,
        "count": len(all_recommendations),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/alerts")
async def get_alerts(park_type: str):
    """获取当前预警"""
    if park_type not in parks:
        initialize_park(park_type)
    
    monitor_agent = agents[park_type]["monitor"]
    emergency_agent = agents[park_type]["emergency"]
    
    # 运行Agent获取最新预警
    monitor_agent.run()
    emergency_agent.run()
    
    monitor_alerts = monitor_agent.get_current_alerts()
    emergency_status = emergency_agent.get_emergency_status()
    
    return {
        "monitor_alerts": monitor_alerts,
        "emergency_status": emergency_status,
        "critical_count": len([a for a in monitor_alerts if a["priority"] == 5]),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/predictions")
async def get_predictions(
    park_type: str,
    minutes_ahead: int = Query(30, ge=5, le=180),
):
    """获取预测数据"""
    if park_type not in parks:
        initialize_park(park_type)
    
    predictor = engines[park_type]["predictor"]
    
    # 预测各设施等待时间
    attraction_predictions = {}
    for att_id in parks[park_type].attractions.keys():
        pred = predictor.predict_wait_time(att_id, minutes_ahead)
        if "error" not in pred:
            attraction_predictions[att_id] = pred
    
    # 预测区域拥堵
    zone_predictions = predictor.predict_zone_congestion(minutes_ahead)
    
    # 容量预警
    capacity_alert = predictor.get_capacity_alert_forecast(2)
    
    # 高峰时段预测
    peak_hours = predictor.get_peak_hours_forecast()
    
    return {
        "attraction_predictions": attraction_predictions,
        "zone_predictions": zone_predictions,
        "capacity_alert": capacity_alert,
        "peak_hours": peak_hours,
        "minutes_ahead": minutes_ahead,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/optimization")
async def get_optimization(park_type: str):
    """获取运营优化建议"""
    if park_type not in parks:
        initialize_park(park_type)
    
    optimizer = engines[park_type]["optimizer"]
    
    summary = optimizer.get_optimization_summary()
    
    return {
        "optimization": summary,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/parks/{park_type}/simulate")
async def simulate_update(park_type: str):
    """手动触发数据更新模拟"""
    if park_type not in parks:
        initialize_park(park_type)
    
    data_generators[park_type].update_park_state()
    
    return {
        "message": "数据已更新",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/route")
async def get_optimal_route(
    park_type: str,
    from_zone: str,
    to_zone: str,
):
    """获取最优路径"""
    if park_type not in parks:
        initialize_park(park_type)
    
    park = parks[park_type]
    
    path, distance = park.get_shortest_path(from_zone, to_zone)
    
    if not path:
        raise HTTPException(status_code=404, detail="无法找到路径")
    
    path_names = []
    for node in path:
        if node in park.zones:
            path_names.append(park.zones[node].name)
        elif node in park.attractions:
            path_names.append(park.attractions[node].name)
    
    return {
        "path": path,
        "path_names": path_names,
        "total_time": distance,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/parks/{park_type}/agents/status")
async def get_agent_status(park_type: str):
    """获取Agent状态"""
    if park_type not in parks:
        initialize_park(park_type)
    
    agent_statuses = {}
    for name, agent in agents[park_type].items():
        agent_statuses[name] = agent.get_status()
    
    return {
        "agents": agent_statuses,
        "timestamp": datetime.now().isoformat(),
    }


# 启动时初始化
@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    print("🎢 主题公园运营调控Agent系统启动")
    print("🔄 初始化园区数据...")
    initialize_park("disneyland")
    initialize_park("universal")
    print("✅ 系统就绪")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
