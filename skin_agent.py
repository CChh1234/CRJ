"""
皮肤问题诊断智能体
基于Claude AI的智能皮肤诊断系统
"""

import anthropic
from typing import Dict, List, Optional, Tuple
import json
from skin_knowledge import (
    SKIN_DIAGNOSTIC_SYSTEM_PROMPT,
    get_all_skin_issues,
    get_skin_issue_info,
    format_skin_issue_report
)


class SkinDiagnosticAgent:
    """皮肤诊断智能体"""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        """
        初始化智能体

        Args:
            api_key: Anthropic API密钥
            model: 使用的Claude模型
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.skin_issues = get_all_skin_issues()

    def diagnose(
        self,
        user_description: str,
        skin_type: Optional[str] = None,
        concerns: Optional[List[str]] = None,
        lifestyle: Optional[str] = None,
        temperature: float = 0.7
    ) -> Dict:
        """
        诊断皮肤问题

        Args:
            user_description: 用户对皮肤状况的描述
            skin_type: 皮肤类型
            concerns: 皮肤困扰列表
            lifestyle: 生活习惯
            temperature: 生成温度

        Returns:
            包含诊断结果的字典
        """
        try:
            # 构建诊断提示词
            prompt = self._build_diagnostic_prompt(
                user_description,
                skin_type,
                concerns,
                lifestyle
            )

            # 调用Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=3000,
                temperature=temperature,
                system=SKIN_DIAGNOSTIC_SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # 提取响应内容
            diagnosis_text = response.content[0].text

            # 识别问题肌类型
            identified_issues = self._identify_skin_issues(diagnosis_text, concerns)

            # 构建结果
            result = {
                "success": True,
                "diagnosis": diagnosis_text,
                "identified_issues": identified_issues,
                "issue_reports": [
                    {
                        "name": issue,
                        "info": get_skin_issue_info(issue),
                        "report": format_skin_issue_report(issue)
                    }
                    for issue in identified_issues
                ],
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }

            return result

        except anthropic.APIError as e:
            return {
                "success": False,
                "error": f"API错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"诊断失败: {str(e)}"
            }

    def _build_diagnostic_prompt(
        self,
        user_description: str,
        skin_type: Optional[str],
        concerns: Optional[List[str]],
        lifestyle: Optional[str]
    ) -> str:
        """构建诊断提示词"""

        prompt_parts = ["请根据以下信息，为客户进行皮肤诊断：\n"]

        # 皮肤类型
        if skin_type:
            prompt_parts.append(f"**皮肤类型：** {skin_type}")

        # 皮肤困扰
        if concerns:
            prompt_parts.append(f"**皮肤困扰：** {', '.join(concerns)}")

        # 生活习惯
        if lifestyle:
            prompt_parts.append(f"**生活习惯：** {lifestyle}")

        # 详细描述
        prompt_parts.append(f"\n**详细描述：**\n{user_description}")

        # 诊断要求
        prompt_parts.append("""
\n请提供：
1. **皮肤问题诊断**：识别客户的主要皮肤问题（从12大问题肌中选择，可能有多个）
2. **问题分析**：分析每个问题的成因
3. **护理建议**：提供具体、可操作的护理方案
4. **成分推荐**：推荐有效的护肤成分
5. **生活建议**：从作息、饮食等方面给出建议

