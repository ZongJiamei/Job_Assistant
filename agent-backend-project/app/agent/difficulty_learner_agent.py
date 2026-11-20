"""难点讲解智能体：一次让模型设计知识卡内容，再交给出图/播客。"""

from __future__ import annotations

import json
from typing import Any

from app.agent.workflows.common import ensure_list, invoke_json

# 火山播客 prompt_text 上限 500，留一点余量
PODCAST_PROMPT_MAX_CHARS = 480


def _text(value: Any, default: str = "") -> str:
    return str(value or default).strip() or default


class DifficultyLearnerAgent:
    """不查库、不出图；卡片写什么交给模型，代码只负责交给下游。"""

    def __init__(self, llm: Any = None):
        self.llm = llm

    def prepare_card(
        self,
        request_text: str,
        qa_object: list[dict] | None = None,
        provider: str = "deepseek",
    ) -> dict[str, Any]:
        """一次调用：让模型按「好知识卡」自己组织内容，不套固定栏目。"""
        prompt = f"""
你要为学习者做一张教学知识卡，不是填表，也不是写长文。

根据用户原话和可选面试问答，自己判断这张卡最该讲什么。
把复杂知识点抽象成几条能一眼看懂的短句，方便后面画成简约信息图：能对比就对比，能分层就分层，能配口诀或小例子就写上；不必硬凑栏目。

只输出 JSON：
{{
  "title": "卡片标题",
  "content": "卡片上要呈现的短句内容，由你组织"
}}

用户说得空，就结合问答或该主题最值得记住的一点来选题。

用户原话：
{request_text.strip()}

可选面试问答：
{json.dumps(qa_object or [], ensure_ascii=False)}
""".strip()
        data = invoke_json(self.llm, prompt, provider=provider)
        return {
            "title": _text(data.get("title"), "知识卡"),
            "content": _text(data.get("content")) or self._fallback_content(data),
        }

    @staticmethod
    def _fallback_content(data: dict[str, Any]) -> str:
        """模型若仍返回旧字段，收成一段正文，避免出图空内容。"""
        parts = [_text(data.get("summary"))]
        for item in ensure_list(data.get("points")):
            if isinstance(item, dict):
                title, tip = _text(item.get("title")), _text(item.get("tip"))
                parts.append(f"{title}：{tip}" if tip else title)
            elif _text(item):
                parts.append(_text(item))
        if data.get("pitfall"):
            parts.append(f"误区：{_text(data.get('pitfall'))}")
        if data.get("correct"):
            parts.append(f"正确：{_text(data.get('correct'))}")
        return "；".join(part for part in parts if part)

    @staticmethod
    def _card_copy(card: dict[str, Any]) -> str:
        title = _text(card.get("title"), "知识卡")
        content = _text(card.get("content"))
        return f"{title}。{content}" if content else title

    @staticmethod
    def build_image_prompt(card: dict[str, Any]) -> str:
        return (
            "教学信息图，简约线条风，可适当美化，加点图标。"
            "抽象简化复杂知识点，用简约图形表达核心逻辑；"
            "文字精简、大字清晰，文字不要太多，重点突出，适合快速理解。"
            "竖版中文，浅色干净背景，留白充足，不要堆满。"
            f"内容：{DifficultyLearnerAgent._card_copy(card)}。"
        )

    @staticmethod
    def build_podcast_topic(card: dict[str, Any]) -> str:
        """标题 + 正文末尾，总长不超过播客 prompt 上限。"""
        title = _text(card.get("title"), "知识卡")
        content = _text(card.get("content"))
        topic = f"{title}。{content}" if content else title
        if len(topic) <= PODCAST_PROMPT_MAX_CHARS:
            return topic
        # 超长保末尾（更新/结论更靠后）；标题若被切掉也无所谓，接口只卡长度
        return topic[-PODCAST_PROMPT_MAX_CHARS:]
