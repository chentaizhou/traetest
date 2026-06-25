"""
本体驱动的电费账单智能体 - Streamlit 交互界面

功能：
1. 自然语言对话
2. 账单数据展示
3. 用电异常检测
4. 智能洞察建议
"""

import os
import sys
import json
from datetime import datetime

import streamlit as st

# 确保模块路径正确
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.bill_agent import ElectricityBillAgent
from llm.llm_client import LLMConfig

# ==================== 页面配置 ====================

st.set_page_config(
    page_title="电费账单智能体",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== 自定义样式 ====================

st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #2D4A3E;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #7D9B8A;
        margin-bottom: 2rem;
    }
    .stat-card {
        background: linear-gradient(135deg, #F5F0E8 0%, #FAF7F2 100%);
        border-radius: 16px;
        padding: 1.2rem;
        border: 1px solid #E8DFD0;
    }
    .stat-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #2D4A3E;
    }
    .stat-label {
        font-size: 0.85rem;
        color: #7D9B8A;
    }
    .anomaly-high {
        background-color: #F0D5CC;
        border-left: 4px solid #D4765C;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 0.5rem;
    }
    .anomaly-medium {
        background-color: #FFF3E0;
        border-left: 4px solid #E5B39F;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 0.5rem;
    }
    .anomaly-low {
        background-color: #E8EDEB;
        border-left: 4px solid #7D9B8A;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 0.5rem;
    }
    .insight-card {
        background-color: #F5F0E8;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.5rem;
    }
    .chat-message-user {
        background-color: #2D4A3E;
        color: white;
        padding: 0.8rem 1rem;
        border-radius: 16px 16px 4px 16px;
        margin: 0.5rem 0;
        max-width: 80%;
        margin-left: auto;
    }
    .chat-message-assistant {
        background-color: #F5F0E8;
        color: #2D4A3E;
        padding: 0.8rem 1rem;
        border-radius: 16px 16px 16px 4px;
        margin: 0.5rem 0;
        max-width: 80%;
    }
