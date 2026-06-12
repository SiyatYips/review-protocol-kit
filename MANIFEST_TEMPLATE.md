# Run Manifest — <short title>

<!--
  HOW TO USE THIS TEMPLATE
  Copy this file, fill every section, delete the comments. Keep it short: the manifest is the
  per-run scope brief, not a report. Everything process-related (phases, roles, formats,
  escalation) is in PROTOCOL.md and must NOT be restated here.
  Sections marked (optional) may be deleted if empty.
  Values in §10 are DEFAULTS — the orchestrator confirms or overrides them with you at intake.
-->

protocol_version_required: ">=1.0.0"

## 1. Run identity
- **run_id (suggested):** <e.g., apen2025-fullchain-20260611>
- **title:** <one line>
- **report language:** <e.g., zh-CN | en>
- **downstream activity gated by this review:** <e.g., "calendar-aging model fitting on the
  prepared T23 capacity table"> <!-- this is what "released" means -->

## 2. Chain under review
<!-- The exact provenance chain, stage by stage. This sentence is the review's center of
     gravity; every face below must map onto one or more arrows of it. -->
`<source artifacts> -> <preparation stage> -> <prepared package> -> <downstream entry point>`

| Stage | Path(s) | What it is | Mutable during run? |
|---|---|---|---|
| source | `<paths>` | <e.g., paper PDF/OCR + raw measurement tree> | NO (frozen) |
| preparation | `<paths>` | <scripts/outputs that transformed source> | NO |
| prepared package | `<paths>` | <the artifact whose trustworthiness is in question> | NO |
| entry point | `<paths>` | <tables/figures the downstream activity would consume> | NO |

## 3. Entities & keys
<!-- The identities whose stability the whole review hinges on. -->
- **primary entity:** <e.g., cell> — **canonical key:** <e.g., `cell_id` / `cell_key`>
- **record keys:** <e.g., `record_id`, `source_record_id` and their intended 1:1 relation>
- **boundary objects:** <keys/fields shared by multiple faces — these define overlap and must
  appear in at least one cross-examination pairing, e.g., "Cell ID resolution is shared by
  the capacity face and the pOCV face">

## 4. Evidence locations (read-only inputs)
| Label | Path | Notes |
|---|---|---|
| <paper> | `<path>` | <authoritative source-fact origin> |
| <raw data> | `<path>` | |
| <prior findings> | `<path>` | <known-issue logs to seed the problem ledger> |

## 5. Hard expectations (Phase 1 gates)
<!-- Everything here must be checkable by a script. blocking=yes failures fire T1. -->
| gate_id | check | expected | blocking |
|---|---|---|---|
| G1 | <e.g., raw ZIP count stage1+stage2> | <66+66=132> | yes |
| G2 | <e.g., main table row count> | <681> | yes |
| G3 | <e.g., key closure main_table.record_id == source_map.record_id> | <exact set equality> | yes |
| G4 | <e.g., formula net = raw − deducted, all rows> | <0 violations> | yes |
| G5 | <e.g., flag distribution> | <fig4_aligned=330, …> | no |

## 6. Protected decisions & blocking criteria
<!-- T2 escalation fires only when a finding forces a fork in one of these. Be concrete. -->
**Protected decisions:**
1. <e.g., whether modeling proceeds on this package at all>
2. <e.g., whether per-entity (single-cell) trajectories may be claimed, vs. only aggregates>

**Blocking criteria (a finding is BLOCKING iff):**
- <e.g., a row/key closure breaks between two stages>
- <e.g., a capacity value cannot be traced to any source record>
- <e.g., manually imputed values entered the default table>
- <e.g., a core formula's definition conflicts with its computed values>

## 7. Faces (review decomposition)
<!-- One row per audit face. The orchestrator derives the assignment matrix from this table
     using PROTOCOL.md §7. nature: judgment | deterministic | mixed. -->
| face_id | description | stakes | nature | key checks / questions |
|---|---|---|---|---|
| F1 | <e.g., source-to-prep migration fidelity> | critical | mixed | <…> |
| F2 | <e.g., key/slot stability of the primary entity> | critical | judgment | <…> |
| F3 | <e.g., time-axis formulas & monotonicity> | critical | deterministic | <…> |
| F4 | <e.g., paper-claims vs. README claims boundary> | standard | judgment | <…> |
| F5 | <e.g., docs internal consistency> | low | judgment | <…> |

**Cross-examination pairings (optional; otherwise Manager derives from boundary objects):**
| pairing_id | faces | question |
|---|---|---|
| X1 | F1×F2 | <…> |

## 8. Deep-dive targets (optional)
<!-- Conditions/samples for Phase 3 traceback. ALWAYS include at least one healthy control
     per group of suspicious targets. -->
| target | why |
|---|---|
| <e.g., 45degC/85% condition> | <known slot-reordering counterexample> |
| <one normal condition per temperature> | control against anomaly-only sampling bias |

## 9. Out of scope
<!-- Explicit exclusions; reviewers tag findings here NOT_IN_SCOPE instead of pursuing them. -->
- <e.g., cycle-aging data; multi-temperature modeling; model parameter identification;
  re-rendering of figures>

## 10. Run parameter defaults (confirmed/overridden at intake)
- **output_root:** `<e.g., log/>` <!-- run dir becomes <output_root>/<run_id>/ -->
- **models:** orchestrator=<inherit>; critical-face reviewers=<…>; standard=<…>; cheap tier=<…>
- **effort/depth:** <per tier, if the harness exposes it>
- **budget:** max concurrent subagents=<e.g., 4>; max total invocations=<e.g., 18>;
  T3 tolerance=<e.g., +20%>
- **cross-vendor redundancy:** off | on(<which CLI>, faces: <…>)
- **ledger accumulation threshold (T2):** 5
- **domain scripts:** <existing script paths to run, OR "generate per §5 gates">

## 11. Known issues / prior context (optional)
<!-- Seed entries for the problem ledger; reviewers receive these as leads, not conclusions. -->
- <path or one-line description per item>
