# Deep Review Protocol

**Version:** 1.0.0
**Status:** Active
**Scope of this document:** This is the *constitution* of the review process. It defines roles,
phases, evidence rules, taxonomies, file formats, and escalation policy. It contains **no
domain-specific content**. Everything specific to a given review (the artifact chain, keys,
expected counts, blocking criteria) lives in a **run manifest** (see `MANIFEST_TEMPLATE.md`).

A run = this protocol + one filled manifest + one set of locked run parameters.

---

## 1. Core principles

These principles override any conflicting instruction elsewhere in a run.

1. **The filesystem is the shared memory; context windows are scratch space.** All substance
   (evidence, reports, findings, decisions) lives on disk in the run directory. No conclusion
   exists unless it is written to a file with a stable ID.
2. **Determinism before judgment.** Any claim that can be expressed as a script MUST become a
   script whose output is saved as evidence. LLM reviewers handle only claims requiring
   interpretation. A reviewer who finds themselves counting rows by hand must instead request
   (or write, if permitted) a deterministic check.
3. **Independence is architecture, not etiquette.** Reviewers in the same phase run with
   isolated contexts, explicit allowed-input lists, and are launched in one batch before any
   sibling report lands on disk. A reviewer must not read, cite, or be told sibling conclusions.
4. **Disagreement is signal; agreement is not.** Consensus among same-family models is weak
   evidence. The process is designed to *surface* conflicts, not to vote. Cross-examination
   must produce conflict items, never agree/disagree tallies.
5. **Evidence-backed claims only.** The Manager adopts a claim only if it carries an evidence
   path (file + location + value) and a declared evidence type (§5). Unsupported reviewer
   prose is recorded but never adopted as a basis for a verdict.
6. **Continue-and-document is the default.** The run pauses for the human only when one of the
   three escalation triggers (§4) fires, and every escalation must name its trigger. An
   escalation that cannot name its trigger is an open-questions ledger entry instead.
7. **Nothing resolves silently.** Every finding has exactly two exits: an adjudicated
   disposition in the verdict table, or an entry in the open-questions ledger. The closure
   check (§3, Phase 6) verifies this mechanically.
8. **Read-only toward the subject.** No agent modifies, renames, moves, or deletes anything in
   the artifact-under-review, its sources, or version-control state. All writes go to the run
   directory only.
9. **User authority over parameters.** Models, depth, budget, output location, and language are
   user decisions, locked at intake (Phase I) — never silently chosen by the orchestrator.

---

## 2. Roles

| Role | Carried out by | Function |
|---|---|---|
| **Orchestrator / Manager** | The main agent session | Runs intake, scoping, deterministic evidence, gating, spawning, adjudication, reporting. The only role that talks to the user. |
| **Sectoral reviewer** | `sectoral-reviewer` subagent | Audits one face of the chain under a *verification* framing. |
| **Adversarial reviewer** | `adversarial-reviewer` subagent | Same face or same task, framed as "find the error that makes this unusable." |
| **Naive explainer** | `naive-explainer` subagent | Reconstructs what the artifact appears to be from scratch; mismatches vs. official docs become findings. |
| **Cross-examiner** | `cross-examiner` subagent | Confronts two report sets / two evidence sets; outputs conflict items. |
| **Closure checker** | `closure-checker` subagent + `scripts/lint_run.py` | Verifies the run's own bookkeeping closes (every finding has an exit, every grade C/D has a rebuild prescription, etc.). |

**Redundancy is achieved by framing diversity, not by role count:** running the same task under
sectoral + adversarial + naive framings (and, where the harness allows, different models or
reasoning efforts) is the standard triple-redundant configuration.

---

## 3. Run lifecycle

Phases run in order. The orchestrator updates `run_state.yaml` at every phase boundary and
must be able to resume any interrupted run from run state alone.

### Phase I — Intake & parameter lock (interactive)

The only routinely interactive phase. Purpose: lock every parameter the user owns before any
budget is spent.