请用专业但易懂的语言，分段清晰地回复。在回复开头明确列出识别到的问题肌类型（例如：【识别结果：敏感肌、色斑肌】）。
""")

        return "\n".join(prompt_parts)

    def _identify_skin_issues(
        self,
        diagnosis_text: str,
        concerns: Optional[List[str]] = None
    ) -> List[str]:
        """
        从诊断文本中识别问题肌类型

        Args:
            diagnosis_text: 诊断文本
            concerns: 用户选择的困扰

        Returns:
            识别到的问题肌类型列表
        """
        identified = []

        # 关键词映射
        keyword_mapping = {
            "敏感肌": ["敏感", "泛红", "刺痛", "屏障", "容易过敏"],
            "痘痘肌": ["痘痘", "痤疮", "粉刺", "闭口", "黑头", "痘印"],
            "油性肌": ["油性", "油腻", "油光", "皮脂分泌", "出油"],
            "干性肌": ["干性", "干燥", "缺水", "紧绷", "起皮", "脱屑"],
            "混合性肌": ["混合", "T区油", "两颊干"],
            "色斑肌": ["色斑", "斑点", "黄褐斑", "雀斑", "晒斑", "色素"],
            "暗沉肌": ["暗沉", "发黄", "发灰", "无光泽", "肤色不均"],
            "毛孔粗大": ["毛孔粗大", "毛孔明显", "粗糙"],
            "皱纹肌": ["皱纹", "细纹", "衰老", "松弛", "法令纹"],
            "红血丝肌": ["红血丝", "血丝", "毛细血管"],
            "屏障受损肌": ["屏障受损", "屏障破坏", "过度清洁"],
            "黑眼圈/眼袋": ["黑眼圈", "眼袋", "眼周", "泪沟"]
        }

        # 从诊断文本中匹配关键词
        diagnosis_lower = diagnosis_text.lower()
        for issue_name, keywords in keyword_mapping.items():
            for keyword in keywords:
                if keyword in diagnosis_text or keyword.lower() in diagnosis_lower:
                    if issue_name not in identified:
                        identified.append(issue_name)
                    break

        # 从用户困扰中推断
        if concerns:
            concern_mapping = {
                "容易泛红、刺痛": "敏感肌",
                "经常长痘痘": "痘痘肌",
                "皮肤油腻": "油性肌",
                "皮肤干燥、紧绷": "干性肌",
                "有色斑、肤色不均": "色斑肌",
                "肤色暗沉无光泽": "暗沉肌",
                "毛孔粗大": "毛孔粗大",
                "有细纹、皱纹": "皱纹肌",
                "有红血丝": "红血丝肌",
                "有黑眼圈或眼袋": "黑眼圈/眼袋",
                "护肤品容易过敏": "敏感肌"
            }

            for concern in concerns:
                if concern in concern_mapping:
                    issue = concern_mapping[concern]
                    if issue not in identified:
                        identified.append(issue)

        # 如果没有识别到任何问题，返回基于皮肤类型的默认判断
        if not identified and concerns:
            if "皮肤油腻" in concerns:
                identified.append("油性肌")
            if "皮肤干燥、紧绷" in concerns:
                identified.append("干性肌")

        return identified

    def get_quick_tips(self, issue_name: str) -> Optional[str]:
        """
        获取特定问题肌的快速护理提示

        Args:
            issue_name: 问题肌名称

        Returns:
            护理提示文本
        """
        issue = get_skin_issue_info(issue_name)
        if not issue:
            return None

        tips = f"""
{issue['icon']} **{issue['name']}快速护理提示**

{issue['description']}

**关键护理要点：**
{chr(10).join(f'{i+1}. {sol}' for i, sol in enumerate(issue['solutions'][:3]))}
"""
        return tips

    def compare_issues(self, issue_names: List[str]) -> str:
        """
        对比多个问题肌

        Args:
            issue_names: 问题肌名称列表

        Returns:
            对比分析文本
        """
        if not issue_names:
            return "请选择要对比的问题肌类型"

        comparison = "# 问题肌对比分析\n\n"

        for issue_name in issue_names:
            issue = get_skin_issue_info(issue_name)
            if issue:
                comparison += f"## {issue['icon']} {issue['name']}\n"
                comparison += f"**定义：** {issue['description']}\n\n"
                comparison += "**主要特征：** "
                comparison += "、".join(issue['characteristics'][:3])
                comparison += "\n\n"
                comparison += "**核心护理：** "
                comparison += "、".join(issue['solutions'][:2])
                comparison += "\n\n---\n\n"

        return comparison

    def validate_api_key(self) -> bool:
        """验证API密钥是否有效"""
        try:
            self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "test"}]
            )
            return True
        except Exception:
            return False


def quick_diagnose(api_key: str, description: str) -> Dict:
    """
    快速诊断接口

    Args:
        api_key: API密钥
        description: 皮肤描述

    Returns:
        诊断结果
    """
    agent = SkinDiagnosticAgent(api_key)
    return agent.diagnose(description)


# 示例使用
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")

    if api_key:
        agent = SkinDiagnosticAgent(api_key)

        # 测试诊断
        result = agent.diagnose(
            user_description="我的脸总是油油的，T区特别明显，而且经常长痘痘，毛孔也很粗大。",
            skin_type="油性",
            concerns=["皮肤油腻", "经常长痘痘", "毛孔粗大"]
        )

        if result["success"]:
            print("诊断结果：")
            print(result["diagnosis"])
            print(f"\n识别的问题肌：{', '.join(result['identified_issues'])}")
        else:
            print(f"诊断失败：{result['error']}")
    else:
        print("请设置ANTHROPIC_API_KEY环境变量")
