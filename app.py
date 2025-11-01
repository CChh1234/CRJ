"""
美业朋友圈写作智能体 - Streamlit Web应用
"""
import streamlit as st
import json
import os
from datetime import datetime
from agent import BeautyCircleAgent
import config


# 页面配置
st.set_page_config(**config.PAGE_CONFIG)


class HistoryManager:
    """历史记录管理器"""

    def __init__(self, filename: str = config.HISTORY_FILE):
        self.filename = filename

    def load_history(self) -> list:
        """加载历史记录"""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                st.error(f"加载历史记录失败: {str(e)}")
                return []
        return []

    def save_history(self, history: list):
        """保存历史记录"""
        try:
            # 只保留最近的记录
            history = history[-config.MAX_HISTORY_ITEMS:]
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            st.error(f"保存历史记录失败: {str(e)}")

    def add_record(self, framework: str, input_text: str, versions: list):
        """添加一条历史记录"""
        history = self.load_history()
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "framework": framework,
            "input": input_text,
            "versions": versions
        }
        history.append(record)
        self.save_history(history)

    def clear_history(self):
        """清空历史记录"""
        if os.path.exists(self.filename):
            os.remove(self.filename)


def init_session_state():
    """初始化会话状态"""
    if 'agent' not in st.session_state:
        try:
            st.session_state.agent = BeautyCircleAgent()
        except ValueError as e:
            st.session_state.agent = None
            st.session_state.api_error = str(e)

    if 'history_manager' not in st.session_state:
        st.session_state.history_manager = HistoryManager()

    if 'generated_versions' not in st.session_state:
        st.session_state.generated_versions = []

    if 'current_framework' not in st.session_state:
        st.session_state.current_framework = None


def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.title("📋 功能菜单")

        # API状态检查
        if st.session_state.agent is None:
            st.error("⚠️ API未配置")
            st.info("请在 .env 文件中配置 ANTHROPIC_API_KEY")
        else:
            st.success("✅ API已配置")

        st.divider()

        # 历史记录
        st.subheader("📚 历史记录")

        history = st.session_state.history_manager.load_history()

        if history:
            st.write(f"共 {len(history)} 条记录")

            # 显示最近的5条记录
            for i, record in enumerate(reversed(history[-5:])):
                with st.expander(f"{record['timestamp']} - {record['framework']}", expanded=False):
                    st.write("**输入内容：**")
                    st.write(record['input'][:100] + "..." if len(record['input']) > 100 else record['input'])

                    st.write("**生成版本数：**", len(record.get('versions', [])))

                    # 查看完整记录按钮
                    if st.button(f"查看详情", key=f"view_{i}"):
                        st.session_state.view_record = record

            # 清空历史按钮
            if st.button("🗑️ 清空历史", type="secondary"):
                st.session_state.history_manager.clear_history()
                st.rerun()
        else:
            st.info("暂无历史记录")

        st.divider()

        # 关于
        st.subheader("ℹ️ 关于")
        st.write("""
        **美业朋友圈写作智能体**

        - 18种专业写作框架
        - 一键生成3个版本
        - 自动保存历史记录

        Powered by Claude AI
        """)


