"""Regression tests: post-edit must preserve protected spans byte-for-byte."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.pipeline import TranslationPipeline

SPAN1 = "{{الإسلامُ}}"
SPAN2 = "`سَلَام`"
SOURCE = f"Use {SPAN1} and {SPAN2} verbatim."
PROSE = "مُسْلِمٌ إِسْلَامٌ"
TRANSLATION = f"الحاسوب جاهز. {PROSE}. {SPAN1} {SPAN2}."
EXPECTED_TRANSLATION = f"الحاسوب جاهز. مسلم اسلام. {SPAN1} {SPAN2}."


class TestSpanSafePostEdit:
    def setup_method(self):
        self.pipeline = TranslationPipeline(source_lang="en", target_lang="ar")

    def teardown_method(self):
        self.pipeline.close()

    def test_post_edit_preserves_protected_spans_end_to_end(self):
        brief = self.pipeline.build_brief(SOURCE, domain_hint="technical")
        analysis = self.pipeline.analyze(SOURCE, domain_hint="technical")
        assert list(brief["placeholder_map"].values()) == [SPAN1, SPAN2]

        result = self.pipeline.post_edit(TRANSLATION, analysis)
        assert SPAN1 in result.revised_translation
        assert SPAN2 in result.revised_translation
        assert result.revised_translation == EXPECTED_TRANSLATION
        assert result.diacritics_applied is True
        assert any(c["reason"] == "orthography" for c in result.corrections)
        assert any(c["reason"] == "diacritics" for c in result.corrections)

        validation = self.pipeline.validate(result.revised_translation, brief)
        assert "missing_placeholder" not in [i["name"] for i in validation["issues"]]
        assert validation["passed"] is True

        run = self.pipeline.run(
            SOURCE, domain_hint="technical", host_translation=TRANSLATION
        )
        assert run["translation"] == EXPECTED_TRANSLATION
        assert "missing_placeholder" not in [i["name"] for i in run["validation"]["issues"]]
        assert run["approved"] is True
        assert run["needs_host_revision"] is False

    def test_post_edit_preserves_xml_attrs_repeats_and_ph_tokens(self):
        xml = '<tag attr="سَلَام">'
        repeat = "{{الإسلامُ}}"
        source = f"Use {xml} and {repeat} twice: {repeat}."
        translation = f"الحاسوب جاهز. PH_0 {xml} {repeat} {repeat} PH_1."
        brief = self.pipeline.build_brief(source, domain_hint="technical")
        analysis = self.pipeline.analyze(source, domain_hint="technical")
        assert list(brief["placeholder_map"].values()) == [xml, repeat, repeat]

        result = self.pipeline.post_edit(translation, analysis)
        assert result.revised_translation == translation
        validation = self.pipeline.validate(result.revised_translation, brief)
        assert "missing_placeholder" not in [i["name"] for i in validation["issues"]]
        assert validation["passed"] is True
