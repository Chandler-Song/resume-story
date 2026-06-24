"""Visualization module: renders stories into standalone HTML pages."""

from __future__ import annotations

import logging
import webbrowser
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader

from .resume_parser import Resume
from .story_generator import Story

logger = logging.getLogger(__name__)

_TEMPLATE_DIR = Path(__file__).parent / "templates"

_VALID_STYLES = ("story", "dashboard", "immersive3d", "minimal", "bento", "retro")


def render_html(
    story: Story,
    resume: Resume,
    *,
    style: str = "story",
) -> str:
    """Render a Story + Resume into a standalone HTML string.

    Args:
        story: Narrative story data.
        resume: Parsed resume data.
        style: Template style — one of 'story', 'dashboard', 'immersive3d', 'minimal', 'bento', 'retro'.

    Returns:
        Complete HTML string.
    """
    if style not in _VALID_STYLES:
        raise ValueError(f"Invalid style '{style}'. Choose from: {', '.join(_VALID_STYLES)}")

    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=True,
    )

    template_name = f"{style}.html"
    template = env.get_template(template_name)

    html = template.render(
        story=story,
        resume=resume,
        story_dict=story.to_dict(),
        resume_dict=resume.to_dict(),
        style=style,
    )
    return html


def save_html(
    html: str,
    output_path: Path,
    *,
    open_browser: bool = False,
) -> Path:
    """Save rendered HTML to a file and optionally open in browser.

    Args:
        html: HTML string to save.
        output_path: Target file path.
        open_browser: Whether to open the file in the default browser.

    Returns:
        The resolved output path.
    """
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    logger.info(f"HTML saved to: {output_path}")

    if open_browser:
        webbrowser.open(output_path.as_uri())
        logger.info("Opened in browser.")

    return output_path
