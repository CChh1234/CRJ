"""
12大问题肌自检智能体 - Streamlit应用
基于Claude AI的智能皮肤诊断系统
"""

import streamlit as st
import json
import os
from datetime import datetime
from typing import Dict, List
from dotenv import load_dotenv

from skin_agent import SkinDiagnosticAgent
from skin_knowledge import (
    get_all_skin_issues,
    get_skin_issue_info,
    get_skin_issue_names,
    get_diagnostic_questions,
    format_skin_issue_report
)
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL


# 历史记录管理
class DiagnosisHistoryManager:
    """诊断历史记录管理器"""

    def __init__(self, history_file: str = "diagnosis_history.json"):
        self.history_file = history_file

    def load_history(self) -> List[Dict]:
        """加载历史记录"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def save_history(self, history: List[Dict]) -> None:
        """保存历史记录"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            st.error(f"保存历史记录失败: {e}")

    def add_record(self, record: Dict) -> None:
        """添加新记录"""
        history = self.load_history()
        history.insert(0, record)
        # 只保留最近50条
        history = history[:50]
        self.save_history(history)

    def clear_history(self) -> None:
        """清空历史记录"""
        self.save_history([])


# 初始化会话状态
def init_session_state():
    """初始化Streamlit会话状态"""
    if 'diagnosis_result' not in st.session_state:
        st.session_state.diagnosis_result = None
    if 'history_manager' not in st.session_state:
        st.session_state.history_manager = DiagnosisHistoryManager()
    if 'agent' not in st.session_state:
        if ANTHROPIC_API_KEY:
            st.session_state.agent = SkinDiagnosticAgent(
                api_key=ANTHROPIC_API_KEY,
                model=CLAUDE_MODEL
            )
        else:
            st.session_state.agent = None
    if 'show_knowledge_base' not in st.session_state:
        st.session_state.show_knowledge_base = False


# 渲染侧边栏
def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.title("🔬 皮肤自检助手")

        # API状态
        st.subheader("📡 系统状态")
        if st.session_state.agent:
            st.success("✅ API 已连接")
        else:
            st.error("❌ API 未配置")
            st.info("请在 .env 文件中设置 ANTHROPIC_API_KEY")

        st.divider()

        # 知识库
        st.subheader("📚 问题肌知识库")
        if st.button("查看12大问题肌", use_container_width=True):
            st.session_state.show_knowledge_base = True

        if st.session_state.show_knowledge_base:
            st.info("知识库已在主页面显示")

        st.divider()

        # 历史记录
        st.subheader("📜 诊断历史")
        history = st.session_state.history_manager.load_history()

        if history:
            st.write(f"共 {len(history)} 条记录")

            for i, record in enumerate(history[:5]):
                with st.expander(f"记录 {i+1} - {record['timestamp'][:10]}"):
                    st.write(f"**识别问题：** {', '.join(record.get('identified_issues', ['未知']))}")
                    if st.button("查看详情", key=f"view_{i}"):
                        st.session_state.diagnosis_result = record

            if st.button("清空历史", use_container_width=True):
                st.session_state.history_manager.clear_history()
                st.rerun()
        else:
            st.info("暂无诊断记录")

        st.divider()

        # 关于
        st.subheader("ℹ️ 关于")
        st.caption("""
**12大问题肌自检智能体**

基于 Claude AI 的专业皮肤诊断系统

功能特点：
- 🎯 智能问题识别
- 💡 专业护理建议
- 📊 详细分析报告
- 📚 完整知识库
        """)


