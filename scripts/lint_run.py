#!/usr/bin/env python3
"""lint_run.py — Deep Review Protocol mechanical closure check (PROTOCOL.md §9, predicates 1–6).

Usage:
    python3 lint_run.py <run_dir> [--final]

  <run_dir>   the run directory, i.e. <output_root>/<run_id>
  --final     also enforce end-of-run conditions (run_state complete, no pending exits,
              ESC/DEC closure). Without --final, those are reported as warnings so the
              script can be used mid-run.

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = cannot lint.
"""
import csv
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required (pip install pyyaml).", file=sys.stderr)
    sys.exit(2)

VERDICTS = {"PASS", "PASS_WITH_WARN", "BLOCKING_FOUND", "INCONCLUSIVE"}
SEVERITIES = {"BLOCKING", "WARN", "INFO", "NOT_IN_SCOPE"}
SEV_LETTER = {"BLOCKING": "B", "WARN": "W", "INFO": "I", "NOT_IN_SCOPE": "N"}
EVIDENCE_TYPES = {"source_fact", "repo_observation", "recomputation",
                  "reviewer_inference", "manager_inference", "user_ruling"}
GRADES = {"A", "B", "C", "D"}
RESOLUTIONS = {"adjudicated", "ledger", "escalated"}
FINDING_ID_RE = re.compile(r"^[A-Za-z0-9_-]+-(B|W|I|N)\d+$")
REQUIRED_REPORT_KEYS = {"agent_id", "role", "phase", "face", "verdict", "findings"}

errors, warnings = [], []
E = lambda msg: errors.append(msg)
W = lambda msg: warnings.append(msg)


