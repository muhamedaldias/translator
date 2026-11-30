"""Regression: chapter numbering, raw-byte checksums, per-chapter briefs."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.book import BookTranslator
from src.book_formats import TextHandler
from src.pipeline import JudgeResult

CLI = ROOT / "scripts" / "translate_book.py"


class StubPipeline:
    def build_brief(self, source_text, domain_hint=None, previous_context=None):
        return {
            "analysis": {}, "glossary_terms": [], "placeholder_map": {},
            "agent_prompts": [], "style_profile": {}, "previous_context": previous_context,
        }

    def validate(self, host_translation, brief):
        return {"passed": True, "issues": [], "score": 100}

    def run(self, source_text, domain_hint=None, previous_context=None):
        raise AssertionError("pipeline.run must not be called on a resume")


@pytest.fixture
def project(tmp_path):
    data = tmp_path / "proj" / "data"
    data.mkdir(parents=True)
    (data / "characters.json").write_text(json.dumps({"characters": []}), encoding="utf-8")
    (data / "places.json").write_text(json.dumps({"places": []}), encoding="utf-8")
    return tmp_path / "proj"


def _translator(project, out, pipeline=None):
    return BookTranslator(
        project_root=str(project), output_dir=str(out), pipeline=pipeline or StubPipeline()
    )


def test_text_handler_first_heading_is_chapter_one(tmp_path):
    p = tmp_path / "book.md"
    p.write_text("# Chapter One\n\nBody.\n\n# Chapter Two\n\nMore.\n", encoding="utf-8")
    segs = TextHandler().parse(str(p)).segments
    assert [(s.segment_type, s.chapter) for s in segs] == [
        ("heading", 1), ("paragraph", 1), ("heading", 2), ("paragraph", 2)
    ]


def test_text_handler_preamble_is_chapter_one(tmp_path):
    p = tmp_path / "book.md"
    p.write_text("Preface.\n\n# Chapter One\n\nBody.\n", encoding="utf-8")
    assert [s.chapter for s in TextHandler().parse(str(p)).segments] == [1, 1, 1]


@pytest.mark.parametrize("raw,expected", [
    (b"# Chapter One\n\nBody line.\n",
     "8db41cfb48c1d9ccb8228d6f6d983325e0df286761358a64ee115871137c10bb"),
    (b"# Chapter One\r\n\r\nBody line.\r\n",
     "e7027b1147851adf562ff5f7b07154d5b342ba98c5037d293e376fa76651cff0"),
    (b"\xef\xbb\xbf# Chapter One\n\nBody line.\n",
     "fe849793fd1ce9d99493bb333532dec9183b66bd3a1e3b4b48162aa46d548b80"),
    (b"\xef\xbb\xbf# Chapter One\r\n\r\nBody line.\r\n",
     "7b05525c45bcfa85f7dbfde06d11913440d8306d85869a86628b4ad105b181b3"),
])
def test_prepare_checksum_is_raw_bytes(project, tmp_path, raw, expected):
    src = tmp_path / "chapter_001.txt"
    src.write_bytes(raw)
    out = tmp_path / "out"
    tr = _translator(project, out)
    info = tr.prepare_chapter(source_path=str(src), chapter_id="1", output_dir=str(out))
    brief = json.loads(Path(info["brief_path"]).read_text(encoding="utf-8"))
    assert brief["checksum"] == expected


def test_crlf_chapter_resumes(project, tmp_path):
    src = tmp_path / "chapter_001.txt"
    src.write_bytes(b"# Chapter One\r\n\r\nBody.\r\n")
    out = tmp_path / "out"
    tr = _translator(project, out)
    info = tr.prepare_chapter(source_path=str(src), chapter_id="1", output_dir=str(out))
    for m in tr.manifest:
        if m.chapter == 1:
            m.status, m.output_path = "completed", str(tmp_path / "done.txt")
    (tmp_path / "done.txt").write_text("مترجم", encoding="utf-8")
    result = tr.translate_chapter(1, str(src))
    assert result["status"] == "already_completed"


def test_prepare_two_heading_markdown_creates_two_briefs(project, tmp_path):
    src = tmp_path / "book.md"
    src.write_text("# Chapter One\n\nBody.\n\n# Chapter Two\n\nMore.\n", encoding="utf-8")
    out, proj = tmp_path / "out", project
    proc = subprocess.run(
        [sys.executable, str(CLI), "--input", str(src), "--prepare",
         "--output", str(out), "--project-root", str(proj)],
        cwd=str(tmp_path), capture_output=True, text=True,
        env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stderr
    briefs = sorted(p.name for p in (out / "briefs").glob("*.brief.json"))
    assert briefs == ["chapter_001.brief.json", "chapter_002.brief.json"], briefs
    assert "2 chapter brief(s) prepared." in proc.stdout
