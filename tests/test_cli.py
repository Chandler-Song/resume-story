"""Tests for CLI module."""

from typer.testing import CliRunner

from resume_story.cli import app
from resume_story import __version__

runner = CliRunner()


class TestVersionCommand:
    def test_version_output(self):
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert __version__ in result.stdout


class TestParseCommand:
    def test_parse_yaml_file(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        yaml_file.write_text("""
name: CLI Test
title: Tester
skills:
  - Testing
experience: []
education: []
projects: []
languages: []
certifications: []
""", encoding="utf-8")

        result = runner.invoke(app, ["parse", str(yaml_file)])
        assert result.exit_code == 0
        assert "CLI Test" in result.stdout

    def test_parse_with_output(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        output_file = tmp_path / "output.json"
        yaml_file.write_text("""
name: Output Test
title: Developer
skills: []
experience: []
education: []
projects: []
languages: []
certifications: []
""", encoding="utf-8")

        result = runner.invoke(app, ["parse", str(yaml_file), "-o", str(output_file)])
        assert result.exit_code == 0
        assert output_file.exists()

    def test_parse_nonexistent_file(self):
        result = runner.invoke(app, ["parse", "/nonexistent/file.yaml"])
        assert result.exit_code != 0


class TestStoryCommand:
    def test_story_no_llm(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        output_file = tmp_path / "story.html"
        yaml_file.write_text("""
name: Story Test
title: Engineer
summary: Test summary
skills:
  - Python
experience:
  - company: TestCo
    role: Dev
    period: "2020.01 - 2023.12"
    highlights: Great work
    tech_stack: Python
education:
  - institution: TestU
    degree: CS
    period: "2016.09 - 2020.06"
    highlights: ""
projects: []
languages: []
certifications: []
""", encoding="utf-8")

        result = runner.invoke(app, [
            "story", str(yaml_file),
            "--no-llm",
            "-o", str(output_file),
        ])
        assert result.exit_code == 0
        assert output_file.exists()
        html = output_file.read_text(encoding="utf-8")
        assert "Story Test" in html

    def test_story_dashboard_style(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        output_file = tmp_path / "dashboard.html"
        yaml_file.write_text("""
name: Dashboard Test
title: PM
summary: Product manager
skills:
  - Agile
experience: []
education: []
projects: []
languages: []
certifications: []
""", encoding="utf-8")

        result = runner.invoke(app, [
            "story", str(yaml_file),
            "--no-llm",
            "--style", "dashboard",
            "-o", str(output_file),
        ])
        assert result.exit_code == 0
        assert output_file.exists()

    def test_story_invalid_style(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        yaml_file.write_text("""
name: Test
title: Dev
skills: []
experience: []
education: []
projects: []
languages: []
certifications: []
""", encoding="utf-8")

        result = runner.invoke(app, [
            "story", str(yaml_file),
            "--no-llm",
            "--style", "invalid",
        ])
        assert result.exit_code != 0

    def test_story_all_styles(self, tmp_path):
        """Verify all six template styles render without errors."""
        import pytest

        yaml_file = tmp_path / "resume.yaml"
        yaml_file.write_text("""
name: All Styles Test
title: Developer
summary: A test resume
skills:
  - Python
  - Go
experience:
  - company: TestCo
    role: Engineer
    period: "2020.01 - 2023.12"
    highlights: Built great things
    tech_stack: Python, Go
education:
  - institution: TestU
    degree: CS
    period: "2016.09 - 2020.06"
    highlights: Studied hard
projects:
  - name: CoolProject
    description: A cool project
    role: Lead
    tech_stack: Python, FastAPI
    url: https://example.com
languages:
  - English
certifications:
  - AWS SA
""", encoding="utf-8")

        for style_name in ["story", "dashboard", "immersive3d", "minimal", "bento", "retro"]:
            output_file = tmp_path / f"{style_name}.html"
            result = runner.invoke(app, [
                "story", str(yaml_file),
                "--no-llm",
                "--style", style_name,
                "-o", str(output_file),
            ])
            assert result.exit_code == 0, f"Style '{style_name}' failed: {result.output}"
            assert output_file.exists(), f"Style '{style_name}' did not produce output"
            html = output_file.read_text(encoding="utf-8")
            assert "All Styles Test" in html, f"Style '{style_name}' missing hero name"


class TestInitCommand:
    def test_init_creates_file(self, tmp_path):
        import os
        os.chdir(tmp_path)
        result = runner.invoke(app, ["init"])
        assert result.exit_code == 0
        assert (tmp_path / "resume.yaml").exists()
        content = (tmp_path / "resume.yaml").read_text(encoding="utf-8")
        assert "张明远" in content
        assert "experience:" in content

    def test_init_custom_output(self, tmp_path):
        output_file = tmp_path / "my_resume.yaml"
        result = runner.invoke(app, ["init", "-o", str(output_file)])
        assert result.exit_code == 0
        assert output_file.exists()
        content = output_file.read_text(encoding="utf-8")
        assert "skills:" in content

    def test_init_refuses_overwrite(self, tmp_path):
        import os
        os.chdir(tmp_path)
        existing = tmp_path / "resume.yaml"
        existing.write_text("original content", encoding="utf-8")
        result = runner.invoke(app, ["init"])
        assert result.exit_code != 0
        # Original content should be preserved
        assert existing.read_text(encoding="utf-8") == "original content"

    def test_init_force_overwrite(self, tmp_path):
        import os
        os.chdir(tmp_path)
        existing = tmp_path / "resume.yaml"
        existing.write_text("original content", encoding="utf-8")
        result = runner.invoke(app, ["init", "--force"])
        assert result.exit_code == 0
        content = existing.read_text(encoding="utf-8")
        assert "张明远" in content

    def test_init_output_in_subdirectory(self, tmp_path):
        output_file = tmp_path / "subdir" / "resume.yaml"
        result = runner.invoke(app, ["init", "-o", str(output_file)])
        assert result.exit_code == 0
        assert output_file.exists()