</style>
""", unsafe_allow_html=True)

# ==================== 初始化 ====================

@st.cache_resource
def get_agent() -> ElectricityBillAgent:
    """获取智能体实例（缓存）"""
    try:
        config = LLMConfig.from_env()
        agent = ElectricityBillAgent(config)
    except ValueError as e:
        st.error(f"LLM 配置错误: {e}")
        st.info("请复制 .env.example 为 .env 并配置您的 LLM API Key")
        return None
    return agent


def init_session_state():
    """初始化会话状态"""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "data_loaded" not in st.session_state:
        st.session_state.data_loaded = False
    if "customer_id" not in st.session_state:
        st.session_state.customer_id = "61010412345678"


# ==================== 侧边栏 ====================

def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.markdown("### ⚡ 电费账单智能体")
        st.markdown("<p style='color: #7D9B8A; font-size: 0.9rem;'>基于本体驱动的用电分析与问答系统</p>", unsafe_allow_html=True)
        st.divider()

        # 数据加载
        st.markdown("#### 📊 数据管理")

        if not st.session_state.data_loaded:
            if st.button("加载模拟账单数据", type="primary", use_container_width=True):
                agent = get_agent()
                if agent:
                    count = agent.load_mock_data(st.session_state.customer_id, months=12)
                    st.session_state.data_loaded = True
                    st.success(f"已加载 {count} 个月的模拟账单数据")
                    st.rerun()
        else:
            st.success("✅ 数据已加载")
            if st.button("重新加载数据", use_container_width=True):
                st.session_state.data_loaded = False
                st.rerun()

        st.divider()

        # LLM 配置
        st.markdown("#### 🔧 LLM 配置")
        
        # 提供商选项（带描述）
        provider_options = {
            "openai": "OpenAI (GPT-4o)",
            "doubao": "豆包 (火山引擎) - 推荐",
            "deepseek": "DeepSeek - 超低价",
            "qwen": "通义千问 (阿里)",
            "glm": "智谱 GLM - 免费模型",
            "moonshot": "Moonshot Kimi",
            "ollama": "Ollama (本地)",
        }
        
        provider_display = st.selectbox(
            "提供商",
            list(provider_options.values()),
            index=1,  # 默认选中豆包
        )
        provider = list(provider_options.keys())[list(provider_options.values()).index(provider_display)]
        
        # 根据提供商显示不同的配置提示
        if provider == "doubao":
            st.info("豆包配置：API Key + Endpoint ID（如 ep-xxxx）")
            model_placeholder = "ep-xxxxxxxxxxxx"
            model_default = os.getenv("LLM_MODEL", "ep-xxxxxxxxxxxx")
        elif provider == "deepseek":
            st.info("DeepSeek：新用户送 500 万 tokens")
            model_placeholder = "deepseek-chat"
            model_default = os.getenv("LLM_MODEL", "deepseek-chat")
        elif provider == "glm":
            st.info("智谱 GLM-4-flash 完全免费")
            model_placeholder = "glm-4-flash"
            model_default = os.getenv("LLM_MODEL", "glm-4-flash")
        else:
            model_placeholder = "模型名称"
            model_default = os.getenv("LLM_MODEL", "")
        
        model = st.text_input("模型/Endpoint ID", value=model_default, placeholder=model_placeholder)
        api_key = st.text_input("API Key", type="password", value=os.getenv("LLM_API_KEY", ""))
        base_url = st.text_input("Base URL (可选)", value=os.getenv("LLM_BASE_URL", ""), placeholder="自动填充")

        if st.button("更新配置", use_container_width=True):
            os.environ["LLM_PROVIDER"] = provider
            os.environ["LLM_MODEL"] = model
            if api_key:
                os.environ["LLM_API_KEY"] = api_key
            if base_url:
                os.environ["LLM_BASE_URL"] = base_url
            st.success(f"配置已更新: {provider} / {model}")
            st.cache_resource.clear()
            st.rerun()

        st.divider()

        # TypeDB 图数据库配置
        st.markdown("#### 🗄️ TypeDB 配置")
        typedb_enabled = st.checkbox("启用 TypeDB 图数据库", value=False)
        typedb_address = st.text_input(
            "TypeDB 地址",
            value=os.getenv("TYPEDB_ADDRESS", "localhost:1729"),
            disabled=not typedb_enabled,
        )
        typedb_database = st.text_input(
            "数据库名称",
            value=os.getenv("TYPEDB_DATABASE", "electricity_bill_ontology"),
            disabled=not typedb_enabled,
        )

        if typedb_enabled:
            st.info(f"存储模式: TypeDB ({typedb_address}/{typedb_database})")
        else:
            st.info("存储模式: 内存 (仅当前会话有效)")

        st.divider()

        # MySQL 业务数据库配置
        st.markdown("#### 🗃️ MySQL 配置")
        mysql_enabled = st.checkbox("启用 MySQL 业务数据库", value=False)
        mysql_host = st.text_input(
            "MySQL 主机",
            value=os.getenv("MYSQL_HOST", "localhost"),
            disabled=not mysql_enabled,
        )
        mysql_port = st.text_input(
            "端口",
            value=os.getenv("MYSQL_PORT", "3306"),
            disabled=not mysql_enabled,
        )
        mysql_user = st.text_input(
            "用户名",
            value=os.getenv("MYSQL_USER", "root"),
            disabled=not mysql_enabled,
        )
        mysql_password = st.text_input(
            "密码",
            type="password",
            value=os.getenv("MYSQL_PASSWORD", ""),
            disabled=not mysql_enabled,
        )
        mysql_database = st.text_input(
            "数据库",
            value=os.getenv("MYSQL_DATABASE", "electricity_bill_agent"),
            disabled=not mysql_enabled,
        )

        if mysql_enabled:
            if st.button("连接 MySQL", use_container_width=True):
                os.environ["MYSQL_HOST"] = mysql_host
                os.environ["MYSQL_PORT"] = mysql_port
                os.environ["MYSQL_USER"] = mysql_user
                os.environ["MYSQL_PASSWORD"] = mysql_password
                os.environ["MYSQL_DATABASE"] = mysql_database
                st.cache_resource.clear()
                st.rerun()
            st.info(f"业务数据存储: MySQL ({mysql_host}:{mysql_port}/{mysql_database})")

        st.divider()
        st.markdown("<p style='color: #7D9B8A; font-size: 0.8rem;'>数据来源：国网陕西省电力公司<br>本体: TypeDB + 业务: MySQL</p>", unsafe_allow_html=True)


# ==================== 主页面 ====================

def render_header():
    """渲染页面头部"""
    st.markdown('<div class="main-header">⚡ 电费账单智能体</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">基于本体驱动的用电分析、异常检测与自然语言问答系统</div>', unsafe_allow_html=True)


def render_overview_cards(agent: ElectricityBillAgent):
    """渲染概览卡片"""
    if not st.session_state.data_loaded:
        return

    bills = agent.ontology.get_customer_bills(st.session_state.customer_id)
    if not bills:
        return

    latest = bills[-1]
    total_yearly = sum(b.usage.total_kwh for b in bills if b.usage.period_start.year == datetime.now().year)

    cols = st.columns(4)
    with cols[0]:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-label">本月用电</div>
            <div class="stat-value">{latest.usage.total_kwh:.1f} <span style="font-size:1rem">kWh</span></div>
        </div>
        """, unsafe_allow_html=True)
    with cols[1]:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-label">本月电费</div>
            <div class="stat-value">¥{latest.total_cost:.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with cols[2]:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-label">日均用电</div>
            <div class="stat-value">{latest.usage.avg_daily_kwh:.2f} <span style="font-size:1rem">kWh</span></div>
        </div>
        """, unsafe_allow_html=True)
    with cols[3]:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-label">年累计用电</div>
            <div class="stat-value">{total_yearly:.0f} <span style="font-size:1rem">kWh</span></div>
        </div>
        """, unsafe_allow_html=True)


