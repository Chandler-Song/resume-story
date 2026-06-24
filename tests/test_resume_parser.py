"""Tests for resume_parser module."""

import json
import tempfile
from pathlib import Path

import pytest
import yaml

from resume_story.resume_parser import (
    Experience,
    Education,
    Project,
    Resume,
    extract_text,
    parse_yaml,
    parse_json,
    parse_heuristic,
    parse_resume,
)


# ---------------------------------------------------------------------------
# Data Model Tests
# ---------------------------------------------------------------------------

class TestResume:
    def test_empty_resume(self):
        r = Resume()
        assert r.name == ""
        assert r.skills == []
        assert r.experience == []

    def test_to_dict(self):
        r = Resume(name="Alice", skills=["Python"])
        d = r.to_dict()
        assert d["name"] == "Alice"
        assert d["skills"] == ["Python"]

    def test_to_json(self):
        r = Resume(name="Alice")
        j = r.to_json()
        data = json.loads(j)
        assert data["name"] == "Alice"


# ---------------------------------------------------------------------------
# YAML / JSON Parsing Tests
# ---------------------------------------------------------------------------

class TestYAMLParsing:
    def test_parse_simple_yaml(self):
        yaml_content = """
name: John Doe
title: Software Engineer
summary: Experienced developer
skills:
  - Python
  - Go
experience:
  - company: Acme Corp
    role: Senior Engineer
    period: "2020.01 - 2023.12"
    highlights: Built microservices
    tech_stack: Go, Kubernetes
education:
  - institution: MIT
    degree: CS Bachelor
    period: "2014.09 - 2018.06"
    highlights: ""
projects:
  - name: ProjectX
    description: A cool project
    role: Lead
    tech_stack: Python
    url: https://example.com
languages:
  - English
certifications:
  - AWS SA
"""
        resume = parse_yaml(yaml_content)
        assert resume.name == "John Doe"
        assert resume.title == "Software Engineer"
        assert len(resume.skills) == 2
        assert resume.skills[0] == "Python"
        assert len(resume.experience) == 1
        assert resume.experience[0].company == "Acme Corp"
        assert resume.experience[0].role == "Senior Engineer"
        assert len(resume.education) == 1
        assert resume.education[0].institution == "MIT"
        assert len(resume.projects) == 1
        assert resume.projects[0].name == "ProjectX"
        assert resume.languages == ["English"]
        assert resume.certifications == ["AWS SA"]


class TestJSONParsing:
    def test_parse_simple_json(self):
        data = {
            "name": "Jane Smith",
            "title": "PM",
            "summary": "Product leader",
            "skills": ["Agile", "SQL"],
            "experience": [],
            "education": [],
            "projects": [],
            "languages": [],
            "certifications": [],
        }
        resume = parse_json(json.dumps(data))
        assert resume.name == "Jane Smith"
        assert resume.skills == ["Agile", "SQL"]


# ---------------------------------------------------------------------------
# Heuristic Parsing Tests
# ---------------------------------------------------------------------------

class TestHeuristicParsing:
    def test_parse_basic_text(self):
        text = """张明远
高级软件工程师

个人简介
拥有5年开发经验的全栈工程师

工作经历
字节跳动 - 高级工程师
2020.06 - 至今
主导核心系统重构
技术栈: Go, Kubernetes

教育背景
浙江大学 - 计算机科学 硕士
2016.09 - 2020.06
GPA 3.8

技能
Python, Go, TypeScript, Docker

项目经历
CloudFlow
开源工作流引擎
技术栈: Go, K8s

证书
AWS SA
CKA"""
        resume = parse_heuristic(text)
        assert resume.name == "张明远"
        assert resume.title == "高级软件工程师"
        assert len(resume.skills) >= 3
        assert len(resume.experience) >= 1
        assert len(resume.education) >= 1
        assert len(resume.projects) >= 1
        assert len(resume.certifications) >= 1


# ---------------------------------------------------------------------------
# File-based Tests
# ---------------------------------------------------------------------------

class TestParseResume:
    def test_parse_yaml_file(self, tmp_path):
        yaml_file = tmp_path / "resume.yaml"
        yaml_file.write_text("""
name: Test User
title: Developer
skills:
  - Python
experience: []
education: []
projects: []
languages: []
certifications: []
""", encoding="utf-8")
        resume = parse_resume(yaml_file)
        assert resume.name == "Test User"
        assert resume.skills == ["Python"]

    def test_parse_json_file(self, tmp_path):
        json_file = tmp_path / "resume.json"
        json_file.write_text(json.dumps({
            "name": "JSON User",
            "title": "QA",
            "skills": ["Selenium"],
            "experience": [],
            "education": [],
            "projects": [],
            "languages": [],
            "certifications": [],
        }), encoding="utf-8")
        resume = parse_resume(json_file)
        assert resume.name == "JSON User"

    def test_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            parse_resume(tmp_path / "nonexistent.yaml")

    def test_unsupported_format(self, tmp_path):
        docx_file = tmp_path / "resume.docx"
        docx_file.write_text("fake", encoding="utf-8")
        with pytest.raises(ValueError, match="Unsupported file format"):
            parse_resume(docx_file)

    def test_parse_txt_file_heuristic(self, tmp_path):
        txt_file = tmp_path / "resume.txt"
        txt_file.write_text("""李明
产品经理

个人简介
3年产品经验

工作经历
腾讯 - 产品经理
2021.03 - 至今
负责用户增长产品

技能
数据分析, 用户研究, Axure
""", encoding="utf-8")
        resume = parse_resume(txt_file)
        assert resume.name == "李明"