1. Read the manifest. Treat manifest values under "Run parameter defaults" as *proposals*.
2. Ask the user, in **at most two batched rounds**, only the questions the manifest leaves
   open or that the orchestrator believes should be overridden. Standard parameter set:
   - **Output root** — repository path (e.g., `log/`) or user-specified location; plus run ID.
   - **Models per tier** — orchestrator model; reviewer model(s); cheap-tier model for
     low-stakes faces and the closure checker.
   - **Reasoning depth/effort** — per tier, where the harness exposes it.
   - **Agent budget** — maximum concurrent subagents; maximum total subagent invocations.
   - **Cross-vendor redundancy** — off by default; if on, which external CLI and for which faces.
   - **Output language** — language of reports and the final report.
   - **Escalation contact behavior** — confirm the three triggers (§4) and the ledger
     accumulation threshold (default 5).
3. Write the locked set to `00_scope_and_briefs/run_config.md` and present it to the user as a
   single confirmation block. **Do not spawn any subagent before explicit confirmation.**
4. Initialize `run_state.yaml` with `params_locked: true`.

Rules: never dribble questions one at a time; never ask what the manifest or the conversation
already answers; record any user override as a decision record (`decisions/DEC-xxx.md`).

### Phase 0 — Freeze & scope

1. Declare the artifact-under-review frozen: downstream work paused, no file in the subject
   tree will be modified, current interpretive claims (figures, READMEs) demoted to
   "under review" status. Record in `00_scope_and_briefs/scope.md`: in-scope chain, explicit
   out-of-scope list, known prior issues (from the manifest) seeded into the problem ledger.
2. Derive the **assignment matrix** (`00_scope_and_briefs/assignment_matrix.csv`) from the
   manifest's faces table using the stakes tiering rules (§7).
3. Write one brief per agent into `00_scope_and_briefs/briefs/<agent_id>.md`. Every brief
   contains: task, face, framing, allowed-input list (explicit paths), required output path,
   report format reference, and the severity taxonomy. Briefs for redundant agents on the same
   task must NOT share framing-specific language.

### Phase 1 — Deterministic evidence & gates

1. Run (or generate, then run) the domain scripts named in the manifest. All outputs go to
   `01_evidence/`. Scripts are read-only toward the subject (principle 8).
2. Compare results against the manifest's **hard expectations** table. Write
   `01_evidence/gate_results.csv` (columns: `gate_id, check, expected, observed, status`).
3. **Gate rule:** if any gate marked `blocking=yes` fails → this is escalation trigger T1
   (premise invalidation). Do not spawn Phase 2 agents on a failed premise.
4. The evidence tables produced here are the *common input* of all Phase 2 reviewers.

### Phase 2 — Parallel review

1. Launch all Phase 2 agents (sectoral faces + redundant same-task sets) **in one parallel
   batch**, within the concurrency budget. If batching must split, no later sub-batch may
   include an agent whose allowed inputs overlap a completed sibling's output.
2. Allowed inputs for Phase 2 agents: the subject artifacts named in their brief,
   `00_scope_and_briefs/` (their own brief and scope), and `01_evidence/`. Never `02_reports/`.
3. Each agent writes exactly one report to `02_reports/<agent_id>.md` in the format of §8.3.
4. On completion, the orchestrator reads **only the YAML summary blocks**, consolidates all
   findings into `04_cross_review/findings_all.csv`, and decides whether Phase 3 deep dives
   are warranted.

### Phase 3 — Deep dives (optional)