def read_frontmatter(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    try:
        return yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        E(f"{path}: frontmatter is not valid YAML ({exc})")
        return None


def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def lint_reports(run: Path):
    """Predicate 1: report frontmatter validity; finding IDs well-formed & globally unique."""
    findings = {}  # finding_id -> dict
    report_files = sorted(list((run / "02_reports").glob("*.md")) +
                          list((run / "03_deep_dives").glob("*.md")))
    if not report_files:
        W("no reports found in 02_reports/ or 03_deep_dives/")
    for path in report_files:
        fm = read_frontmatter(path)
        if fm is None:
            E(f"{path}: missing or malformed YAML frontmatter")
            continue
        missing = REQUIRED_REPORT_KEYS - set(fm)
        if missing:
            E(f"{path}: frontmatter missing keys {sorted(missing)}")
        if fm.get("verdict") not in VERDICTS:
            E(f"{path}: invalid verdict {fm.get('verdict')!r}")
        agent_id = fm.get("agent_id", path.stem)
        for f in fm.get("findings") or []:
            fid, sev = f.get("id", ""), f.get("severity", "")
            if not FINDING_ID_RE.match(fid):
                E(f"{path}: malformed finding id {fid!r}")
                continue
            if fid in findings:
                E(f"duplicate finding id {fid} ({path} and {findings[fid]['src']})")
            if sev not in SEVERITIES:
                E(f"{path}: finding {fid} has invalid severity {sev!r}")
            elif f"-{SEV_LETTER[sev]}" not in fid:
                E(f"{path}: finding {fid} id letter does not match severity {sev}")
            if not fid.startswith(str(agent_id)):
                W(f"{path}: finding {fid} does not start with agent_id {agent_id}")
            if not f.get("evidence"):
                E(f"{path}: finding {fid} has no evidence paths")
            if f.get("evidence_type") not in EVIDENCE_TYPES:
                E(f"{path}: finding {fid} invalid evidence_type {f.get('evidence_type')!r}")
            findings[fid] = {"severity": sev, "src": str(path)}
    return findings


def lint_findings_all(run: Path, report_findings: dict, final: bool):
    """Predicates 2 & 6: consolidation coverage, exits valid, no pending, no parked BLOCKING."""
    path = run / "04_cross_review" / "findings_all.csv"
    if not path.exists():
        (E if final else W)(f"{path} missing")
        return
    rows = read_csv(path)
    consolidated = {r.get("finding_id", "") for r in rows}
    for fid in set(report_findings) - consolidated:
        E(f"finding {fid} present in a report but absent from findings_all.csv")
    for r in rows:
        fid, exit_v = r.get("finding_id", "?"), (r.get("exit") or "").strip()
        if exit_v == "pending" or not exit_v:
            (E if final else W)(f"findings_all.csv: {fid} exit is pending/empty")
        elif not re.match(r"^(verdict|ledger|escalated):.+$", exit_v):
            E(f"findings_all.csv: {fid} malformed exit {exit_v!r}")
        if r.get("severity") == "BLOCKING" and exit_v.startswith("ledger:"):
            E(f"findings_all.csv: BLOCKING finding {fid} parked in ledger (forbidden; "
              f"must be adjudicated or escalated)")


def lint_conflicts(run: Path, verdict_ids: set, oq_ids: set, final: bool):
    """Predicate 3: every conflict resolved; disposition_ref resolvable."""
    path = run / "04_cross_review" / "conflict_matrix.csv"
    if not path.exists():
        W(f"{path} missing (acceptable only if Phase 4 was skipped per scope.md)")
        return
    for r in read_csv(path):
        cid = r.get("conflict_id", "?")
        res, ref = (r.get("resolution") or "").strip(), (r.get("disposition_ref") or "").strip()
        if res not in RESOLUTIONS:
            (E if final else W)(f"conflict {cid}: unresolved/invalid resolution {res!r}")
            continue
        if not ref:
            E(f"conflict {cid}: resolution {res} but empty disposition_ref")
        elif res == "adjudicated" and ref not in verdict_ids:
            E(f"conflict {cid}: disposition_ref {ref!r} not found in verdict_table item_id")
        elif res == "ledger" and ref not in oq_ids:
            E(f"conflict {cid}: disposition_ref {ref!r} not found in open_questions.md")
        elif res == "escalated" and not (run / "decisions" / f"{ref}.md").exists():
            E(f"conflict {cid}: escalation file decisions/{ref}.md missing")


def lint_verdicts(run: Path):
    """Predicate 4: grades valid; C/D rows carry rebuild prescriptions."""
    path = run / "05_adjudication" / "verdict_table.csv"
    if not path.exists():
        W(f"{path} missing (run not yet adjudicated)")
        return set()
    ids = set()
    for r in read_csv(path):
        iid, grade = r.get("item_id", "?"), (r.get("grade") or "").strip()
        ids.add(iid)
        if grade not in GRADES:
            E(f"verdict_table: {iid} invalid grade {grade!r}")
        if grade in {"C", "D"} and not (r.get("rebuild_prescription") or "").strip():
            E(f"verdict_table: {iid} grade {grade} without rebuild_prescription")
        etypes = {t.strip() for t in (r.get("evidence_types") or "").split(";") if t.strip()}
        if etypes and etypes <= {"reviewer_inference", "manager_inference"}:
            E(f"verdict_table: {iid} rests on inference only (predicate 7 hard floor)")
    return ids


def lint_ledger(run: Path):
    """Ledger entries carry required fields; returns OQ ids."""
    path = run / "06_final" / "open_questions.md"
    ids = set()
    if not path.exists():
        W(f"{path} missing")
        return ids
    text = path.read_text(encoding="utf-8", errors="replace")
    for block in re.split(r"^###\s+", text, flags=re.M)[1:]:
        oq = block.splitlines()[0].strip()
        ids.add(oq)
        for field in ("related_findings", "positions", "impact",
                      "confidence", "recommended_disposition", "trigger_watch"):
            if field not in block:
                E(f"open_questions.md: {oq} missing field {field!r}")
    return ids


def lint_state_and_decisions(run: Path, final: bool):
    """Predicate 5: ESC/DEC closure; gates; run state."""
    esc = {p.stem.split("-", 1)[1] for p in (run / "decisions").glob("ESC-*.md")} \
        if (run / "decisions").exists() else set()
    dec = {p.stem.split("-", 1)[1] for p in (run / "decisions").glob("DEC-*.md")} \
        if (run / "decisions").exists() else set()
    for n in esc - dec:
        (E if final else W)(f"ESC-{n} has no matching DEC-{n} (user ruling missing)")

    gates = run / "01_evidence" / "gate_results.csv"
    if gates.exists():
        for r in read_csv(gates):
            if (r.get("blocking", "").strip().lower() in {"yes", "true", "1"}
                    and (r.get("status") or "").strip().lower() != "pass"):
                E(f"blocking gate {r.get('gate_id')} status={r.get('status')!r} "
                  f"(requires an explicit DEC override; verify in adjudication)")
    else:
        W(f"{gates} missing")

    state = run / "run_state.yaml"
    if not state.exists():
        E("run_state.yaml missing")
        return
    st = yaml.safe_load(state.read_text(encoding="utf-8")) or {}
    if final and st.get("status") != "complete":
        E(f"run_state status is {st.get('status')!r}, expected 'complete'")
    if not st.get("params_locked"):
        E("run_state: params_locked is not true (intake never completed?)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    final = "--final" in sys.argv
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    run = Path(args[0])
    if not run.is_dir():
        print(f"ERROR: {run} is not a directory", file=sys.stderr)
        sys.exit(2)

    report_findings = lint_reports(run)
    verdict_ids = lint_verdicts(run)
    oq_ids = lint_ledger(run)
    lint_findings_all(run, report_findings, final)
    lint_conflicts(run, verdict_ids, oq_ids, final)
    lint_state_and_decisions(run, final)

    print(f"lint_run.py — {run}  (mode: {'final' if final else 'mid-run'})")
    print(f"  findings seen : {len(report_findings)}")
    print(f"  errors        : {len(errors)}")
    print(f"  warnings      : {len(warnings)}")
    for m in errors:
        print(f"  ERROR  {m}")
    for m in warnings:
        print(f"  WARN   {m}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