def render_bill_trend(agent: ElectricityBillAgent):
    """渲染账单趋势"""
    if not st.session_state.data_loaded:
        return

    bills = agent.ontology.get_customer_bills(st.session_state.customer_id)
    if len(bills) < 2:
        return

    trend = agent.ontology.get_monthly_trend(st.session_state.customer_id)

    st.markdown("#### 📈 月度用电趋势")

    import pandas as pd
    df = pd.DataFrame(trend)

    tab1, tab2 = st.tabs(["用电量", "电费"])
    with tab1:
        st.line_chart(df.set_index("month")["kwh"])
    with tab2:
        st.line_chart(df.set_index("month")["cost"])


def render_anomaly_detection(agent: ElectricityBillAgent):
    """渲染异常检测"""
    if not st.session_state.data_loaded:
        return

    st.markdown("#### 🚨 用电异常检测")

    result = agent.detect_anomalies(st.session_state.customer_id)

    # 风险分数
    risk_score = result["risk_score"]
    risk_color = "#D4765C" if risk_score > 60 else "#E5B39F" if risk_score > 30 else "#7D9B8A"
    risk_text = "高危" if risk_score > 60 else "中危" if risk_score > 30 else "正常"

    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
        <div style="width: 80px; height: 80px; border-radius: 50%; background: conic-gradient({risk_color} {risk_score * 3.6}deg, #E8DFD0 0deg); display: flex; align-items: center; justify-content: center;">
            <div style="width: 60px; height: 60px; border-radius: 50%; background: white; display: flex; align-items: center; justify-content: center; flex-direction: column;">
                <span style="font-size: 1.2rem; font-weight: 700; color: {risk_color};">{risk_score:.0f}</span>
                <span style="font-size: 0.7rem; color: #7D9B8A;">风险分</span>
            </div>
        </div>
        <div>
            <div style="font-size: 1.1rem; font-weight: 600; color: #2D4A3E;">检测状态：{risk_text}</div>
            <div style="color: #7D9B8A; font-size: 0.9rem;">{result['summary']}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 异常列表
    for anomaly in result["anomalies"]:
        severity_class = f"anomaly-{anomaly['severity']}"
        st.markdown(f"""
        <div class="{severity_class}">
            <div style="font-weight: 600; color: #2D4A3E; margin-bottom: 0.3rem;">
                {'🔴' if anomaly['severity'] == 'high' else '🟡' if anomaly['severity'] == 'medium' else '🟢'} 
                {anomaly['description']}
            </div>
            {'<div style="color: #7D9B8A; font-size: 0.85rem; margin-top: 0.3rem;">💡 建议：' + anomaly['suggestion'] + '</div>' if anomaly.get('suggestion') else ''}
        </div>
        """, unsafe_allow_html=True)


