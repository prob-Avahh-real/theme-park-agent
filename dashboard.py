"""Streamlit监控面板 - 主题公园运营调控Agent可视化"""
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# 页面配置
st.set_page_config(
    page_title="主题公园运营调控Agent",
    page_icon="🎢",
    layout="wide",
)

# API配置
API_BASE = "http://localhost:8000"

# 自定义样式
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1E88E5;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 15px;
        margin: 5px;
    }
    .alert-critical {
        background-color: #ffebee;
        border-left: 5px solid #c62828;
        padding: 10px;
        margin: 5px 0;
    }
    .alert-warning {
        background-color: #fff3e0;
        border-left: 5px solid #ef6c00;
        padding: 10px;
        margin: 5px 0;
    }
    .recommendation-item {
        background-color: #e3f2fd;
        border-radius: 5px;
        padding: 10px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)


def fetch_data(endpoint: str, park_type: str = "universal", params=None):
    """从API获取数据"""
    try:
        url = f"{API_BASE}/api/parks/{park_type}/{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"API请求失败: {e}")
        return None


# ===== 侧边栏 =====
with st.sidebar:
    st.image("https://img.icons8.com/color/96/theme-park.png", width=80)
    st.markdown("### 🎢 运营调控系统")
    
    # 园区选择
    park_type = st.selectbox(
        "选择园区",
        ["universal", "disneyland"],
        format_func=lambda x: "北京环球影城" if x == "universal" else "上海迪士尼",
    )
    
    st.divider()
    
    # 刷新控制
    auto_refresh = st.checkbox("自动刷新", value=True)
    refresh_interval = st.slider("刷新间隔(秒)", 5, 60, 10)
    
    if st.button("🔄 立即刷新"):
        st.rerun()
    
    st.divider()
    
    # 导航
    page = st.radio(
        "功能页面",
        ["📊 总览", "🔥 热力图", "🎢 设施状态", "📍 区域监控", "💡 调控建议", "📈 预测分析"],
    )