def render_main_content():
    """渲染主内容区"""
    st.title(f"{config.APP_ICON} {config.APP_TITLE}")

    # 检查API是否可用
    if st.session_state.agent is None:
        st.error("请先配置 API 密钥")
        st.code("""
# 在 .env 文件中添加：
ANTHROPIC_API_KEY=your_api_key_here
        """)
        st.stop()

    # 获取可用框架
    frameworks = st.session_state.agent.get_available_frameworks()
    framework_names = [f["name"] for f in frameworks]
    framework_descriptions = {f["name"]: f["description"] for f in frameworks}

    # 创建两列布局
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📝 输入产品/服务信息")

        # 产品/服务信息输入
        content = st.text_area(
            "请详细描述你的产品或服务",
            height=150,
            placeholder="例如：我们店新推出的韩式半永久纹眉服务，采用进口色料，由资深纹绣师操作，效果自然持久...",
            help="描述越详细，生成的文案越精准"
        )

    with col2:
        st.subheader("🎯 选择写作框架")

        # 框架选择
        selected_framework = st.selectbox(
            "选择一个写作框架",
            framework_names,
            help="不同框架适合不同的营销场景"
        )

        # 显示框架说明
        if selected_framework:
            st.info(f"💡 {framework_descriptions[selected_framework]}")

        # 高级设置
        with st.expander("⚙️ 高级设置"):
            temperature = st.slider(
                "创意程度",
                min_value=0.0,
                max_value=1.0,
                value=config.TEMPERATURE,
                step=0.1,
                help="数值越高，生成的文案越有创意但可能不太稳定"
            )

    # 生成按钮
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        generate_btn = st.button("🚀 生成文案", type="primary", use_container_width=True)
    with col2:
        if st.session_state.generated_versions:
            if st.button("🔄 重新生成", use_container_width=True):
                generate_btn = True

    # 生成文案
    if generate_btn:
        if not content.strip():
            st.warning("⚠️ 请先输入产品/服务信息")
        else:
            with st.spinner("🎨 正在生成文案，请稍候..."):
                result = st.session_state.agent.generate_content(
                    framework_name=selected_framework,
                    content=content,
                    temperature=temperature
                )

                if result["success"]:
                    st.session_state.generated_versions = result["versions"]
                    st.session_state.current_framework = selected_framework

                    # 保存到历史记录
                    st.session_state.history_manager.add_record(
                        framework=selected_framework,
                        input_text=content,
                        versions=result["versions"]
                    )

                    # 显示token使用情况
                    st.success(f"✅ 生成成功！使用 {result['usage']['input_tokens']} 输入tokens，{result['usage']['output_tokens']} 输出tokens")
                else:
                    st.error(f"❌ 生成失败：{result['error']}")

    # 显示生成的版本
    if st.session_state.generated_versions:
        st.divider()
        st.subheader(f"✨ 生成结果 - {st.session_state.current_framework}")

        # 创建标签页显示3个版本
        tabs = st.tabs([f"📄 版本 {i+1}" for i in range(len(st.session_state.generated_versions))])

        for i, tab in enumerate(tabs):
            with tab:
                if i < len(st.session_state.generated_versions):
                    version_text = st.session_state.generated_versions[i]

                    # 显示文案
                    st.markdown("### 文案内容")
                    st.text_area(
                        f"版本 {i+1}",
                        value=version_text,
                        height=200,
                        key=f"version_{i}",
                        label_visibility="collapsed"
                    )

                    # 复制按钮和字数统计
                    col1, col2, col3 = st.columns([1, 1, 2])
                    with col1:
                        st.button(
                            f"📋 复制版本 {i+1}",
                            key=f"copy_{i}",
                            help="点击复制到剪贴板"
                        )
                    with col2:
                        char_count = len(version_text)
                        st.metric("字数", char_count)


def render_history_detail():
    """渲染历史记录详情"""
    if 'view_record' in st.session_state:
        record = st.session_state.view_record

        st.subheader(f"📖 历史记录详情 - {record['timestamp']}")

        st.write("**框架：**", record['framework'])
        st.write("**输入内容：**")
        st.text_area("输入", value=record['input'], height=100, disabled=True)

        st.write("**生成版本：**")
        for i, version in enumerate(record.get('versions', [])):
            with st.expander(f"版本 {i+1}", expanded=i == 0):
                st.text_area(f"v{i+1}", value=version, height=150, disabled=True, label_visibility="collapsed")

        if st.button("← 返回"):
            del st.session_state.view_record
            st.rerun()


def main():
    """主函数"""
    # 初始化
    init_session_state()

    # 检查是否在查看历史详情
    if 'view_record' in st.session_state:
        render_history_detail()
    else:
        # 渲染侧边栏
        render_sidebar()

        # 渲染主内容
        render_main_content()


if __name__ == "__main__":
    main()