# 渲染知识库
def render_knowledge_base():
    """渲染知识库页面"""
    st.title("📚 12大问题肌知识库")
    st.write("了解各类皮肤问题的特征、成因和护理方案")

    skin_issues = get_all_skin_issues()

    # 创建3列布局
    cols = st.columns(3)

    for i, (name, info) in enumerate(skin_issues.items()):
        col_idx = i % 3
        with cols[col_idx]:
            with st.container(border=True):
                st.subheader(f"{info['icon']} {name}")
                st.caption(info['description'])

                with st.expander("查看详情"):
                    st.markdown("**主要特征**")
                    for char in info['characteristics'][:3]:
                        st.write(f"• {char}")

                    st.markdown("**护理要点**")
                    for sol in info['solutions'][:3]:
                        st.write(f"• {sol}")

    if st.button("返回诊断", use_container_width=True):
        st.session_state.show_knowledge_base = False
        st.rerun()


# 渲染主诊断页面
def render_diagnosis_page():
    """渲染主诊断页面"""
    st.title("🔬 12大问题肌智能自检")
    st.write("通过AI智能分析，快速识别你的皮肤问题并获得专业护理建议")

    if not st.session_state.agent:
        st.error("⚠️ 系统未配置，请先设置 ANTHROPIC_API_KEY")
        st.info("""
请按以下步骤配置：
1. 复制 .env.example 为 .env
2. 在 .env 中填入你的 ANTHROPIC_API_KEY
3. 重启应用
        """)
        return

    # 诊断表单
    st.subheader("📝 请描述你的皮肤状况")

    col1, col2 = st.columns([2, 1])

    with col1:
        # 皮肤类型选择
        skin_type = st.selectbox(
            "你的皮肤类型",
            ["请选择", "油性", "干性", "混合性", "中性", "不确定"],
            help="选择最符合你皮肤状况的类型"
        )

        # 皮肤困扰（多选）
        concerns = st.multiselect(
            "你的皮肤困扰（可多选）",
            [
                "容易泛红、刺痛",
                "经常长痘痘",
                "皮肤油腻",
                "皮肤干燥、紧绷",
                "有色斑、肤色不均",
                "肤色暗沉无光泽",
                "毛孔粗大",
                "有细纹、皱纹",
                "有红血丝",
                "有黑眼圈或眼袋",
                "护肤品容易过敏"
            ],
            help="可以选择多个困扰"
        )

        # 详细描述
        description = st.text_area(
            "详细描述你的皮肤状况",
            placeholder="例如：我的T区特别容易出油，到下午就油光满面，毛孔也比较粗大。两颊相对好一些，但有时会有点干。最近总是长痘痘，主要在额头和下巴...",
            height=150,
            help="描述越详细，诊断越准确"
        )

        char_count = len(description)
        st.caption(f"已输入 {char_count} 字")

    with col2:
        # 生活习惯
        st.markdown("**生活习惯**")

        sleep_habit = st.radio(
            "作息习惯",
            ["规律作息", "偶尔熬夜", "经常熬夜"],
            help="睡眠质量对皮肤影响很大"
        )

        water_intake = st.radio(
            "饮水习惯",
            ["每天足够", "偶尔不够", "经常不够"],
        )

        diet_habit = st.radio(
            "饮食习惯",
            ["清淡健康", "偶尔重口", "经常重口"],
        )

        # 高级设置
        with st.expander("⚙️ 高级设置"):
            temperature = st.slider(
                "诊断详细程度",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="数值越高，分析越详细和多样化"
            )

    # 诊断按钮
    st.divider()

    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])

    with col_btn1:
        diagnose_btn = st.button("🔍 开始诊断", type="primary", use_container_width=True)

    with col_btn2:
        clear_btn = st.button("🔄 清空表单", use_container_width=True)

    if clear_btn:
        st.rerun()

    # 执行诊断
    if diagnose_btn:
        # 验证输入
        if skin_type == "请选择":
            st.warning("请选择皮肤类型")
            return

        if not description or char_count < 20:
            st.warning("请详细描述你的皮肤状况（至少20字）")
            return

        # 构建生活习惯描述
        lifestyle = f"{sleep_habit}，{water_intake}水分，{diet_habit}饮食"

        # 开始诊断
        with st.spinner("🤖 AI正在分析你的皮肤状况，请稍候..."):
            result = st.session_state.agent.diagnose(
                user_description=description,
                skin_type=skin_type if skin_type != "请选择" else None,
                concerns=concerns if concerns else None,
                lifestyle=lifestyle,
                temperature=temperature
            )

            if result["success"]:
                # 保存结果到会话状态
                st.session_state.diagnosis_result = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "skin_type": skin_type,
                    "concerns": concerns,
                    "description": description,
                    "lifestyle": lifestyle,
                    "diagnosis": result["diagnosis"],
                    "identified_issues": result["identified_issues"],
                    "issue_reports": result["issue_reports"],
                    "usage": result["usage"]
                }

                # 保存到历史记录
                st.session_state.history_manager.add_record(
                    st.session_state.diagnosis_result
                )

                st.success("✅ 诊断完成！")
                st.rerun()

            else:
                st.error(f"❌ 诊断失败：{result['error']}")

    # 显示诊断结果
    if st.session_state.diagnosis_result:
        render_diagnosis_result(st.session_state.diagnosis_result)