# ===== 总览页面 =====
if page == "📊 总览":
    st.markdown("<div class='main-header'>园区运营总览</div>", unsafe_allow_html=True)
    
    # 获取状态数据
    status_data = fetch_data("status", park_type)
    
    if status_data:
        park = status_data.get("park", {})
        summary = status_data.get("attraction_summary", {})
        zones = status_data.get("zone_congestion", {})
        
        # 关键指标
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "当前在园人数",
                f"{park.get('current_visitors', 0):,}",
                f"最大: {park.get('max_capacity', 0):,}",
            )
        
        with col2:
            utilization = park.get("utilization", 0) * 100
            st.metric(
                "园区承载率",
                f"{utilization:.1f}%",
                park.get("overall_status", "未知"),
            )
        
        with col3:
            st.metric(
                "运营设施数",
                f"{summary.get('operating', 0)}/{summary.get('total', 0)}",
            )
        
        with col4:
            avg_wait = summary.get("avg_wait_time", 0)
            st.metric("平均等待时间", f"{avg_wait:.0f}分钟")
        
        st.divider()
        
        # 区域拥堵情况
        st.markdown("### 📍 区域拥堵状况")
        
        zone_data = []
        for zone_id, zone_info in zones.items():
            zone_data.append({
                "区域": zone_info.get("name", zone_id),
                "游客数": zone_info.get("current_visitors", 0),
                "密度": zone_info.get("density", 0),
                "拥堵等级": zone_info.get("congestion_level", 0),
                "状态": zone_info.get("congestion_status", "未知"),
            })
        
        if zone_data:
            df_zones = pd.DataFrame(zone_data)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # 区域游客数柱状图
                fig = px.bar(
                    df_zones,
                    x="区域",
                    y="游客数",
                    color="拥堵等级",
                    color_continuous_scale=["green", "yellow", "orange", "red"],
                    title="各区域游客分布",
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # 拥堵状态饼图
                status_counts = df_zones["状态"].value_counts()
                fig = px.pie(
                    values=status_counts.values,
                    names=status_counts.index,
                    title="拥堵状态分布",
                    color=status_counts.index,
                    color_discrete_map={
                        "畅通": "#4caf50",
                        "正常": "#8bc34a",
                        "拥挤": "#ff9800",
                        "拥堵": "#f44336",
                    },
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
        
        st.divider()
        
        # 高等待设施
        st.markdown("### ⏱️ 高等待设施")
        high_wait = summary.get("high_wait_attractions", [])
        
        if high_wait:
            wait_data = []
            for att in high_wait:
                wait_data.append({
                    "设施": att.get("name", ""),
                    "等待时间": att.get("current_wait_time", 0),
                    "状态": att.get("status", ""),
                })
            
            df_wait = pd.DataFrame(wait_data)
            
            fig = px.bar(
                df_wait,
                x="设施",
                y="等待时间",
                color="等待时间",
                color_continuous_scale="reds",
                title="等待时间最长的设施",
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("当前没有高等待设施 👍")


# ===== 热力图页面 =====
elif page == "🔥 热力图":
    st.markdown("<div class='main-header'>园区热力图</div>", unsafe_allow_html=True)
    
    heatmap_data = fetch_data("heatmap", park_type)
    
    if heatmap_data and "heatmap" in heatmap_data:
        heatmap = heatmap_data["heatmap"]
        
        # 准备热力图数据
        zone_points = []
        for zone_id, zone in heatmap.get("zones", {}).items():
            zone_points.append({
                "x": zone.get("x", 0),
                "y": zone.get("y", 0),
                "name": zone.get("name", zone_id),
                "density": zone.get("density", 0),
                "visitors": zone.get("visitors", 0),
                "type": "区域",
            })
        
        att_points = []
        for att_id, att in heatmap.get("attractions", {}).items():
            att_points.append({
                "x": att.get("x", 0),
                "y": att.get("y", 0),
                "name": att.get("name", att_id),
                "wait_time": att.get("wait_time", 0),
                "status": att.get("status", ""),
                "type": "设施",
            })
        
        # 热力散点图
        fig = go.Figure()
        
        # 添加区域热力
        if zone_points:
            df_zones = pd.DataFrame(zone_points)
            fig.add_trace(go.Scatter(
                x=df_zones["x"],
                y=df_zones["y"],
                mode="markers+text",
                name="区域",
                text=df_zones["name"],
                textposition="top center",
                marker=dict(
                    size=df_zones["visitors"] / 20 + 20,
                    color=df_zones["density"],
                    colorscale="YlOrRd",
                    showscale=True,
                    colorbar=dict(title="密度"),
                ),
                hovertemplate="<b>%{text}</b><br>游客: %{customdata[0]}<br>密度: %{marker.color:.1f}<extra></extra>",
                customdata=df_zones[["visitors"]],
            ))
        
        # 添加设施点
        if att_points:
            df_atts = pd.DataFrame(att_points)
            operating = df_atts[df_atts["status"] == "operating"]
            
            fig.add_trace(go.Scatter(
                x=operating["x"],
                y=operating["y"],
                mode="markers",
                name="设施",
                marker=dict(
                    size=10,
                    color="blue",
                    symbol="diamond",
                ),
                hovertemplate="<b>%{text}</b><br>等待: %{customdata[0]}分钟<extra></extra>",
                text=operating["name"],
                customdata=operating[["wait_time"]],
            ))
        
        fig.update_layout(
            title="园区人流热力图",
            xaxis_title="",
            yaxis_title="",
            height=600,
            showlegend=True,
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # 图例说明
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("🟢 **畅通** - 密度 < 10")
        with col2:
            st.markdown("🟡 **正常** - 密度 10-30")
        with col3:
            st.markdown("🔴 **拥堵** - 密度 > 50")
    else:
        st.warning("无法加载热力图数据")


# ===== 设施状态页面 =====
elif page == "🎢 设施状态":
    st.markdown("<div class='main-header'>设施状态监控</div>", unsafe_allow_html=True)
    
    attractions_data = fetch_data("attractions", park_type)
    
    if attractions_data and "attractions" in attractions_data:
        attractions = attractions_data["attractions"]
        
        # 筛选器
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.multiselect(
                "状态筛选",
                ["operating", "closed", "maintenance", "temporary_stop"],
                default=["operating"],
            )
        
        with col2:
            wait_threshold = st.slider("最大等待时间", 0, 180, 180)
        
        with col3:
            sort_by = st.selectbox(
                "排序方式",
                ["等待时间", "利用率", "名称"],
            )
        
        # 筛选数据
        filtered = []
        for att in attractions:
            if att.get("status") in status_filter:
                if att.get("current_wait_time", 0) <= wait_threshold:
                    filtered.append(att)
        
        # 排序
        if sort_by == "等待时间":
            filtered.sort(key=lambda x: x.get("current_wait_time", 0), reverse=True)
        elif sort_by == "利用率":
            filtered.sort(key=lambda x: x.get("utilization", 0), reverse=True)
        
        # 显示设施卡片
        cols = st.columns(3)
        for i, att in enumerate(filtered[:12]):  # 最多显示12个
            with cols[i % 3]:
                wait_time = att.get("current_wait_time", 0)
                status = att.get("status", "")
                
                # 状态颜色
                if wait_time > 90:
                    color = "🔴"
                elif wait_time > 45:
                    color = "🟡"
                else:
                    color = "🟢"
                
                status_emoji = {
                    "operating": "✅",
                    "closed": "❌",
                    "maintenance": "🔧",
                    "temporary_stop": "⏸️",
                }.get(status, "❓")
                
                st.markdown(f"""
                <div style='background-color: #f8f9fa; padding: 15px; border-radius: 10px; margin: 5px 0;'>
                    <h4>{color} {att.get('name', '')}</h4>
                    <p>{status_emoji} 状态: {status}</p>
                    <p>⏱️ 等待: {wait_time}分钟</p>
                    <p>👥 队列: {att.get('queue_length', 0)}人</p>
                    <p>📊 利用率: {att.get('utilization', 0)*100:.0f}%</p>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.warning("无法加载设施数据")


# ===== 调控建议页面 =====
elif page == "💡 调控建议":
    st.markdown("<div class='main-header'>智能调控建议</div>", unsafe_allow_html=True)
    
    # 获取建议
    recs_data = fetch_data("recommendations", park_type, {"min_priority": 1})
    
    if recs_data and "recommendations" in recs_data:
        recommendations = recs_data["recommendations"]
        
        # 优先级筛选
        priority_filter = st.multiselect(
            "优先级筛选",
            [5, 4, 3, 2, 1],
            default=[5, 4, 3],
            format_func=lambda x: f"{'🔴' if x==5 else '🟠' if x==4 else '🟡' if x==3 else '🔵' if x==2 else '⚪'} P{x}",
        )
        
        # Agent筛选
        agent_filter = st.multiselect(
            "Agent筛选",
            ["monitor", "planner", "scheduler", "emergency"],
            default=["monitor", "planner", "scheduler", "emergency"],
            format_func=lambda x: {
                "monitor": "📊 监控Agent",
                "planner": "🗺️ 规划Agent",
                "scheduler": "⚙️ 调度Agent",
                "emergency": "🚨 应急Agent",
            }.get(x, x),
        )
        
        # 筛选
        filtered = [
            r for r in recommendations
            if r.get("priority") in priority_filter
            and r.get("agent") in agent_filter
        ]
        
        st.markdown(f"**共有 {len(filtered)} 条建议**")
        
        # 显示建议
        for rec in filtered:
            priority = rec.get("priority", 1)
            
            if priority == 5:
                css_class = "alert-critical"
                emoji = "🔴"
            elif priority == 4:
                css_class = "alert-warning"
                emoji = "🟠"
            else:
                css_class = "recommendation-item"
                emoji = "🟡" if priority == 3 else "🔵"
            
            agent_name = {
                "monitor": "监控Agent",
                "planner": "规划Agent",
                "scheduler": "调度Agent",
                "emergency": "应急Agent",
            }.get(rec.get("agent", ""), rec.get("agent", ""))
            
            with st.container():
                st.markdown(f"""
                <div class='{css_class}'>
                    <h4>{emoji} {rec.get('title', '')}</h4>
                    <p><b>来源:</b> {agent_name} | <b>优先级:</b> P{priority}</p>
                    <p>{rec.get('description', '')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # 展开详情
                with st.expander("查看详情"):
                    metrics = rec.get("metrics", {})
                    if metrics:
                        st.markdown("**相关指标:**")
                        for key, value in metrics.items():
                            st.write(f"- {key}: {value}")
                    
                    actions = rec.get("actions", [])
                    if actions:
                        st.markdown("**建议动作:**")
                        for action in actions:
                            st.write(f"- {action.get('type', '')}: {action.get('reason', '')}")
    else:
        st.info("暂无调控建议")


# ===== 预测分析页面 =====
elif page == "📈 预测分析":
    st.markdown("<div class='main-header'>预测分析</div>", unsafe_allow_html=True)
    
    minutes_ahead = st.slider("预测时间范围", 15, 120, 30, step=15)
    
    predictions_data = fetch_data("predictions", park_type, {"minutes_ahead": minutes_ahead})
    
    if predictions_data:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 设施等待预测")
            
            attr_preds = predictions_data.get("attraction_predictions", {})
            if attr_preds:
                pred_list = []
                for att_id, pred in attr_preds.items():
                    pred_list.append({
                        "设施": pred.get("attraction", att_id),
                        "当前等待": pred.get("current_wait", 0),
                        "预测等待": pred.get("predicted_wait", 0),
                        "置信度": pred.get("confidence", 0),
                    })
                
                df_preds = pd.DataFrame(pred_list)
                
                fig = px.scatter(
                    df_preds,
                    x="当前等待",
                    y="预测等待",
                    size="置信度",
                    hover_data=["设施"],
                    title="等待时间预测",
                )
                fig.add_shape(type="line", x0=0, y0=0, x1=180, y1=180, line=dict(dash="dash"))
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("### 📍 区域拥堵预测")
            
            zone_preds = predictions_data.get("zone_predictions", {})
            if zone_preds:
                zone_list = []
                for zone_id, pred in zone_preds.items():
                    zone_list.append({
                        "区域": pred.get("zone_name", zone_id),
                        "预测游客": pred.get("predicted_visitors", 0),
                        "预测密度": pred.get("predicted_density", 0),
                        "拥堵等级": pred.get("congestion_level", 0),
                    })
                
                df_zone_preds = pd.DataFrame(zone_list)
                
                fig = px.bar(
                    df_zone_preds,
                    x="区域",
                    y="预测密度",
                    color="拥堵等级",
                    color_continuous_scale=["green", "yellow", "orange", "red"],
                    title=f"{minutes_ahead}分钟后区域密度预测",
                )
                st.plotly_chart(fig, use_container_width=True)
        
        st.divider()
        
        # 容量预警
        capacity_alert = predictions_data.get("capacity_alert")
        if capacity_alert:
            st.markdown("### ⚠️ 容量预警")
            st.error(
                f"**{capacity_alert.get('message', '')}**\n\n"
                f"预计游客: {capacity_alert.get('predicted_visitors', 0):,}\n\n"
                f"承载率: {capacity_alert.get('predicted_utilization', 0)*100:.1f}%"
            )
        
        # 高峰时段
        peak_hours = predictions_data.get("peak_hours", [])
        if peak_hours:
            st.markdown("### ⏰ 预计高峰时段")
            
            peak_data = []
            for peak in peak_hours:
                peak_data.append({
                    "时段": f"{peak.get('hour', 0)}:00",
                    "预计人数": peak.get('estimated_visitors', 0),
                    "承载率": peak.get('utilization', 0) * 100,
                })
            
            df_peaks = pd.DataFrame(peak_data)
            
            fig = px.bar(
                df_peaks,
                x="时段",
                y="承载率",
                color="承载率",
                color_continuous_scale="reds",
                title="高峰时段预测",
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("无法加载预测数据")


# ===== 底部信息 =====
st.divider()
st.caption(f"🎢 主题公园运营调控Agent系统 v1.0 | 最后更新: {datetime.now().strftime('%H:%M:%S')}")

# 自动刷新
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()