Targeted traceback tasks: triggered by the manifest's deep-dive targets and/or by Phase 2
findings that need source-level confirmation (e.g., "trace these 3 anomalous conditions back
to raw files, plus one healthy control condition per group" — always include controls).
Outputs to `03_deep_dives/`. Same independence and format rules as Phase 2.

### Phase 4 — Cross-examination

1. For each pairing in the manifest (or derived by the Manager from overlapping faces), spawn
   a cross-examiner with both report sets plus relevant evidence as allowed inputs.
2. **Output rule:** conflict items only (`04_cross_review/conflict_matrix.csv` rows +
   narrative in `04_cross_review/<pairing_id>.md`). A pairing with no conflict must instead
   state the *strongest residual risk* it could identify — "all agree" alone is an invalid output.
3. Severity of a conflict = max severity of its member findings.

### Phase 5 — Adjudication

The Manager produces:

1. `05_adjudication/verdict_table.csv` — one row per adjudicated artifact/field/figure/claim
   with grade A–D (§6.1), evidence types relied on (§5), justification reference, and (for C/D)
   a rebuild prescription.
2. `05_adjudication/adjudication.md` — narrative reasoning, conflict-by-conflict.
3. Every conflict item gets a `resolution` value: `adjudicated` (points into the verdict
   table), `ledger` (moved to open questions), or `escalated` (T2 fired).
4. Adoption rule (principle 5): no verdict may rest solely on reviewer inference; at least one
   source-fact, repo-observation, or recomputation evidence item per verdict row.

### Phase 6 — Closure, final report, retrospective

1. Run `scripts/lint_run.py` against the run directory; then spawn the closure-checker agent
   to verify what the script cannot (semantic completeness of dispositions). Results to
   `06_final/lint_results.txt` and the checker's report.
2. Write `06_final/final_report.md`. It MUST answer, explicitly and in order:
   - Can the downstream activity proceed on the artifact-under-review? (yes / yes-with-WARNs /
     no — with the exact phrase "no blocking items, released with WARNs" style wording when applicable)
   - Which components are usable as-is (grade A/B), which must be rebuilt (C), which are
     excluded (D)?
   - Where is the **first break point** in the chain, if any?
   - Residual risks and the open-questions ledger summary.
   - Every user ruling (DEC-xxx) that shaped a disposition.
3. Write `06_final/open_questions.md` (the ledger, §4.2) in final form.
4. Write `06_final/retrospective.md`: what the protocol got wrong or made awkward this run,
   with concrete amendment proposals and the protocol version they target.
5. Set `run_state.yaml` → `status: complete`.

---

## 4. Escalation policy

### 4.1 Triggers (exhaustive)

The run pauses for the human **only** on these, and every escalation names its trigger:

| ID | Trigger | Test |
|---|---|---|
| **T1** | Premise invalidation | A blocking gate fails, or the subject on disk materially differs from the manifest's description. Continuing would spend budget reviewing the wrong thing. |
| **T2** | Undelegated disposition | A finding meets the manifest's blocking criteria AND its correct handling is not predetermined by this protocol or the manifest — i.e., it forces a fork in a *protected decision* the user declared. Also fires via the accumulation rule below. |
| **T3** | Budget breach | Projected spend (subagent invocations, tokens, or wall-clock as configured) will exceed the locked budget by more than the manifest's tolerance. |

**Accumulation rule:** open ledger entries flagged `trigger_watch: true` (i.e., touching
blocking criteria individually below threshold) ≥ the configured threshold → convert to T2.

**Default polarity:** continue and document. An escalation that cannot cite T1/T2/T3 is a
ledger entry, not a pause.

### 4.2 Open-questions ledger

`06_final/open_questions.md` (maintained as a working file from Phase 2 onward). One entry per
unresolved item:

```
### OQ-007
- related_findings: [CAP-2A-W2, POCV-2B-W1]
- positions: <position 1 with evidence path> | <position 2 with evidence path>
- impact: <what downstream use is affected, what is not>
- confidence: high | medium | low   # confidence in the impact assessment
- recommended_disposition: <Manager's recommendation>
- trigger_watch: true | false       # counts toward the T2 accumulation rule
```

### 4.3 Pause mechanics

A pause is an **artifact**, not a chat message:

1. Write `decisions/ESC-<nnn>.md`: trigger ID, the finding(s) with evidence paths, the
   specific decision requested, enumerated options with consequences. No recommendation is
   withheld — the Manager states its preferred option and why.
2. Set `run_state.yaml` → `status: paused_escalation`, with a pointer to the ESC file.
3. End the turn after a one-paragraph summary to the user.
4. The user's answer is recorded verbatim in `decisions/DEC-<nnn>.md` (question, ruling, date,
   scope of the ruling). Resume = re-invoke the entry command; the orchestrator reads run
   state, reads the DEC file, applies it, continues. A user ruling is a first-class evidence
   type (§5) and may be cited in verdicts.

---

## 5. Evidence typology

Every adopted claim declares exactly one primary type:

| Type | Meaning |
|---|---|
| `source_fact` | Directly from the authoritative source document (paper, spec, contract). |
| `repo_observation` | From directories, filenames, READMEs, code, logs of the subject. |
| `recomputation` | From a re-runnable script or read-only command whose output is in `01_evidence/` or `03_deep_dives/`. |
| `reviewer_inference` | A reviewer's interpretive judgment. Never sufficient alone for a verdict. |
| `manager_inference` | Manager synthesis across multiple evidence items. Must list the items. |
| `user_ruling` | A DEC-xxx decision record. |