def render_insights(agent: ElectricityBillAgent):
    """渲染智能洞察"""
    if not st.session_state.data_loaded:
        return

    st.markdown("#### 💡 智能洞察")

    insights = agent.get_insights(st.session_state.customer_id)

    if not insights:
        st.info("暂无洞察，请加载更多数据")
        return

    for insight in insights:
        icon = {
            "trend": "📊",
            "warning": "⚠️",
            "alert": "🚨",
            "saving": "💰",
        }.get(insight["category"], "💡")

        st.markdown(f"""
        <div class="insight-card">
            <div style="font-weight: 600; color: #2D4A3E; margin-bottom: 0.3rem;">
                {icon} {insight['title']}
            </div>
            <div style="color: #4A6B5B; font-size: 0.9rem; margin-bottom: 0.3rem;">
                {insight['description']}
            </div>
            <div style="color: #7D9B8A; font-size: 0.85rem;">
                → {insight['action']}
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_chat(agent: ElectricityBillAgent):
    """渲染对话界面"""
    st.markdown("#### 💬 自然语言问答")

    # 显示历史消息
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-message-user">{msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-message-assistant">{msg["content"]}</div>', unsafe_allow_html=True)

    # 输入框
    if not st.session_state.data_loaded:
        st.info("请先加载账单数据，再进行对话")
        return

    with st.container():
        col1, col2 = st.columns([6, 1])
        with col1:
            user_input = st.text_input(
                "输入您的问题...",
                placeholder="例如：我这个月电费为什么涨了？/ 分析一下我的用电情况 / 怎么节省电费？",
                key="user_input",
                label_visibility="collapsed",
            )
        with col2:
            send_button = st.button("发送", use_container_width=True, type="primary")

    if send_button and user_input.strip():
        # 添加用户消息
        st.session_state.messages.append({"role": "user", "content": user_input})

        # 获取回复
        with st.spinner("智能体思考中..."):
            response = agent.chat(user_input, st.session_state.customer_id)

        # 添加助手消息
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

    # 快捷问题
    st.markdown("<p style='color: #7D9B8A; font-size: 0.85rem; margin-top: 1rem;'>快捷问题：</p>", unsafe_allow_html=True)
    quick_questions = [
        "分析一下我的用电情况",
        "这个月电费为什么比平时高？",
        "如何节省电费？",
        "解释一下阶梯电价",
        "我的用电有什么异常吗？",
    ]
    cols = st.columns(len(quick_questions))
    for i, q in enumerate(quick_questions):
        with cols[i]:
            if st.button(q, key=f"quick_{i}", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": q})
                with st.spinner("智能体思考中..."):
                    response = agent.chat(q, st.session_state.customer_id)
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()


# ==================== 主函数 ====================

def main():
    """主函数"""
    init_session_state()
    render_sidebar()
    render_header()

    agent = get_agent()
    if not agent:
        st.warning("请先配置 LLM 参数")
        return

    # 概览卡片
    render_overview_cards(agent)
    st.divider()

    # 主内容区
    tab1, tab2, tab3, tab4 = st.tabs(["📈 趋势分析", "🚨 异常检测", "💡 智能洞察", "💬 智能问答"])

    with tab1:
        render_bill_trend(agent)

    with tab2:
        render_anomaly_detection(agent)

    with tab3:
        render_insights(agent)

    with tab4:
        render_chat(agent)


if __name__ == "__main__":
    main()
