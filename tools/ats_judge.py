"""AI judging mode for the ATS check: grade each posting requirement as fit, partial or gap, with resume evidence.

Modelled on how Workday's HiredScore describes its grading (a fit and gap analysis per qualification) and on
Greenhouse Talent Matching (meaning, not exact words). It complements tools/ats_check.py, which matches words.

Two ways to get the judgment, same prompt and same JSON format:

  Agent (default, no API key): the agent working in this repository is the judge.
    1. python tools/ats_judge.py prepare <resume.pdf> <posting.txt> --out <dir>
       writes <dir>/judge_prompt.md (instructions, schema, resume text, posting text).
    2. The agent reads judge_prompt.md and writes its answer as <dir>/judgment.json.
    3. python tools/ats_judge.py report <dir>/judgment.json [--out report.md]
       checks the JSON against the schema, scores it and writes the report.

  API: python tools/ats_judge.py run <resume.pdf> <posting.txt> [--out report.md]
    Calls the Claude API (pip install anthropic; ANTHROPIC_API_KEY or `ant auth login`). Model: --model, default
    claude-opus-5-5. Saves the raw judgment next to the report.

The judge must quote evidence from the resume; a missing skill is a question for the user, never a word to add
(AGENTS.md rule 1).
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ats_check import extract  # same text a parser would see

DEFAULT_MODEL = "claude-opus-5-5"
IMPORTANCE_WEIGHT = {"required": 3.0, "responsibility": 2.0, "preferred": 1.0}
GRADE_CREDIT = {"fit": 1.0, "partial": 0.5, "gap": 0.0}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["requirements", "weak_claims", "summary"],
    "properties": {
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["requirement", "importance", "grade", "evidence", "reasoning", "suggestion"],
                "properties": {
                    "requirement": {"type": "string", "description": "One qualification or duty from the posting, in its words"},
                    "importance": {"type": "string", "enum": ["required", "responsibility", "preferred"]},
                    "grade": {"type": "string", "enum": ["fit", "partial", "gap"]},
                    "evidence": {"type": "string", "description": "Exact quote(s) from the resume, or empty for a gap"},
                    "reasoning": {"type": "string", "description": "One or two sentences: why this grade"},
                    "suggestion": {"type": "string", "description": "How to show it better using only what the resume or story bank supports, or 'Ask the user: ...' when the gap needs facts they have not given; empty for a clear fit"},
                },
            },
        },
        "weak_claims": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text", "why"],
                "properties": {
                    "text": {"type": "string", "description": "Quote from the resume"},
                    "why": {"type": "string", "description": "Why a recruiter or matcher would not trust it (listed but never shown, vague, no outcome, contradicts dates)"},
                },
            },
        },
        "summary": {"type": "string", "description": "Three sentences at most: overall fit, biggest gaps, biggest strengths"},
    },
}

INSTRUCTIONS = """You are the screening model in an applicant tracking system. Grade this resume against this job posting
the way a careful recruiter, or a matcher like Workday HiredScore, grades fit and gap per qualification.

Steps:
1. List the posting's qualifications and main duties as separate requirements (usually 10 to 25). Merge duplicates.
   Mark each one "required" (under required or minimum qualifications, or stated as a must), "responsibility"
   (what the person will do) or "preferred" (nice to have, bonus, plus).
2. For each, search the whole resume for evidence. Judge meaning, not exact words: work that shows the skill counts
   even if phrased differently. A skill only named in a skills list, without any bullet showing it, is "partial".
   - fit: a bullet shows the person did this, at the level asked.
   - partial: related or smaller-scale work, only listed, or older than about 10 years.
   - gap: nothing in the resume supports it.
   Quote the resume exactly in "evidence". Never infer experience the resume does not state.
3. Years: count from the dated roles. Do not give a fit for "N+ years of X" unless the dates support it.
4. Suggestions may only reword or move what the resume already says. If a gap could only be closed with new facts,
   write "Ask the user: <the question>". Never invent experience, tools, numbers or employers.