---

## 6. Taxonomies

### 6.1 Artifact verdict grades (what may be used, and how)

| Grade | Meaning | Standard handling |
|---|---|---|
| **A** | Usable as-is for the downstream purpose. | Keep. |
| **B** | Usable for aggregate/conditional purposes, not for the finest-grained claims. | Keep with renamed/re-captioned presentation; document the restriction. |
| **C** | Usable only after provenance/lineage is rebuilt. | Rebuild prescription required; excluded until rebuilt. |
| **D** | Not currently trustworthy. | Exclude from the downstream entry point. |

### 6.2 Finding severities

| Severity | Meaning |
|---|---|
| `BLOCKING` | Violates a manifest blocking criterion (closure, lineage, formula, contamination of the default path). |
| `WARN` | Real risk or deviation, documented and tolerable; must appear in the final report. WARNs are never flattened into PASS. |
| `INFO` | Clarity/wording/hygiene; no effect on the downstream entry point. |
| `NOT_IN_SCOPE` | Real but explicitly excluded by `scope.md`; recorded for the retrospective. |

### 6.3 Agent verdict values (report frontmatter)

`PASS` | `PASS_WITH_WARN` | `BLOCKING_FOUND` | `INCONCLUSIVE`. An `INCONCLUSIVE` verdict must
state what input or evidence was missing.

---

## 7. Assignment rules (stakes tiering, framing diversity)

The manifest's faces table declares per face: `stakes ∈ {critical, standard, low}` and
`nature ∈ {judgment, deterministic, mixed}`. The Manager derives the assignment matrix:

| Stakes × nature | Configuration |
|---|---|
| critical × judgment | **3 agents**, distinct framings (verification / adversarial / naive); distinct models or efforts where the harness allows; cross-vendor only if enabled at intake. |
| critical × deterministic | Scripts in Phase 1 + **1 verification agent** auditing the scripts' logic and coverage. |
| critical × mixed | Scripts for the checkable part + 2 agents (verification + adversarial) for the rest. |
| standard × any | 1 sectoral agent (+ scripts where applicable). |
| low × any | Scripts only, or 1 cheap-tier agent. |

`assignment_matrix.csv` columns:
`task_id, face_id, agent_id, role, framing, model, effort, allowed_inputs, output_path`

Rules:
- Redundant agents on one task receive **differently framed briefs**, never copies.
- Agreement among redundant agents is recorded but treated as non-evidence (principle 4);
  only their disagreements feed cross-examination as conflicts.
- Overlapping faces (shared boundary objects, e.g., a join key two faces both depend on)
  must be wired into at least one Phase 4 pairing.

---

## 8. Run directory & file formats

### 8.1 Layout

```
<output_root>/<run_id>/
  run_state.yaml
  00_scope_and_briefs/   run_config.md, scope.md, assignment_matrix.csv, briefs/<agent_id>.md
  01_evidence/           gate_results.csv, tables/*.csv, scripts_log.md
  02_reports/            <agent_id>.md
  03_deep_dives/         <task_id>.md, tables/*.csv
  04_cross_review/       findings_all.csv, conflict_matrix.csv, <pairing_id>.md
  05_adjudication/       verdict_table.csv, adjudication.md
  06_final/              final_report.md, open_questions.md, retrospective.md, lint_results.txt
  decisions/             ESC-*.md, DEC-*.md
```

### 8.2 `run_state.yaml`

```yaml
run_id: apen2025-20260611
protocol_version: 1.0.0
manifest_path: manifests/apen2025.md
output_root: log/
params_locked: true
status: running        # running | paused_escalation | paused_user | complete | aborted
pause:                 # present only when paused
  trigger: T2
  escalation_ref: decisions/ESC-002.md
phases:                # absent | in_progress | complete | skipped
  intake: complete
  p0_freeze_scope: complete
  p1_evidence_gates: complete
  p2_parallel_review: in_progress
  p3_deep_dives: absent
  p4_cross_exam: absent
  p5_adjudication: absent
  p6_closure: absent
gates: {G1: pass, G2: pass, G3: fail}
agents_spawned: [CAP-2A, CAP-2B, CAP-2C, TIME-2A]
decisions: [DEC-001]
```

