"""Tests for story_generator module."""

from resume_story.resume_parser import Resume, Experience, Education, Project
from resume_story.story_generator import (
    TimelineEntry,
    Story,
    generate_story_fallback,
    generate_story,
)


def _make_sample_resume() -> Resume:
    return Resume(
        name="张明远",
        title="高级工程师",
        summary="8年全栈开发经验",
        skills=["Python", "Go", "Kubernetes", "React"],
        experience=[
            Experience(
                company="字节跳动",
                role="高级后端工程师",
                period="2021.03 - 至今",
                highlights="主导微服务架构设计",
                tech_stack="Go, Kubernetes",
            ),
            Experience(
                company="阿里巴巴",
                role="全栈开发工程师",
                period="2018.06 - 2021.02",
                highlights="电商平台核心优化",
                tech_stack="Java, React",
            ),
        ],
        education=[
            Education(
                institution="浙江大学",
                degree="计算机科学 硕士",
                period="2014.09 - 2016.06",
                highlights="分布式计算研究",
            ),
        ],
        projects=[
            Project(
                name="CloudFlow",
                description="云原生工作流引擎",
                role="核心维护者",
                tech_stack="Go, Kubernetes",
                url="https://github.com/example/cloudflow",
            ),
        ],
        languages=["中文（母语）", "英文（流利）"],
        certifications=["AWS SA", "CKA"],
    )


class TestStoryDataModel:
    def test_empty_story(self):
        s = Story()
        assert s.hero_name == ""
        assert s.timeline == []

    def test_story_to_dict(self):
        s = Story(hero_name="Alice", theme="Growth")
        d = s.to_dict()
        assert d["hero_name"] == "Alice"
        assert d["theme"] == "Growth"

    def test_story_to_json(self):
        s = Story(hero_name="Alice")
        j = s.to_json()
        assert '"hero_name": "Alice"' in j


class TestFallbackStoryGeneration:
    def test_generate_fallback_basic(self):
        resume = _make_sample_resume()
        story = generate_story_fallback(resume)

        assert story.hero_name == "张明远"
        assert story.hero_title == "高级工程师"
        assert story.theme != ""
        assert story.opening != ""
        assert len(story.timeline) >= 2
        assert story.closing != ""
        assert story.signature_quote != ""

    def test_generate_fallback_timeline_entries(self):
        resume = _make_sample_resume()
        story = generate_story_fallback(resume)

        for entry in story.timeline:
            assert isinstance(entry, TimelineEntry)
            assert entry.title != ""
            assert entry.narrative != ""
            assert entry.type in ("chapter", "turning_point", "flashback", "flash_forward")

    def test_generate_fallback_skills_story(self):
        resume = _make_sample_resume()
        story = generate_story_fallback(resume)

        assert "Python" in story.skills_as_story
        assert "Go" in story.skills_as_story

    def test_generate_fallback_education_origin(self):
        resume = _make_sample_resume()
        story = generate_story_fallback(resume)

        assert "浙江大学" in story.education_origin

    def test_generate_fallback_projects(self):
        resume = _make_sample_resume()
        story = generate_story_fallback(resume)

        assert "CloudFlow" in story.projects_as_legend

    def test_generate_fallback_empty_resume(self):
        resume = Resume()
        story = generate_story_fallback(resume)

        assert story.hero_name == "主人公"
        assert len(story.timeline) >= 1  # Should have at least one minimal entry

    def test_generate_story_no_llm(self):
        resume = _make_sample_resume()
        story = generate_story(resume, use_llm=False)

        assert story.hero_name == "张明远"
        assert len(story.timeline) >= 1