# 渲染诊断结果
def render_diagnosis_result(result: Dict):
    """渲染诊断结果"""
    st.divider()
    st.header("📊 诊断报告")

    # 识别的问题肌
    st.subheader("🎯 识别结果")

    if result["identified_issues"]:
        issue_cols = st.columns(len(result["identified_issues"]))
        for i, issue in enumerate(result["identified_issues"]):
            with issue_cols[i]:
                info = get_skin_issue_info(issue)
                if info:
                    st.markdown(f"""
                    <div style='text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 10px; color: white;'>
                        <div style='font-size: 3em;'>{info['icon']}</div>
                        <div style='font-size: 1.2em; font-weight: bold;'>{issue}</div>
                    </div>
                    """, unsafe_allow_html=True)
    else:
        st.info("未能明确识别特定问题肌类型")

    st.divider()

    # AI诊断分析
    st.subheader("🤖 AI诊断分析")
    st.markdown(result["diagnosis"])

    st.divider()

    # 详细问题分析
    if result.get("issue_reports"):
        st.subheader("📋 详细问题分析")

        tabs = st.tabs([report["name"] for report in result["issue_reports"]])

        for i, report in enumerate(result["issue_reports"]):
            with tabs[i]:
                info = report["info"]

                # 特征
                with st.expander("🔍 主要特征", expanded=True):
                    for char in info["characteristics"]:
                        st.write(f"• {char}")

                # 成因
                with st.expander("❓ 形成原因"):
                    for cause in info["causes"]:
                        st.write(f"• {cause}")

                # 解决方案
                with st.expander("💡 护理方案", expanded=True):
                    for sol in info["solutions"]:
                        st.write(f"• {sol}")

    # Token使用情况
    with st.expander("📊 诊断信息"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("输入Token", result["usage"]["input_tokens"])
        with col2:
            st.metric("输出Token", result["usage"]["output_tokens"])
        with col3:
            total_tokens = result["usage"]["input_tokens"] + result["usage"]["output_tokens"]
            st.metric("总计Token", total_tokens)

        st.caption(f"诊断时间：{result['timestamp']}")

    # 操作按钮
    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔄 重新诊断", use_container_width=True):
            st.session_state.diagnosis_result = None
            st.rerun()

    with col2:
        if st.button("📚 查看知识库", use_container_width=True):
            st.session_state.show_knowledge_base = True
            st.rerun()


# 主函数
def main():
    """主函数"""
    # 页面配置
    st.set_page_config(
        page_title="12大问题肌自检智能体",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # 加载环境变量
    load_dotenv()

    # 初始化会话状态
    init_session_state()

    # 渲染侧边栏
    render_sidebar()

    # 根据状态渲染主页面
    if st.session_state.show_knowledge_base:
        render_knowledge_base()
    else:
        render_diagnosis_page()


if __name__ == "__main__":
    main()
