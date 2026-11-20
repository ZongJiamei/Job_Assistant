"""面试主考官智能体：从简历中提取提示词变量。"""

from __future__ import annotations

from typing import Any

from app.agent.workflows.common import invoke_json


class InterviewHostAgent:
    """只负责调用模型提取面试主考官提示词变量，不查询数据库。"""

    def __init__(self, llm: Any = None):
        self.llm = llm

    def extract_prompt_variables(
        self,
        resume_text: str,
        request_text: str,
        provider: str = "deepseek",
    ) -> dict[str, str | list[str]]:
        """从简历正文提取面试主考官提示词需要的变量。"""
        prompt = self._build_prompt(resume_text, request_text)
        data = invoke_json(self.llm, prompt, provider=provider)
        variables = {
            "target_job": str(data.get("target_job") or "候选目标岗位"),
            "target_level": str(data.get("target_level") or "中级"),
            "years_experience": str(data.get("years_experience") or ""),
            "target_skills": self._normalize_list(data.get("target_skills")),
            "project_experience": self._normalize_list(data.get("project_experience")),
            "weak_topics": self._normalize_list(data.get("weak_topics")),
            "opening_question": str(data.get("opening_question") or "请先用两分钟介绍一下你最近做过的一个项目。"),
        }
        if not variables["target_skills"]:
            variables["target_skills"] = ["简历中的核心技能"]
        if not variables["weak_topics"]:
            variables["weak_topics"] = ["项目深度", "技术原理", "问题排查"]
        return variables

    @staticmethod
    def _normalize_list(value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            value = [value]
        return [
            str(item).strip()
            for item in value
            if str(item).strip()
        ]

    def _build_prompt(self, resume_text: str, request_text: str) -> str:
        return f"""
你是面试主考官的面试前准备助手。请从面试背景上下文中提取主考官提示词需要注入的信息。

要求：
1. 只输出 JSON 对象，不要输出 Markdown，不要解释生成过程。
2. 内容必须基于面试背景上下文和用户请求，不要编造不存在的公司、项目或经历。
3. target_job 优先从用户请求、求职意向和项目背景中判断，无法判断时给出最匹配的岗位方向。
4. target_level 根据项目复杂度、年限、岗位描述判断，例如：初级、中级、高级、实习生、校招生。
5. years_experience 提取经验年限，无法判断时返回空字符串。
6. target_skills 提取 3 到 8 个主要技术栈或能力点。
7. project_experience 提取 1 到 3 条项目经历摘要，适合前端单行文本框展示。
8. weak_topics 提取 3 到 6 个面试中最需要重点追问或验证的方向。
9. opening_question 给出一句自然的语音面试第一问。

请返回 JSON 对象，字段包含：target_job、target_level、years_experience、target_skills、project_experience、weak_topics、opening_question。

用户请求：
{request_text.strip()}

面试背景上下文：
{resume_text.strip()}
""".strip()
