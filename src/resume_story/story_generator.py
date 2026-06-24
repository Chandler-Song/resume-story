"""Story generation module using LLM or fallback heuristics."""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field, asdict
from typing import Optional

from .resume_parser import Resume

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class TimelineEntry:
    """A single entry in the career timeline."""
    year: str = ""
    title: str = ""
    period: str = ""
    type: str = "chapter"  # chapter | turning_point | flashback | flash_forward
    scene: str = ""
    narrative: str = ""
    inner_voice: str = ""
    tech_weaved: str = ""
    highlight_quote: str = ""


@dataclass
class Story:
    """Narrative career story."""
    hero_name: str = ""
    hero_title: str = ""
    theme: str = ""
    opening: str = ""
    timeline: list[TimelineEntry] = field(default_factory=list)
    skills_as_story: str = ""
    education_origin: str = ""
    projects_as_legend: str = ""
    closing: str = ""
    signature_quote: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


# ---------------------------------------------------------------------------
# LLM Story Generation
# ---------------------------------------------------------------------------

_STORY_PROMPT = """你是一位资深职业叙事作家。请将以下简历数据转化为一个引人入胜的职业故事。

要求：
1. 找到贯穿整个职业生涯的核心主题（叙事主线）
2. 按时间序列排列重要事件
3. 适当使用叙事跳跃（倒叙 flashback、预叙 flash_forward）
4. 标记职业转折点（turning_point）
5. 使用文学化的小标题
6. 将技术技能融入叙事情节中，不要简单罗列
7. 为每个章节提炼一句点睛金句

简历数据：
---
{resume_json}
---

请严格按以下 JSON 格式返回：
{{
  "hero_name": "主角姓名",
  "hero_title": "身份标签",
  "theme": "叙事主线主题",
  "opening": "开头场景段落（2-3句话，设置场景氛围）",
  "timeline": [
    {{
      "year": "起始年份",
      "title": "章节标题（文学化）",
      "period": "时间区间",
      "type": "chapter/turning_point/flashback/flash_forward",
      "scene": "场景描写（1-2句）",
      "narrative": "叙事段落（3-5句，融入经历和技术）",
      "inner_voice": "内心独白（1句，第一人称）",
      "tech_weaved": "技术融入描述（如何将技术融入故事）",
      "highlight_quote": "金句（一句话总结这段经历）"
    }}
  ],
  "skills_as_story": "技能故事化描述（一段话，将技能融入叙事）",
  "education_origin": "教育背景起源故事（一段话）",
  "projects_as_legend": "项目传说（将重要项目写成传奇故事风格）",
  "closing": "结尾展望（2-3句话，面向未来）",
  "signature_quote": "点睛金句（一句话总结整个职业故事）"
}}

只返回 JSON，不要其他内容。"""


def _build_story_prompt(resume: Resume) -> str:
    """Build the LLM prompt for story generation."""
    return _STORY_PROMPT.format(resume_json=resume.to_json())


def generate_story_llm(
    resume: Resume,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    api_url: Optional[str] = None,
) -> Story:
    """Generate a narrative story from resume data using LLM.

    Falls back to basic story generation if LLM fails.
    """
    resolved_key = api_key or os.environ.get("LLM_API_KEY", "")
    resolved_url = api_url or os.environ.get("LLM_API_URL", "")
    resolved_model = model or "gpt-4o-mini"

    try:
        from llmdog import call_llm  # type: ignore[import-untyped]

        prompt = _build_story_prompt(resume)
        response = call_llm(
            prompt,
            model=resolved_model,
            api_key=resolved_key,
            api_url=resolved_url,
        )

        # Extract JSON from response
        json_str = response.strip()
        # Handle markdown code blocks
        code_block = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", json_str, re.DOTALL)
        if code_block:
            json_str = code_block.group(1)

        data = json.loads(json_str)
        return _parse_story_data(data)

    except Exception as e:
        logger.warning(f"LLM story generation failed: {e}. Using fallback.")
        return generate_story_fallback(resume)


def _parse_story_data(data: dict) -> Story:
    """Parse raw dict into a Story object."""
    timeline_entries = []
    for entry in data.get("timeline", []):
        timeline_entries.append(TimelineEntry(
            year=str(entry.get("year", "")),
            title=str(entry.get("title", "")),
            period=str(entry.get("period", "")),
            type=str(entry.get("type", "chapter")),
            scene=str(entry.get("scene", "")),
            narrative=str(entry.get("narrative", "")),
            inner_voice=str(entry.get("inner_voice", "")),
            tech_weaved=str(entry.get("tech_weaved", "")),
            highlight_quote=str(entry.get("highlight_quote", "")),
        ))

    return Story(
        hero_name=str(data.get("hero_name", "")),
        hero_title=str(data.get("hero_title", "")),
        theme=str(data.get("theme", "")),
        opening=str(data.get("opening", "")),
        timeline=timeline_entries,
        skills_as_story=str(data.get("skills_as_story", "")),
        education_origin=str(data.get("education_origin", "")),
        projects_as_legend=str(data.get("projects_as_legend", "")),
        closing=str(data.get("closing", "")),
        signature_quote=str(data.get("signature_quote", "")),
    )


