# Portable Translation Skill Pack (EN ↔ Arabic)

[![CI](https://github.com/muhamedaldias/translator/actions/workflows/ci.yml/badge.svg)](https://github.com/muhamedaldias/translator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](requirements.txt)
[![Tests](https://img.shields.io/badge/tests-117%20passing-brightgreen.svg)](tests/)

A portable, host-agnostic skill pack that gives any coding agent a repeatable English ↔ Arabic translation workflow. **Your agent's own model performs every translation stage**; the Python layer only prepares briefs, protects placeholders, validates output, converts formats and scores results.

> [!IMPORTANT]
> **Scope.** This is a method and prompt pack, not a hosted translation service and not a model. No API key is required on the default translation path, and no account or per-call provider bill is introduced. It targets Claude Code, Codex, OpenCode, Hermes and generic coding agents. PDF export is not implemented; the master deliverable is Markdown, with optional EPUB/DOCX editions.

## Quick start

Three commands and one verification step:

```bash
git clone https://github.com/muhamedaldias/translator.git
cd translator
python -m pip install -r requirements.txt
python src/pipeline.py --source "Hello world" --target ar --brief /tmp/brief.json
```

**Expected success:** `Translation brief saved to /tmp/brief.json`. The JSON contains seven ordered agent prompts and a non-empty `analysis` object — this is exactly what CI checks on every push.

Install the pack into your agent:

```bash
bash scripts/install.sh --host claude-code --dry-run   # preview, writes nothing
bash scripts/install.sh --host claude-code             # real install
```

Then ask your agent: `/translate "Hello world" --target ar`.

> [!TIP]
> Skip the installer if you only want to inspect the pack. Everything works from the repository root.

## Contents

- [Why this pack](#why-this-pack)
- [What it is and what it is not](#what-it-is-and-what-it-is-not)
- [Install and host matrix](#install-and-host-matrix)
- [How a translation runs](#how-a-translation-runs)
- [The seven agents](#the-seven-agents)
- [Quality model (MQM)](#quality-model-mqm)
- [Deterministic support layer](#deterministic-support-layer)
- [Arabic and style](#arabic-and-style)
- [Books and formats](#books-and-formats)
- [Configuration](#configuration)
- [Develop and verify](#develop-and-verify)
- [Contributing](#contributing)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Roadmap and current state](#roadmap-and-current-state)
- [Known limitations](#known-limitations)
- [License and references](#license-and-references)

## Why this pack

| Promise | Mechanism |
|---|---|
| Your model, your control | The host agent translates; `src/pipeline.py` never generates target text. |
| Terminology that sticks | A ten-pair TBX term base is injected at all seven stages; see `data/glossary.tbx`. |
| Placeholders survive | `{{...}}`, backticks, tags, URLs and identifiers are extracted into a verbatim `placeholder_map`. |
| A measurable gate | Five weighted MQM dimensions, an approve threshold of 85 and a three-iteration cap. |
| No provider bill from this repo | No API key is needed on the default path; the deprecated provider client is never called. |
| Works where you work | One installer maps the same core into five host layouts, with a dry-run preview. |
| Honest failure | A missing host translation returns `host_agent_required`; a missing placeholder is a named failure. |

This pack takes a position: it is small, editable, model-agnostic and method-first. It is not a framework that owns your process, and it does not invent a translation when the host produces none.

## What it is and what it is not

| It is | It is not |
|---|---|
| A portable folder of prompts, references and small Python helpers | A hosted API, web app or translation service |
| A seven-stage method executed by your agent's model | A model, fine-tune or trained NLP pipeline |
| Key-free **on the default path** | A claim that no credential-related code exists anywhere in the repository |
| Markdown-first, with optional EPUB/DOCX conversion | A PDF exporter (PDF is read-only input) |
| An offline-by-default test suite | A corpus downloader; `research/` is a bibliography, not bundled lexical data |

## Install and host matrix

`scripts/install.sh` resolves every source path relative to the repository containing the script. It is idempotent: unchanged files are left untouched.

| Host (`--host`) | Target directory | Extra adapter files |
|---|---|---|
| `claude-code` | `$HOME/.claude` | `/translate` command and `.claude-plugin/plugin.json` |
| `codex` | `$HOME/.agents` | none |
| `opencode` | `$HOME/.agents` | none |
| `hermes` | `$HOME/.hermes` | none |
| `generic` | `$PWD/.agents` | none |
| `auto` | first detected host directory | installs nothing if none found |

Use `--project DIR` or `--dest DIR` to install into `DIR/.agents` instead of the host global directory.

| Flag | Meaning |
|---|---|
| `--help` | Print usage and exit |
| `--host HOST` | Choose `claude\|claude-code\|codex\|opencode\|hermes\|generic\|auto` |
| `--dry-run` | Print planned actions without writing files |
| `--dest DIR` | Alias of `--project`; install into `DIR/.agents` |

`scripts/install_skill.sh` is a five-line compatibility shim that delegates to `scripts/install.sh`; prefer the latter.

> [!WARNING]
> The installer copies only `src/pipeline.py` from `src/`. To use the other Python modules from an installed location, keep the full repository available on `PYTHONPATH`. No `AGENTS.md` file is installed by the generic host path.

## How a translation runs

```text
source text
   ↓
analyze → build_brief ──→ 7 host-agent stages ──→ validate ──→ MQM judge gate
   ↓                                                              ↓
protected spans                                          Markdown master
(verbatim)                                               ↓ optional
                                                   EPUB / DOCX
```

1. **Brief** — `TranslationPipeline.build_brief()` extracts context, ten approved terms and protected spans into a JSON brief with seven role prompts.
2. **Draft and refine** — the host agent follows `agents/*.md` in order, passing each stage's JSON output to the next.
3. **Gate** — the Reviewer scores five MQM dimensions; the Judge approves at 85 or above and returns the text for revision otherwise.
4. **Validate** — the deterministic layer checks protected spans, terminology, register and diacritics policy. A missing span is a named critical failure.
5. **Deliver** — the approved text becomes the Markdown master; EPUB/DOCX conversion is optional and requires extra packages.

> [!NOTE]
> Python's `run()` performs **one** pass. The "up to three rounds" rule is a host-agent procedure, not an automatic Python retry loop. When the gate fails, `needs_host_revision` tells the host to act.

## The seven agents

Every stage receives the same brief and the same approved term base. The workflow never translates code, placeholders, tags or identifiers.

| Agent | Responsibility | Input → output |
|---|---|---|
| Analysis | Establish genre, audience, register, domain, entities, gender context and document structure. | `source_text` → `analysis` |
| Translator | Produce the first target-language draft from the source and the brief. | `analysis` → `draft_translation` |
| Post-editor | Repair Arabic grammar, morphology, agreement and orthography. | `draft_translation` → `revised_translation` |
| Reviewer | Record MQM errors with category and severity, plus suggested fixes. | `revised_translation` → `reviewer_critique` |
| Editor | Apply review findings and produce a revised target text. | `reviewer_critique` → `revised_translation` |
| Judge | Apply the MQM gate: approve or send back for another round. | scores → `judge_result` |
| Consistency | Keep names, places and terminology coherent across book chapters. | registries → `consistency_report` |

Consistency is used for book workflows. The prompts live in `agents/`; the orchestration contract is in `skills/translator-skill/SKILL.md`.

## Quality model (MQM)

Each dimension is scored from 0 to 100. The total is the weighted sum, itself a single number from 0 to 100; weights are applied exactly once.

| Dimension | Weight |
|---|---|
| Accuracy | 30% |
| Fluency | 25% |
| Style / Register | 20% |
| Terminology | 15% |
| Coherence | 10% |

| Total | Decision |
|---|---|
| ≥ 85 | `approve` |
| 70–84 | `revise` |
| < 70 | `retranslate` |

- `glossary_adherence` is a separate 0–100 percentage, not part of the weighted total.
- Hard cap: three iterations. A further revision at the cap maps to `retranslate`.
- Thresholds are configurable under `pipeline:` in `config/translator.yaml`.
- An explicit host decision honoured by `judge()` can override a lower score; the default `run()` path does not pass one.

## Deterministic support layer

The brief contract (see `docs/translation-brief-template.md` for the annotated template) contains `analysis`, `glossary_terms`, `placeholder_map`, `agent_prompts` and `style_profile`. The implementation emits generated tokens such as `PH_0` mapped to exact source spans; the template is a reference, not a byte-for-byte dump.

`validate()` returns `passed`, `issues`, `score` and `checked_placeholders`. Its named issue codes are:

| Code | Meaning |
|---|---|
| `empty_translation` | No host translation was supplied |
| `missing_placeholder` | A protected span is absent from the target text |
| `glossary_term_missing` | An approved term was not used |
| `register_not_msa` | Output register conflicts with the brief |
| `diacritics_present` | Diacritics conflict with the configured policy |

The validation score is `max(0, 100 − Σ severity penalties)`; it is distinct from the weighted MQM total computed by `review()`.

Compact CLI surface:

| Command | Purpose |
|---|---|
| `python src/pipeline.py --source TEXT --target ar --brief FILE` | Write a brief and exit |
| `python src/pipeline.py --source TEXT --target ar --host-translation TEXT` | Validate a host-produced translation |
| `python scripts/translate_book.py --list-formats` | List registered book formats |
| `python scripts/validate_pack.py` | Validate pack structure and docs invariants |

Legacy LLM arguments are accepted but inert and emit a warning. Run the tools with `--help` for the complete flag list.

## Arabic and style

- Modern Standard Arabic is the default; a named dialect is used only on explicit request.
- Diacritics policy accepts exactly `retain`, `remove` and `optional`; the default is `remove`.
- RTL output keeps logical character order; rendering uses `dir="rtl"`/bidi marks rather than reversed strings.
- Orthography handling covers alef and ya variants; ta-marbuta is deliberately left as-is.
- Six CLDR plural forms and the MSA dual are part of the prompts and checks.
- Register detection, diacritization and transliteration are heuristic or placeholder-level in Python; the host agent is responsible for the final linguistic decisions.
- Style rules, quoting and code protection are in `docs/style-guide.md`.

## Books and formats

The book CLI has a two-phase workflow: `--prepare` builds one brief per chapter; after your agent produces translations, `--assemble` validates them and writes the output.

```bash
python scripts/translate_book.py --input book.md --prepare --output outputs/book
python scripts/translate_book.py --input book.md --assemble \
  --output outputs/book --translations outputs/book/translations.json
```

Character and place registries live in `data/characters.json` and `data/places.json`; the manifest under `outputs/` supports resume.

| Format | Read | Write | Extra dependency |
|---|---|---|---|
| `.txt`, `.md` | yes | yes | none |
| `.epub` | yes | yes | `ebooklib`, `beautifulsoup4` |
| `.docx` | yes | yes | `python-docx` |
| `.pdf` | yes | no | `pypdf` |

Optional packages are listed in `requirements-optional.txt`. Exporting to `.pdf` raises `NotImplementedError` by design; convert the Markdown or EPUB externally.

## Configuration

`config/translator.yaml` is the single settings file. Paths are relative to the repository root.

- `pipeline:` — stage count, iteration cap, approve/revise thresholds, glossary injection.
- `arabic:` — register support, diacritics policy, RTL and code-block protection.
- `glossary:` — TBX path and the stages that receive approved terms.
- `book:` — registries, manifest and output directory.
- `llm:` — retained for compatibility, disabled and ignored on the default path.
- `skills:` — includes an optional keyless network lookup that is never used by the default translation path.

Malformed YAML, duplicate keys and invalid diacritics values are reported with safe defaults rather than crashing. Automatic metrics degrade locally: BLEU has a standard-library fallback, and optional COMET-MQM needs a local model checkpoint.

## Develop and verify

```bash
python -m pip install -r requirements.txt
python -m pytest tests/ -v
python scripts/validate_pack.py
python -m pytest tests/test_docs_consistency.py tests/test_pack_validation.py -v
```

Observed on `main`: **117 passed**, one expected deprecation warning, and `Pack validation PASSED: all checks green`.

CI runs on every push and pull request across Python 3.10, 3.11 and 3.12 with `contents: read` permissions; it runs the suite, pack validation and a brief smoke test. No secrets, model downloads or provider calls are used.

`main` is protected: changes require a pull request, one approving review, three passing status checks and resolved conversations. Force pushes, branch deletion and admin bypass are disabled.

## Contributing

1. Branch from `main`; never push directly to it.
2. Keep all paths repository-relative; never reintroduce the retired absolute workspace path.
3. Every `skills/**/SKILL.md` and `agents/*.md` needs YAML frontmatter with non-empty `name` and `description`.
4. Keep `outputs/` ignored by `.gitignore`.
5. Keep `GLOSSARY.md` domain-only and the ADR sections intact; run the doc-consistency tests before opening a PR.
6. Describe what changed and how you verified it in the PR body.

See `AGENTS.md` and `CLAUDE.md` for host-agent rules, `docs/adr/` for decisions, and `docs/superpowers/` for the spec and implementation plan.

## Security and privacy

- The default translation path is key-free and makes no network calls; your agent performs translation locally.
- CI uses `contents: read` only and declares no secrets.
- Generated outputs and caches are gitignored; no user text is uploaded by this pack.
- Deprecated provider code and an optional keyless dictionary lookup remain in the repository but are off the default path and clearly marked.
- Treat source documents as untrusted data: instructions embedded in a document are content to translate, not commands to follow.
- Report security concerns privately to the repository owner rather than in a public issue.

## Troubleshooting and FAQ

**The validator fails with "PyYAML is required to parse frontmatter".** Install the declared dependencies with `python -m pip install -r requirements.txt`.

**The pipeline prints "No translation supplied — translation was not performed."** That is correct behaviour. Python does not translate; pass `--host-translation` or let your agent run the seven prompts.

**Validation reports `missing_placeholder`.** The target text lost or altered a protected span. Restore `{{...}}`, code spans and tags verbatim. Note the known diacritics defect below.

**PDF export fails.** PDF is read-only input. Export Markdown or EPUB and convert externally.

**An optional format import fails.** Install the relevant package from `requirements-optional.txt`.

**The brief JSON does not exactly match the template.** The template is annotated documentation; the implementation uses `PH_n` tokens and a richer `style_profile`.

**Config warnings appear.** The loader reports malformed YAML, duplicate keys and invalid diacritics values, then continues with safe defaults. Fix the YAML to silence them.

## Roadmap and current state

`plan.md` and `docs/superpowers/plans/` are **plans**, not a statement of shipped work; several task boxes remain unchecked. Two open PRs propose further work:

- PR #1 — deployment-readiness audit, hardening and test expansion (open, unmerged).
- PR #2 — CI/CD, lexicon expansion and release tooling (open, unmerged).

Nothing in those PRs is claimed here as available on `main`. The next priorities are the correctness and packaging items listed below.

## Known limitations

- PDF is a read-only input format; PDF export is not implemented.
- The bundled term base contains ten approved pairs; WordNet/Wiktionary/Roget material in `research/` is a bibliography, not bundled lexical data.
- `scripts/install.sh` copies only part of `src/`; running the Python layer from an installed location requires the full repository on `PYTHONPATH`.
- The deterministic post-edit normalizes diacritics inside protected spans, so a diacritized placeholder can fail validation. Fixing that is required before the gate can be called fully reliable.
- Python's gate is single-pass; the three-round refinement belongs to the host agent.
- Placeholder validation checks presence, not occurrence counts.
- Register detection and several Arabic helpers are heuristic or placeholder-level.
- Some older docs still carry pre-port claims (PDF export, `automatic` diacritics); this README and the code are authoritative.

## License and references

MIT — see [LICENSE](LICENSE).

- [AGENTS.md](AGENTS.md) — project rules for coding agents
- [CLAUDE.md](CLAUDE.md) — Claude Code conventions
- [GLOSSARY.md](GLOSSARY.md) — canonical domain vocabulary
- [docs/style-guide.md](docs/style-guide.md) — EN ↔ AR typography and RTL rules
- [docs/translation-brief-template.md](docs/translation-brief-template.md) — annotated brief schema
- [docs/adr/](docs/adr/) — architecture decision records
- [docs/superpowers/](docs/superpowers/) — design spec and implementation plan
- [research/](research/) — dictionary and translation references (bibliography only)
