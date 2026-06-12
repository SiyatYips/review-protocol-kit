# Deep Review Protocol Kit

A reusable, harness-portable process for **multi-agent, multi-phase, cross-validated review**
of artifact chains (datasets, data-preparation pipelines, document/claim boundaries). Distilled
from real multi-reviewer data-audit runs into a two-layer design:

- **`PROTOCOL.md`** — the constitution. Phases, roles, evidence rules, escalation policy,
  taxonomies, file formats. Written once, versioned, domain-free.
- **`MANIFEST_TEMPLATE.md`** — the per-run scope brief. The artifact chain, keys, hard
  expected values, blocking criteria, faces and stakes. Filled per engagement (~1 page).

A run = protocol + one manifest + parameters you lock interactively at intake. Output is a
fully structured, traceable run directory ending in an adjudicated verdict table, an
open-questions ledger, and a final report.

```
review-protocol/
├── PROTOCOL.md              # the constitution (read this first)
├── MANIFEST_TEMPLATE.md     # copy & fill per run
├── commands/
│   └── deep-review.md       # /deep-review — the orchestrator entry point
├── agents/
│   ├── sectoral-reviewer.md     # verification framing
│   ├── adversarial-reviewer.md  # "find the fatal flaw" framing
│   ├── naive-explainer.md       # reconstruct-then-diff framing
│   ├── cross-examiner.md        # produces conflict items, never votes
│   └── closure-checker.md       # audits the audit (cheap tier)
└── scripts/
    └── lint_run.py          # mechanical closure check (acceptance predicates 1–6)
```

## Install (Claude Code)

From your repository root:

```bash
cp -r review-protocol <repo>/review-protocol
mkdir -p .claude/agents .claude/commands
cp review-protocol/agents/*.md   .claude/agents/
cp review-protocol/commands/deep-review.md .claude/commands/
```

(Or symlink instead of copy if you keep the kit in one place across projects. Agent and
command file formats follow the documented Claude Code conventions — YAML frontmatter with
`name`/`description`/`tools`/`model` for agents; verify against your installed version's docs
if spawning fails.)

## Python dependency

The protocol itself is Markdown-based. The optional mechanical closure checker needs PyYAML:

```bash
python -m pip install -r review-protocol/requirements.txt
```

## Usage

1. Copy `MANIFEST_TEMPLATE.md` → `manifests/<run-name>.md` and fill it (chain, keys, gates,
   blocking criteria, faces, defaults).
2. In Claude Code: `/deep-review manifests/<run-name>.md`
3. **Intake:** the orchestrator asks at most two batched rounds of questions to lock output
   location, models per tier, depth, budget, language — and spawns nothing until you confirm
   the locked block.
4. The run executes Phases 0–6 (freeze/scope → deterministic gates → parallel review →
   optional deep dives → cross-examination → adjudication → closure & report). It pauses only
   on the three escalation triggers (premise invalidation, undelegated disposition, budget
   breach); everything milder is documented in the open-questions ledger and surfaced at the
   end.
5. Interrupted or paused runs resume from `run_state.yaml`: just re-invoke the same command.

The deliverable tree per run (under `<output_root>/<run_id>/`) is defined in PROTOCOL.md §8.1;
the headline artifacts are `05_adjudication/verdict_table.csv`, `06_final/final_report.md`,
and `06_final/open_questions.md`.

## Design commitments worth knowing before you trust it

- **Determinism before judgment** — anything countable becomes a script with saved output;
  reviewers only handle interpretive questions.
- **Independence as architecture** — same-phase reviewers run in isolated contexts with
  explicit allowed-input lists, launched in one batch, forbidden from sibling reports.
- **Redundancy = framing diversity** — critical faces get verification + adversarial + naive
  framings (plus model/effort diversity where available). Agreement is recorded but never
  used as evidence; only disagreement is signal.
- **Nothing resolves silently** — every finding exits via verdict, ledger, or escalation;
  `lint_run.py` plus the closure-checker agent enforce it.
- **User authority over parameters** — models, depth, output location, budget, and language
  are locked with you at intake, never chosen implicitly.

## Portability (Codex CLI and other harnesses)

`PROTOCOL.md`, `MANIFEST_TEMPLATE.md`, and `scripts/` contain no harness-specific syntax —
they are the substance. Only `agents/` and `commands/` are thin Claude Code adapters. To port:

- Re-express each agent file in the target harness's subagent format (the body text transfers
  verbatim; only the frontmatter changes).
- Re-express `commands/deep-review.md` as the target's custom command/prompt entry point.
- Cross-vendor redundancy (optional, off by default): the orchestrator may shell out to
  another vendor's CLI with the same brief and normalize the returned report — enable per-run
  at intake.

## Versioning

The protocol is semver'd; every run records the version it executed under, and every run ends
with a retrospective proposing amendments. Evolve the constitution deliberately — that is how
this stays a methodology instead of a pile of prompts.

## License

MIT License. See `LICENSE`.
