"""
美业朋友圈写作智能体核心
"""
import anthropic
from typing import List, Dict
import config
import prompts


class BeautyCircleAgent:
    """美业朋友圈写作智能体"""

    def __init__(self, api_key: str = None):
        """
        初始化智能体

        Args:
            api_key: Anthropic API密钥，如果不提供则从config读取
        """
        self.api_key = api_key or config.ANTHROPIC_API_KEY
        if not self.api_key or self.api_key == "your_api_key_here":
            raise ValueError("请先在 .env 文件中配置 ANTHROPIC_API_KEY")

        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = config.CLAUDE_MODEL

    def generate_content(
        self,
        framework_name: str,
        content: str,
        temperature: float = None
    ) -> Dict[str, any]:
        """
        生成朋友圈文案

        Args:
            framework_name: 写作框架名称
            content: 用户输入的产品/服务信息
            temperature: 生成温度，默认使用config中的配置

        Returns:
            包含生成结果的字典
        """
        # 验证框架是否存在
        if framework_name not in prompts.WRITING_FRAMEWORKS:
            return {
                "success": False,
                "error": f"框架 '{framework_name}' 不存在"
            }

        # 生成提示词
        user_prompt = prompts.generate_prompt(framework_name, content)
        if not user_prompt:
            return {
                "success": False,
                "error": "生成提示词失败"
            }

        # 调用Claude API
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=config.MAX_TOKENS,
                temperature=temperature or config.TEMPERATURE,
                system=prompts.SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ]
            )

            # 解析响应
            generated_text = response.content[0].text

            # 分割3个版本（假设AI会用某种分隔符）
            versions = self._parse_versions(generated_text)

            return {
                "success": True,
                "framework": framework_name,
                "input": content,
                "versions": versions,
                "raw_response": generated_text,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"API调用失败: {str(e)}"
            }

    def _parse_versions(self, text: str) -> List[str]:
        """
        解析生成的文本，提取3个版本

        Args:
            text: 原始生成文本

        Returns:
            包含3个版本的列表
        """
        versions = []

        # 尝试不同的分割方式
        # 方式1: 按照"版本"关键词分割
        if "版本" in text:
            parts = text.split("版本")
            for part in parts[1:]:  # 跳过第一个部分
                # 提取版本内容
                lines = part.strip().split("\n")
                version_text = "\n".join(lines[1:]).strip()
                if version_text:
                    versions.append(version_text)

        # 方式2: 按照数字序号分割（1. 2. 3. 或 【1】【2】【3】）
        elif any(marker in text for marker in ["1.", "【1】", "**1"]):
            # 尝试多种编号格式
            for pattern in [r"\d+\.", r"【\d+】", r"\*\*\d+\*\*", r"^\d+、"]:
                import re
                parts = re.split(pattern, text)
                if len(parts) > 1:
                    for part in parts[1:]:
                        version_text = part.strip()
                        if version_text:
                            # 清理可能的标题行
                            lines = version_text.split("\n")
                            clean_text = "\n".join([line for line in lines if line.strip()])
                            versions.append(clean_text)
                    break

        # 方式3: 按照分隔线分割
        elif "---" in text or "===" in text:
            separator = "---" if "---" in text else "==="
            parts = text.split(separator)
            for part in parts:
                version_text = part.strip()
                if version_text and len(version_text) > 20:  # 过滤太短的文本
                    versions.append(version_text)

        # 如果还是没有分割成功，尝试按照空行分割
        if len(versions) < 3:
            versions = []
            paragraphs = text.split("\n\n")
            for para in paragraphs:
                para = para.strip()
                if para and len(para) > 30:  # 有实质内容的段落
                    # 过滤掉纯标题行
                    if not (para.startswith("#") or para.startswith("版本") or para.endswith(":")):
                        versions.append(para)

        # 如果解析失败，返回整个文本作为一个版本
        if not versions:
            versions = [text.strip()]

        # 确保返回至少3个版本（如果少于3个，复制第一个）
        while len(versions) < 3 and versions:
            versions.append(versions[0])

        # 只返回前3个版本
        return versions[:3]

    def get_available_frameworks(self) -> List[Dict[str, str]]:
        """
        获取所有可用的写作框架

        Returns:
            框架列表，每个框架包含name和description
        """
        frameworks = []
        for name, info in prompts.WRITING_FRAMEWORKS.items():
            frameworks.append({
                "name": name,
                "description": info["description"]
            })
        return frameworks

    def validate_api_key(self) -> bool:
        """
        验证API密钥是否有效

        Returns:
            True if valid, False otherwise
        """
        try:
            # 尝试一个简单的API调用
            response = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[
                    {
                        "role": "user",
                        "content": "Hi"
                    }
                ]
            )
            return True
        except Exception as e:
            print(f"API密钥验证失败: {str(e)}")
            return False
