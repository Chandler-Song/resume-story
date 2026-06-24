"""Tests for visualizer module."""

import pytest

from resume_story.resume_parser import Resume, Experience
from resume_story.story_generator import Story, TimelineEntry, generate_story_fallback
from resume_story.visualizer import render_html, save_html, _VALID_STYLES


def _make_sample_data():
    resume = Resume(
        name="Test User",
        title="Developer",
        summary="Test summary",
        skills=["Python", "Go"],
        experience=[
            Experience(
                company="Test Corp",
                role="Engineer",
                period="2020.01 - 2023.12",
                highlights="Test highlights",
                tech_stack="Python",
            ),
        ],
    )
    story = generate_story_fallback(resume)
    return story, resume


class TestRenderHTML:
    def test_render_story_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="story")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html
        assert len(html) > 500  # Should be a substantial HTML document

    def test_render_dashboard_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="dashboard")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html

    def test_render_immersive3d_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="immersive3d")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html

    def test_render_minimal_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="minimal")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html

    def test_render_bento_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="bento")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html

    def test_render_retro_style(self):
        story, resume = _make_sample_data()
        html = render_html(story, resume, style="retro")

        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "Test User" in html

    def test_invalid_style_raises(self):
        story, resume = _make_sample_data()
        with pytest.raises(ValueError, match="Invalid style"):
            render_html(story, resume, style="nonexistent")

    def test_all_valid_styles(self):
        assert "story" in _VALID_STYLES
        assert "dashboard" in _VALID_STYLES
        assert "immersive3d" in _VALID_STYLES
        assert "minimal" in _VALID_STYLES
        assert "bento" in _VALID_STYLES
        assert "retro" in _VALID_STYLES
        assert len(_VALID_STYLES) == 6


class TestSaveHTML:
    def test_save_creates_file(self, tmp_path):
        output = tmp_path / "output.html"
        result = save_html("<html><body>Test</body></html>", output)

        assert result.exists()
        assert result.read_text(encoding="utf-8") == "<html><body>Test</body></html>"

    def test_save_creates_parent_dirs(self, tmp_path):
        output = tmp_path / "subdir" / "deep" / "output.html"
        result = save_html("<html>Test</html>", output)

        assert result.exists()

    def test_save_no_open_browser(self, tmp_path):
        output = tmp_path / "output.html"
        # Should not raise even without a browser
        result = save_html("<html>Test</html>", output, open_browser=False)
        assert result.exists()
