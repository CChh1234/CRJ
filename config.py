"""
配置文件
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# API 配置
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

# 应用配置
APP_TITLE = os.getenv("APP_TITLE", "美业朋友圈写作智能体")
APP_ICON = os.getenv("APP_ICON", "💅")

# 生成配置
DEFAULT_VERSIONS = 3  # 默认生成3个版本
MAX_TOKENS = 2000  # 每次生成的最大token数
TEMPERATURE = 0.7  # 生成温度

# 页面配置
PAGE_CONFIG = {
    "page_title": APP_TITLE,
    "page_icon": APP_ICON,
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# 历史记录配置
HISTORY_FILE = "history.json"
MAX_HISTORY_ITEMS = 50  # 最多保存50条历史记录
