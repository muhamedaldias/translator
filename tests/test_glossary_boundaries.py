"""Regression tests: glossary matching must use whole lexical tokens."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation import TranslationEvaluator
from src.glossary import Glossary


def _glossary() -> Glossary:
    g = Glossary()
    g.add_term("API", "واجهة برمجة التطبيقات", domain="technology")
    g.add_term("server", "خادم", domain="technology")
    g.add_term("database", "قاعدة بيانات", domain="technology")
    return g


def test_relevant_terms_require_whole_word_matches():
    g = _glossary()
    assert g.get_relevant_terms("The capital city is large.") == []
    assert g.get_relevant_terms("Serverless computing") == []
    assert {t["en"] for t in g.get_relevant_terms("The server uses the API.")} == {
        "server", "API"
    }


def test_adherence_requires_whole_arabic_token_allows_clitics():
    g = _glossary()
    assert g.check_adherence("الخادمون مهمون", [{"en": "server", "ar": "خادم"}]) == 0.0
    assert g.check_adherence("الخادم مهم", [{"en": "server", "ar": "خادم"}]) == 100.0
    assert g.check_adherence("والخادم مهم", [{"en": "server", "ar": "خادم"}]) == 100.0
    assert g.check_adherence(
        "قاعدة بيانات كبيرة", [{"en": "database", "ar": "قاعدة بيانات"}]
    ) == 100.0


def test_tsr_uses_same_boundary_rule():
    ev = TranslationEvaluator()
    assert ev.tsr("الخادمون مهمون", [{"en": "server", "ar": "خادم"}]) == 0.0
    assert ev.tsr("والخادم مهم", [{"en": "server", "ar": "خادم"}]) == 100.0