5. weak_claims: resume statements a reviewer would discount (vague, no outcome, skills listed but never shown).
6. Reply with JSON only, matching the schema below.
"""


def build_prompt(resume_text, posting_text):
    return (INSTRUCTIONS + "\n## JSON schema\n\n```json\n" + json.dumps(SCHEMA, indent=2) + "\n```\n\n"
            "## Resume (plain text, as a parser extracts it)\n\n<resume>\n" + resume_text.strip() + "\n</resume>\n\n"
            "## Job posting\n\n<posting>\n" + posting_text.strip() + "\n</posting>\n")


# ---------------------------------------------------------------- validation and scoring
def validate(j):
    errs = []
    if not isinstance(j, dict):
        return ["top level is not an object"]
    for k in SCHEMA["required"]:
        if k not in j:
            errs.append(f"missing '{k}'")
    for i, r in enumerate(j.get("requirements", [])):
        for k in SCHEMA["properties"]["requirements"]["items"]["required"]:
            if k not in r:
                errs.append(f"requirement {i + 1}: missing '{k}'")
        if r.get("importance") not in IMPORTANCE_WEIGHT:
            errs.append(f"requirement {i + 1}: importance '{r.get('importance')}'")
        if r.get("grade") not in GRADE_CREDIT:
            errs.append(f"requirement {i + 1}: grade '{r.get('grade')}'")
        if r.get("grade") in ("fit", "partial") and not r.get("evidence", "").strip():
            errs.append(f"requirement {i + 1}: '{r.get('grade')}' without evidence")
    if not j.get("requirements"):
        errs.append("no requirements")
    return errs


def check_quotes(j, resume_text):
    """Evidence must come from the resume. Return requirements whose quotes are not found (whitespace-insensitive)."""
    norm = lambda s: " ".join(s.lower().replace("’", "'").split())
    body = norm(resume_text)
    bad = []
    for r in j["requirements"]:
        ev = r.get("evidence", "").strip()
        if not ev:
            continue
        pieces = [p.strip(" .;\"'") for p in ev.replace("…", "...").split("...")]
        pieces = [p for chunk in pieces for p in chunk.split('" / "')]
        if not any(len(p) > 12 and norm(p)[:60] in body for p in pieces):
            bad.append(r["requirement"])
    return bad


def score(j):
    got = total = 0.0
    for r in j["requirements"]:
        w = IMPORTANCE_WEIGHT[r["importance"]]
        total += w
        got += w * GRADE_CREDIT[r["grade"]]
    pct = round(100 * got / total) if total else 0
    req = [r for r in j["requirements"] if r["importance"] == "required"]
    req_gaps = [r for r in req if r["grade"] == "gap"]
    # Letter grade like HiredScore's A-D: a gap in a required item caps the grade.
    letter = "A" if pct >= 85 else "B" if pct >= 70 else "C" if pct >= 55 else "D"
    if len(req_gaps) >= 2 and letter in ("A", "B"):
        letter = "C"
    elif len(req_gaps) == 1 and letter == "A":
        letter = "B"
    return pct, letter, req_gaps


def report(j, resume_name="", posting_name="", resume_text=None):
    pct, letter, req_gaps = score(j)
    L = [f"# ATS AI judgment: {resume_name}", ""]
    if posting_name:
        L.append(f"Posting: `{posting_name}`\n")
    L.append(f"## Grade {letter} ({pct} / 100)\n")
    counts = {g: sum(1 for r in j["requirements"] if r["grade"] == g) for g in GRADE_CREDIT}
    L.append(f"{counts['fit']} fit, {counts['partial']} partial, {counts['gap']} gap across {len(j['requirements'])} requirements. "
             "Weights: required 3, responsibility 2, preferred 1; fit 1, partial 0.5, gap 0. "
             "Two or more required gaps cap the grade at C, one at B.\n")
    L.append(j["summary"].strip() + "\n")
    if resume_text is not None:
        bad = check_quotes(j, resume_text)
        if bad:
            L.append("**Check by hand:** evidence for these was not found word for word in the resume: " + "; ".join(bad) + "\n")
    order = {"gap": 0, "partial": 1, "fit": 2}
    imp = {"required": 0, "responsibility": 1, "preferred": 2}
    L.append("## Gaps and partial fits\n")
    L.append("Suggestions that start with \"Ask the user\" need facts from them; never add words they have not confirmed.\n")
    for r in sorted(j["requirements"], key=lambda r: (order[r["grade"]], imp[r["importance"]])):
        if r["grade"] == "fit":
            continue
        L.append(f"- **{r['grade'].upper()}** ({r['importance']}): {r['requirement']}")
        if r["evidence"]:
            L.append(f"  - Evidence: {r['evidence']}")
        L.append(f"  - Why: {r['reasoning']}")
        if r["suggestion"]:
            L.append(f"  - Suggestion: {r['suggestion']}")
    if j["weak_claims"]:
        L.append("\n## Claims a reviewer would discount\n")
        for w in j["weak_claims"]:
            L.append(f"- \"{w['text']}\": {w['why']}")
    L.append("\n## All requirements\n")
    L.append("| Grade | Importance | Requirement | Evidence |\n| --- | --- | --- | --- |")
    for r in sorted(j["requirements"], key=lambda r: (imp[r["importance"]], order[r["grade"]])):
        ev = r["evidence"].replace("|", "/").replace("\n", " ")
        L.append(f"| {r['grade']} | {r['importance']} | {r['requirement']} | {ev[:160]} |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- API backend
def judge_api(prompt, model=DEFAULT_MODEL):
    import anthropic
    client = anthropic.Anthropic()
    # Structured output keeps the reply valid JSON; adaptive thinking for the per-requirement reasoning.
    # Server-side fallback retries on another model if a safety classifier declines.
    # Passed through extra_body so this works on SDK versions that predate these parameters.
    resp = client.messages.create(
        model=model,
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
        extra_headers={"anthropic-beta": "server-side-fallback-2026-07-01"},
        extra_body={
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
            "fallbacks": "default",
        },
    )
    if resp.stop_reason == "refusal":
        raise SystemExit("The model declined the request (stop_reason: refusal).")
    if resp.stop_reason == "max_tokens":
        raise SystemExit("The reply was cut off at max_tokens; rerun or raise max_tokens.")
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    return json.loads(text)


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare", help="write the judge prompt for an agent to answer")
    p.add_argument("resume"); p.add_argument("posting"); p.add_argument("--out", required=True, help="folder for judge_prompt.md")
    r = sub.add_parser("report", help="score and report a judgment.json")
    r.add_argument("judgment"); r.add_argument("--resume", help="resume file, to check quotes"); r.add_argument("--out")
    a = sub.add_parser("run", help="judge with the Claude API")
    a.add_argument("resume"); a.add_argument("posting"); a.add_argument("--out"); a.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()

    if args.cmd in ("prepare", "run"):
        resume_text = extract(args.resume)[0]
        posting_text = open(args.posting, encoding="utf-8").read()
        prompt = build_prompt(resume_text, posting_text)
    if args.cmd == "prepare":
        os.makedirs(args.out, exist_ok=True)
        path = os.path.join(args.out, "judge_prompt.md")
        open(path, "w", encoding="utf-8").write(prompt)
        json.dump({"resume": args.resume, "posting": args.posting}, open(os.path.join(args.out, "inputs.json"), "w"))
        print(f"Wrote {path}. Answer it as {os.path.join(args.out, 'judgment.json')}, then run: "
              f"python tools/ats_judge.py report {os.path.join(args.out, 'judgment.json')}")
        return
    if args.cmd == "run":
        j = judge_api(prompt, args.model)
        names = (os.path.basename(args.resume), args.posting)
        if args.out:
            json.dump(j, open(os.path.splitext(args.out)[0] + ".json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    else:
        j = json.load(open(args.judgment, encoding="utf-8"))
        inputs = os.path.join(os.path.dirname(args.judgment), "inputs.json")
        meta = json.load(open(inputs)) if os.path.exists(inputs) else {}
        args.resume = args.resume or meta.get("resume")
        names = (os.path.basename(args.resume or ""), meta.get("posting", ""))
        resume_text = extract(args.resume)[0] if args.resume else None
    errs = validate(j)
    if errs:
        raise SystemExit("Judgment does not match the schema:\n- " + "\n- ".join(errs))
    md = report(j, *names, resume_text=resume_text)
    pct, letter, _ = score(j)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(md)
        print(f"Grade {letter} ({pct}/100) -> {args.out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)


if __name__ == "__main__":
    main()
