"""Regression: the manifest must live under --output, never leak into repo data/."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.book import BookTranslator
from src.pipeline import JudgeResult


class StubPipeline:
    def build_brief(self, source_text, domain_hint=None, previous_context=None):
        return {
            "analysis": {}, "glossary_terms": [], "placeholder_map": {},
            "agent_prompts": [], "style_profile": {}, "previous_context": previous_context,
        }

    def validate(self, host_translation, brief):
        return {"passed": True, "issues": [], "score": 100}

    def run(self, source_text, domain_hint=None, previous_context=None):
        return {
            "pipeline_id": "stub", "translation": "ترجمة",
            "judge": JudgeResult(score=91, passed=True, decision="approve"),
            "approved": True, "iterations": 1,
        }


@pytest.fixture
def project(tmp_path):
    data = tmp_path / "proj" / "data"
    data.mkdir(parents=True)
    (data / "characters.json").write_text(json.dumps({"characters": []}), encoding="utf-8")
    (data / "places.json").write_text(json.dumps({"places": []}), encoding="utf-8")
    return tmp_path / "proj"


def test_manifest_path_follows_output_dir(project, tmp_path):
    out = tmp_path / "out"
    tr = BookTranslator(project_root=str(project), output_dir=str(out), pipeline=StubPipeline())
    assert tr.manifest_path == out / "manifest.json"


def test_prepare_writes_manifest_under_output_not_repo_data(project, tmp_path):
    out = tmp_path / "out"
    src = tmp_path / "chapter_001.txt"
    src.write_text("Hello world.", encoding="utf-8")
    tr = BookTranslator(project_root=str(project), output_dir=str(out), pipeline=StubPipeline())
    tr.prepare_chapter(source_path=str(src), chapter_id="1", output_dir=str(out))
    assert (out / "manifest.json").exists()
    assert not (project / "data" / "manifest.json").exists()


def test_resume_uses_output_dir_manifest(project, tmp_path):
    out = tmp_path / "out"
    src = tmp_path / "chapter_001.txt"
    src.write_text("Resumable source.", encoding="utf-8")
    tr = BookTranslator(project_root=str(project), output_dir=str(out), pipeline=StubPipeline())
    assert tr.translate_chapter(1, str(src))["judge_score"] == 91
    tr2 = BookTranslator(project_root=str(project), output_dir=str(out), pipeline=StubPipeline())
    resumed = tr2.translate_chapter(1, str(src))
    assert resumed["status"] == "already_completed"
    assert resumed["judge_score"] == 91
    assert not (project / "data" / "manifest.json").exists()


def test_legacy_manifest_is_loaded_and_migrated(project, tmp_path):
    out = tmp_path / "out"
    legacy = project / "data" / "manifest.json"
    legacy.write_text(json.dumps([{
        "chapter": 1, "title": "chapter_001", "source_path": "/tmp/c1.txt",
        "output_path": "/tmp/c1.ar.txt", "checksum": "abc", "status": "completed",
        "pipeline_id": "old", "judge_score": 77,
    }]), encoding="utf-8")
    tr = BookTranslator(project_root=str(project), output_dir=str(out), pipeline=StubPipeline())
    assert len(tr.manifest) == 1
    assert tr.manifest[0].judge_score == 77
    assert (out / "manifest.json").exists()


def test_cli_prepare_manifest_under_output(project, tmp_path):
    out = tmp_path / "out"
    src = tmp_path / "book.md"
    src.write_text("# Book\n\nHello world.\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "translate_book.py"),
         "--prepare", "--input", str(src), "--output", str(out),
         "--project-root", str(project)],
        cwd=str(tmp_path), env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert (out / "manifest.json").exists()
    assert not (project / "data" / "manifest.json").exists()