Resume rule: on invocation, if `run_state.yaml` exists, resume from the first phase not
`complete`, honoring `status` (a paused run requires its DEC record before resuming).

### 8.3 Agent report format

One Markdown file, YAML frontmatter + body. The frontmatter is the machine interface — the
orchestrator reads only this by default. Body ≤ ~2,000 words.

```yaml
---
agent_id: CAP-2B
role: adversarial-reviewer
phase: 2
face: capacity_migration
framing: adversarial
model: <model actually used>
inputs_allowed: [<paths from the brief>]
verdict: PASS_WITH_WARN          # see §6.3
confidence: medium
findings:
  - id: CAP-2B-W1                # <AGENT_ID>-<B|W|I|N><seq>
    severity: WARN
    claim: "<one-sentence claim>"
    evidence: ["path/to/file.csv:rows 12-18 -> value", "subject/dir/file.mat:field x.y"]
    evidence_type: recomputation
    recommended_disposition: "<what should happen>"
open_questions: []               # candidate OQ entries (same fields as §4.2, no ID)
---
<body: reasoning, methods, what was checked and how, anomalies, limits of the review>
```

Finding ID severity letters: `B`=BLOCKING, `W`=WARN, `I`=INFO, `N`=NOT_IN_SCOPE.

### 8.4 Consolidated findings — `04_cross_review/findings_all.csv`

`finding_id, agent_id, phase, face, severity, claim, evidence_paths, evidence_type,
recommended_disposition, exit` — where `exit ∈ {pending, verdict:<row>, ledger:<OQ-id>,
escalated:<ESC-id>}`. Lint requires no `pending` at Phase 6.

### 8.5 Conflict matrix — `04_cross_review/conflict_matrix.csv`

`conflict_id, pairing_id, related_finding_ids, description, position_a, position_b,
severity, resolution, disposition_ref` — `resolution ∈ {adjudicated, ledger, escalated}`.

### 8.6 Verdict table — `05_adjudication/verdict_table.csv`

`item_id, item_path_or_name, grade, evidence_types, justification_ref, rebuild_prescription`
— `rebuild_prescription` is mandatory for grades C and D (for D: at minimum "exclude;
re-evaluate after <condition>").

---

## 9. Acceptance criteria

A run may conclude "released for downstream use" only if ALL machine-checkable predicates
pass and ALL judgment criteria are affirmed in the final report.

**Machine-checkable (enforced by `lint_run.py` + closure checker):**
1. Every report has a valid frontmatter block; every finding ID is well-formed and unique.
2. `findings_all.csv` covers every finding in every report; no `exit = pending`.
3. Every conflict has a resolution; every `disposition_ref` resolves to an existing row/entry.
4. Every grade C/D row has a non-empty rebuild prescription.
5. Every ESC has a matching DEC; run state is `complete`; all blocking gates `pass` or
   overridden by an explicit DEC.
6. Zero findings with severity BLOCKING whose exit is `ledger` (blocking items may not be
   parked — they are adjudicated or escalated).

**Judgment (affirmed by the Manager, checked by the closure checker):**
7. Every verdict row rests on at least one non-inference evidence type.
8. Redundant-agent agreement was not cited as evidence anywhere.
9. WARNs survived into the final report individually (not flattened into a PASS).
10. The final report answers the five mandatory questions of Phase 6.2.

---

## 10. Context & budget discipline

- Reports ≤ ~2,000 words; frontmatter ≤ ~40 lines. Long evidence goes to CSV, referenced by path.
- The orchestrator reads full report bodies only while adjudicating a specific conflict.
- Subagent briefs include the *minimum* sufficient input list — never "the whole repo."
- Before each spawning batch, the orchestrator compares cumulative spend against the locked
  budget and applies T3 if breached.
- Cheap-tier models are the default for the closure checker and low-stakes faces.

---

## 11. Protocol versioning

This protocol is versioned (semver). Every run's retrospective may propose amendments; an
amendment is adopted by editing this file, bumping the version, and noting the change below.
Runs record the protocol version they executed under in `run_state.yaml`, so historical runs
remain interpretable.

### Change log
- **1.0.0** — Initial formalization, distilled from the APEN2025 and Reviewer0611 audit runs
  (two-layer protocol/manifest split; three-trigger escalation policy; open-questions ledger;
  framing-diversity redundancy; closure linting).