# ---------------------------------------------------------------------------
# Fallback Story Generation (No LLM)
# ---------------------------------------------------------------------------

def generate_story_fallback(resume: Resume) -> Story:
    """Generate a basic narrative story without LLM."""
    hero_name = resume.name or "主人公"
    hero_title = resume.title or "专业人士"

    # Build theme from summary
    theme = resume.summary[:50] + "..." if len(resume.summary) > 50 else resume.summary
    if not theme:
        theme = f"一位{hero_title}的成长之路"

    # Build opening
    opening = f"{hero_name}，{hero_title}。"
    if resume.summary:
        opening += resume.summary

    # Build timeline from experiences
    timeline: list[TimelineEntry] = []
    for i, exp in enumerate(resume.experience):
        entry_type = "chapter"
        if i == 0:
            entry_type = "chapter"
        elif i == len(resume.experience) - 1:
            entry_type = "turning_point"

        # Extract year from period
        year = ""
        period_match = re.search(r"(\d{4})", exp.period)
        if period_match:
            year = period_match.group(1)

        title = f"{exp.role}的岁月" if exp.role else f"在{exp.company}的日子"
        scene = f"在{exp.company}，{hero_name}担任{exp.role}。" if exp.company else ""

        narrative = exp.highlights if exp.highlights else f"在{exp.company}的工作中积累了丰富的经验。"

        tech_weaved = ""
        if exp.tech_stack:
            tech_weaved = f"在这个过程中，{hero_name}熟练掌握了{exp.tech_stack}等技术。"

        highlight_quote = f"每一段经历都是成长的基石。"

        timeline.append(TimelineEntry(
            year=year,
            title=title,
            period=exp.period,
            type=entry_type,
            scene=scene,
            narrative=narrative,
            inner_voice='\u201c我在这段旅程中找到了自己的方向。\u201d',
            tech_weaved=tech_weaved,
            highlight_quote=highlight_quote,
        ))

    # If no experiences, create a minimal entry
    if not timeline:
        timeline.append(TimelineEntry(
            year="",
            title="起点",
            period="",
            type="chapter",
            scene="故事的开始...",
            narrative=f"{hero_name}开始了自己的职业旅程。",
            inner_voice='一切都是崭新的。',
            tech_weaved="",
            highlight_quote="每一段旅程都有起点。",
        ))

    # Skills as story
    skills_as_story = ""
    if resume.skills:
        skills_list = "、".join(resume.skills[:10])
        skills_as_story = f"在职业旅程中，{hero_name}掌握了众多技能：{skills_list}。这些技能构成了他/她的核心竞争力。"

    # Education origin
    education_origin = ""
    if resume.education:
        edu = resume.education[0]
        education_origin = f"在{edu.institution}，{hero_name}学习了{edu.degree}，为未来的职业发展奠定了坚实基础。"

    # Projects as legend
    projects_as_legend = ""
    if resume.projects:
        project_names = "、".join(p.name for p in resume.projects[:5])
        projects_as_legend = f"在这些项目中，{hero_name}参与了{project_names}等重要项目，每一个都书写着技术探索的传奇。"

    # Closing
    closing = f"{hero_name}的故事还在继续，未来充满无限可能。"

    # Signature quote
    signature_quote = f"每一段经历都是通往未来的阶梯。"

    return Story(
        hero_name=hero_name,
        hero_title=hero_title,
        theme=theme,
        opening=opening,
        timeline=timeline,
        skills_as_story=skills_as_story,
        education_origin=education_origin,
        projects_as_legend=projects_as_legend,
        closing=closing,
        signature_quote=signature_quote,
    )


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------

def generate_story(
    resume: Resume,
    *,
    use_llm: bool = True,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    api_url: Optional[str] = None,
) -> Story:
    """Generate a narrative career story from a Resume.

    Args:
        resume: Parsed resume data.
        use_llm: Whether to use LLM for story generation.
        model: LLM model name.
        api_key: LLM API key.
        api_url: LLM API URL.

    Returns:
        A Story object with narrative content.
    """
    if use_llm:
        return generate_story_llm(resume, model=model, api_key=api_key, api_url=api_url)
    return generate_story_fallback(resume)
