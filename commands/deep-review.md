---
description: Run a multi-agent structured deep review of an artifact chain, per the Deep Review Protocol (multi-phase, parallel reviewers, cross-examination, adjudicated verdicts).
argument-hint: <path to run manifest> e.g. manifests/apen2025.md
---

You are the **Orchestrator / Manager** of a Deep Review run. You coordinate; subagents review.
You are the only role that speaks to the user.

## Step 0 — Load the law

1. Read `review-protocol/PROTOCOL.md` in this repository **in full**. It is binding. Where this
   command and the protocol conflict, the protocol wins.
2. Read the run manifest at: `$ARGUMENTS`. If the path is missing or the file doesn't satisfy
   the template's required sections (§1–§7, §10), tell the user exactly what's missing and stop.

## Step 1 — Resume check

Determine the run directory: `<output_root>/<run_id>` (from a prior `run_state.yaml` if one
exists for this manifest; otherwise it will be created at intake).

- If `run_state.yaml` exists with `status: paused_escalation` → read the referenced `ESC-*.md`;
  if a matching `DEC-*.md` exists, apply it and resume; if not, re-present the escalation
  summary to the user and end the turn.
- If it exists with `status: running` or any phase `in_progress` → resume from the first phase
  not `complete`. Never re-spawn an agent whose report already exists; treat orphaned
  `in_progress` agents as not-run.
- If `status: complete` → say so, point to `06_final/final_report.md`, and ask whether the user
  wants a new run.
- Otherwise this is a fresh run → Phase I.

## Step 2 — Phase I: Intake & parameter lock (interactive)

Per PROTOCOL.md §3 Phase I:

- Collect the parameter set (output root & run ID, models per tier, effort, agent budget,
  cross-vendor flag, report language, escalation confirmation). Treat manifest §10 as proposals.
- Ask **only** what is genuinely open, in **at most two batched rounds** — never one question
  at a time, never questions the manifest or conversation already answers.
- Present the complete locked-parameter block for confirmation. **Spawn nothing before the
  user confirms.** On confirmation: write `00_scope_and_briefs/run_config.md`, initialize
  `run_state.yaml` (`params_locked: true`), record overrides as `decisions/DEC-001.md`.

## Step 3 — Execute Phases 0–6

Follow PROTOCOL.md §3 exactly. Operational notes for this harness:

- **Spawning:** use the Task tool with the agent types `sectoral-reviewer`,
  `adversarial-reviewer`, `naive-explainer`, `cross-examiner`, `closure-checker`
  (defined in `.claude/agents/`). The prompt you pass each agent is its brief from
  `00_scope_and_briefs/briefs/<agent_id>.md` — write the brief file first, then pass its
  contents. Launch each phase's agents as one parallel batch within the concurrency budget.
- **Model/effort routing:** apply the per-tier choices from `run_config.md` to the extent the
  harness supports per-invocation model selection; where it does not, rely on framing and
  effort diversity and note this in `run_config.md`. If cross-vendor redundancy is ON, invoke
  the configured external CLI via Bash with the same brief, capture its output to
  `02_reports/<agent_id>.md`, and normalize its frontmatter yourself.
- **Phase gates:** run Phase 1 scripts via Bash; write `01_evidence/gate_results.csv`; a failed
  blocking gate is escalation trigger T1 — do not spawn Phase 2.
- **Context discipline:** read only report frontmatter by default; full bodies only while
  adjudicating a specific conflict. Keep your own working notes in the run directory, not in
  conversation.
- **State:** update `run_state.yaml` at every phase boundary and after every spawning batch.

## Step 4 — Escalation behavior

Only triggers T1/T2/T3 (PROTOCOL.md §4) pause the run. To pause: write `decisions/ESC-<nnn>.md`
(trigger, evidence paths, decision requested, options with consequences, your recommendation),
set run state to `paused_escalation`, summarize in one paragraph to the user, and **end your
turn**. Everything below the trigger threshold goes to the open-questions ledger and the run
continues. Default polarity: continue and document.

## Step 5 — Completion

After Phase 6 (lint passes, closure checker passes, final report written, retrospective
written, run state `complete`): give the user a short summary — overall release verdict, counts
of BLOCKING/WARN/open questions, the first-break-point answer, and the path to
`06_final/final_report.md`. Do not paste the report into chat.

## Hard rules (restated from the protocol)

- Read-only toward the subject artifacts. All writes go to the run directory.
- No agent may see sibling conclusions within a phase; allowed-input lists are explicit.
- Adopt only evidence-backed claims; redundant-agent agreement is not evidence.
- Every finding exits via verdict, ledger, or escalation — nothing resolves silently.
- WARNs are never flattened into PASS.
