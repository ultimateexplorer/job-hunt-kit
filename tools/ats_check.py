"""Local ATS-style check: how would an applicant tracking system read this resume against this posting?

Usage:
    python tools/ats_check.py <resume.pdf|.docx> <posting.txt> [--out report.md]

No ATS publishes its scoring formula, so this is a model of what the leading systems are documented to do
(see docs/ats-checker.md for the research behind each stage):

  1. Parse    - extract plain text the way a resume parser does (no OCR, layout lost), find the standard
                sections, contact details and dated roles. Parsing problems are the most common real failure.
  2. Knockout - list the posting's hard requirements (years, degree, sponsorship, location, travel). Knockout
                questions are the one place ATSs reliably auto-reject, so these are flagged, not scored.
  3. Match    - turn the posting into weighted skills (required > responsibilities > preferred; repeated skills
                weigh more), map synonyms to one skill (Greenhouse Talent Matching, Workday Skills Cloud), and
                credit each skill more when the resume shows it in recent experience than when it is only listed.
  4. Rank     - combine skills, title and years into a 0-100 estimate, reported in Greenhouse's match bands
                (Strong / Good / Partial / Limited). Recruiters use such scores to sort, not to reject.

The score is an estimate for comparing versions of a resume against one posting. Treat the lists of missing
skills as questions for the user, never as words to add: AGENTS.md rule 1 (no bluffing) still applies.
"""
import argparse, datetime as dt, json, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TAXONOMY = os.path.join(HERE, "skills.json")

MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
MON = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
RANGE = re.compile(rf"({MON})\s+(\d{{4}})\s*[-–—to]+\s*(Present|Current|Now|({MON})\s+(\d{{4}}))", re.I)

SECTION_NAMES = {
    "summary": ["summary", "professional summary", "profile", "about", "objective"],
    "skills": ["skills", "core skills", "technical skills", "key skills", "tools & technologies", "tools and technologies",
               "technologies", "core competencies"],
    "experience": ["experience", "professional experience", "work experience", "employment", "work history",
                   "employment history", "earlier experience"],
    "projects": ["projects", "independent project", "independent projects", "personal projects"],
    "education": ["education", "education & certifications", "academic background"],
    "certifications": ["certifications", "certificates", "licenses", "licenses & certifications", "licenses and certifications",
                       "certifications & licenses", "credentials"],
}
EVIDENCE_SECTIONS = {"experience", "projects"}
LIST_SECTIONS = {"summary", "skills"}
CRED_SECTIONS = {"certifications", "education"}  # a licence or degree is shown by listing it

REQ_HEAD = re.compile(r"(required|requirements|qualifications|must have|what you bring|you may be a good fit|"
                      r"who you are|what we.re looking for|you have|minimum)", re.I)
PREF_HEAD = re.compile(r"(preferred|nice to have|bonus|plus\b|strong plus|desired|good to have)", re.I)
RESP_HEAD = re.compile(r"(responsibilit|what you.ll do|the role|about the role|key responsibilities|you will)", re.I)
SKIP_HEAD = re.compile(r"(equal opportunity|benefits|what we offer|about us|about the company|we take care|how to apply|"
                       r"privacy|accommodation|perks)", re.I)

STOP = set("""a an and are as at be by for from has have in into is it its of on or our that the their them they this to
we will with you your who what when where which while all any can may more most other such than then these those
via per across within about over under up out new using use used work working team teams role roles years year
experience strong ability including include includes help helps make ensure deliver build building based also
well like each both very high clear real modern key across""".split())


# ---------------------------------------------------------------- taxonomy and matching
def load_taxonomy(path=TAXONOMY):
    data = json.load(open(path, encoding="utf-8"))["skills"]
    out = {}
    for name, spec in data.items():
        pats = []
        for a in sorted(set(spec["aliases"] + [name.lower()]), key=len, reverse=True):
            core = re.escape(a)
            plural = r"(?:s|es)?" if re.match(r".*[a-z]$", a) and len(a) > 3 else ""
            pats.append(rf"(?<![A-Za-z0-9]){core}{plural}(?![A-Za-z0-9#+])")
        out[name] = {"kind": spec["kind"], "rx": re.compile("|".join(pats), re.I), "aliases": spec["aliases"]}
    return out


def find_skills(text, tax):
    """Return {skill: [matched phrases]} found in text."""
    hits = {}
    for name, s in tax.items():
        m = s["rx"].findall(text)
        if m:
            hits[name] = sorted(set(x.lower() for x in m))
    return hits


# ---------------------------------------------------------------- resume parsing
def extract(path):
    """Plain text as a parser sees it, plus layout warnings."""
    warn, info = [], {}
    if path.lower().endswith(".pdf"):
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        doc = fitz.open(path)
        info["pages"] = len(doc)
        text = "\n".join(p.get_text() for p in doc)
        imgs = sum(len(p.get_images()) for p in doc)
        if imgs:
            warn.append(f"{imgs} image(s) in the PDF. Parsers ignore images; any text inside them is lost.")
        for p in doc:
            w = p.rect.width
            starts = [b[0] for b in p.get_text("blocks") if b[4].strip()]
            right = [x for x in starts if x > w * 0.45]
            if len(starts) > 6 and len(right) / len(starts) > 0.25:
                warn.append(f"Page {p.number + 1} looks like it has two columns. Parsers often merge columns line "
                            "by line, scrambling dates and titles.")
        fonts = {f[3] for p in doc for f in p.get_fonts()}
        info["fonts"] = sorted(fonts)
        if not text.strip():
            warn.append("No extractable text: the PDF is a scan or image. Most ATSs will see an empty resume.")
    elif path.lower().endswith(".docx"):
        from docx import Document
        d = Document(path)
        text = "\n".join(p.text for p in d.paragraphs)
        if d.tables:
            warn.append(f"{len(d.tables)} table(s) in the document. Many parsers drop or reorder table cells.")
        sec = d.sections[0]
        if any(p.text.strip() for p in sec.header.paragraphs):
            warn.append("Text in the page header. Some parsers skip headers; keep contact details in the body.")
    else:
        text = open(path, encoding="utf-8").read()
    for bad, why in [("ﬁ", "fi"), ("ﬂ", "fl")]:
        if bad in text:
            warn.append(f"Ligature glyph for '{why}' found; a keyword search for words containing '{why}' can miss.")
            text = text.replace(bad, why)
    if re.search(r"[-]", text):
        warn.append("Private-use characters (icon fonts or symbol bullets) found; they show up as junk in parsers.")
    return text, warn, info


def split_sections(text):
    lines = [l.strip() for l in text.split("\n")]
    names = {alias: key for key, al in SECTION_NAMES.items() for alias in al}
    secs, cur, order = defaultdict(list), "header", ["header"]
    for l in lines:
        key = names.get(re.sub(r"[^a-z& ]", "", l.lower()).strip())
        if key and len(l) < 45:
            cur = key
            if key not in order:
                order.append(key)
            continue
        if l:
            secs[cur].append(l)
    return secs, order


def month_index(mon, year):
    return int(year) * 12 + MONTHS[mon[:3].lower()] - 1


def parse_roles(sec_lines, today):
    """Dated roles with the text that belongs to each (title = nearest non-date line above the dates)."""
    roles, cur = [], None
    for i, l in enumerate(sec_lines):
        if re.search(r"career break|sabbatical", l, re.I):
            if cur:
                cur["text"].append(l)
            continue
        m = RANGE.search(l)
        if m:
            start = month_index(m.group(1), m.group(2))
            end = today if m.group(3).lower() in ("present", "current", "now") else month_index(m.group(4), m.group(5))
            inline = l[:m.start()].strip(" •-(|:")
            title = inline or (sec_lines[i - 1] if i else "")
            cur = {"title": title, "start": start, "end": end, "text": [l]}
            roles.append(cur)
        elif cur:
            cur["text"].append(l)
    return roles


def years_from_roles(roles):
    spans = sorted((r["start"], r["end"]) for r in roles)
    total, last_end = 0, None
    for s, e in spans:
        if last_end is None or s > last_end:
            total += e - s
            last_end = e
        elif e > last_end:
            total += e - last_end
            last_end = e
    return total / 12


def contact(header_text, full):
    return {
        "email": bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", full)),
        "phone": bool(re.search(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", full)),
        "linkedin": bool(re.search(r"linkedin\.com/in/", full, re.I)),
        "location": bool(re.search(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*,\s*(?:[A-Z]{2}\b|[A-Z][a-z]+)", header_text)),
    }


# ---------------------------------------------------------------- posting parsing
def parse_posting(text):
    lines = [l.strip(" \t-•*") for l in text.split("\n")]
    title = next((l for l in lines if l), "")
    tagged, mode = [], "resp"
    for l in lines[1:]:
        if not l:
            continue
        short = len(l) < 60 and not l.endswith(".")
        if short and SKIP_HEAD.search(l):
            mode = "skip"; continue
        if short and PREF_HEAD.search(l):
            mode = "pref"; continue
        if short and REQ_HEAD.search(l):
            mode = "req"; continue
        if short and RESP_HEAD.search(l):
            mode = "resp"; continue
        if mode != "skip":
            tagged.append((mode, l))
    return title, tagged


def hard_requirements(text):
    out = []
    for m in re.finditer(r"(\d+)\s*(?:\+|–\s*\d+|-\s*\d+|to\s+\d+)?\s*(?:\+\s*)?years?[^.\n]{0,80}", text, re.I):
        out.append(("years", int(m.group(1)), m.group(0).strip()))
    if re.search(r"\b(bachelor'?s?|BS|BA|B\.S\.)\b.{0,40}degree|degree in", text, re.I):
        out.append(("degree", None, "Degree mentioned"))
    if re.search(r"\b(master'?s?|MS|M\.S\.|PhD|doctorate)\b", text):
        out.append(("advanced degree", None, "Master's or PhD mentioned"))
    for k, rx in [("sponsorship", r"sponsor"), ("clearance", r"clearance"), ("travel", r"\d+\s*%\s*travel|travel\s*\(?~?\s*\d+\s*%|travel approximately \d+%"),
                  ("location", r"on-?site|hybrid|must (?:live|reside)|relocat"), ("certification", r"certif"),
                  ("license", r"\blicen[sc]e"), ("schedule", r"night shift|nights|weekends|on-?call|rotating shift"),
                  ("background check", r"background check|drug screen")]:
        for m in re.finditer(rx, text, re.I):
            s = text[max(0, m.start() - 60): m.end() + 60].replace("\n", " ")
            out.append((k, None, s.strip()))
            break
    return out


def unknown_terms(posting, tax, resume_lower):
    """Product-like words in the posting that the taxonomy does not know and the resume lacks."""
    known = "|".join(a for s in tax.values() for a in s["aliases"])
    # CamelCase product names (ServiceNow, IntegrationHub) and acronyms (CSM, HRSD): the shapes skills usually take
    cands = set(re.findall(r"\b(?:[A-Z][a-z]+[A-Z][A-Za-z]*|[A-Z]{2,6}s?)\b", posting))
    out = []
    for c in sorted(cands):
        lc = c.lower()
        if lc in STOP or len(c) < 2 or re.fullmatch(known, lc) or lc in resume_lower:
            continue
        out.append(c)
    return out[:25]


# ---------------------------------------------------------------- scoring
WEIGHT = {"req": 3.0, "resp": 2.0, "pref": 1.0}
KIND_MULT = {"hard": 1.0, "domain": 1.0, "soft": 0.5}


def score(resume_path, posting_path, tax=None):
    tax = tax or load_taxonomy()
    today_d = dt.date.today()
    today = today_d.year * 12 + today_d.month - 1
    text, warn, info = extract(resume_path)
    secs, order = split_sections(text)
    posting = open(posting_path, encoding="utf-8").read()
    p_title, tagged = parse_posting(posting)

    # parse checks
    exp_lines = secs.get("experience", []) + secs.get("projects", [])
    roles = parse_roles(exp_lines + secs.get("header", []), today)
    years = years_from_roles([r for r in roles if r["start"] < today])
    con = contact("\n".join(secs.get("header", [])[:4]), text)
    for k, ok in con.items():
        if not ok:
            warn.append(f"No {k} found where parsers look for it.")
    for need in ("experience", "education", "skills"):
        if need not in order:
            warn.append(f"No standard '{need}' heading found; parsers rely on headings to file content.")
    if not roles:
        warn.append("No dated roles found (expected 'Mon YYYY - Mon YYYY' or 'Present').")
    parse_q = max(0.0, 1.0 - 0.15 * len(warn))

    # posting skills, weighted
    weight, where, phrases = defaultdict(float), defaultdict(set), defaultdict(set)
    for mode, line in tagged:
        for sk, ph in find_skills(line, tax).items():
            weight[sk] += WEIGHT[mode]
            where[sk].add(mode)
            phrases[sk].update(ph)
    for sk, ph in find_skills(p_title, tax).items():
        weight[sk] += 3.0; where[sk].add("title"); phrases[sk].update(ph)
    for sk in weight:  # diminishing returns for repetition, like frequency-aware matchers
        weight[sk] = min(weight[sk], 9.0) * KIND_MULT[tax[sk]["kind"]]

    # resume evidence
    recent_cut = today - 5 * 12
    ev_recent, ev_old = set(), set()
    for r in roles:
        found = find_skills(" ".join(r["text"] + [r["title"]]), tax)
        (ev_recent if r["end"] >= recent_cut else ev_old).update(found)
    ev_all_text = " ".join(exp_lines)
    ev_any = set(find_skills(ev_all_text, tax))
    listed = set(find_skills(" ".join(sum((secs.get(s, []) for s in LIST_SECTIONS | {"header"}), [])), tax))
    creds = set(find_skills(" ".join(sum((secs.get(s, []) for s in CRED_SECTIONS), [])), tax))

    rows, got, total = [], 0.0, 0.0
    for sk, w in sorted(weight.items(), key=lambda x: -x[1]):
        if sk in ev_recent:
            credit, how = 1.0, "recent experience"
        elif sk in creds:
            credit, how = 1.0, "listed under licenses, certifications or education"
        elif sk in ev_any or sk in ev_old:
            credit, how = 0.75, "older experience only"
        elif sk in listed:
            credit, how = 0.6, "listed only (skills / summary)"
        else:
            credit, how = 0.0, "missing"
        got += w * credit
        total += w
        rows.append({"skill": sk, "kind": tax[sk]["kind"], "weight": round(w, 1), "credit": credit, "how": how,
                     "required": "req" in where[sk] or "title" in where[sk], "posting_terms": sorted(phrases[sk])})
    skill_score = got / total if total else 0.0

    # title: overlap of meaningful words between posting title and resume headline + latest role title
    def words(s):
        return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP and len(w) > 1}
    head = " ".join(secs.get("header", [])[:2]) + " " + (roles[0]["title"] if roles else "")
    pt = words(re.sub(r"\(.*?\)", "", p_title))
    title_score = len(pt & words(head)) / len(pt) if pt else 0.0

    reqs = hard_requirements(posting)
    need_years = max([n for k, n, _ in reqs if k == "years" and n and n <= 20] or [0])
    years_score = 1.0 if not need_years else min(1.0, years / need_years)

    total_score = round(100 * (0.60 * skill_score + 0.15 * title_score + 0.15 * years_score + 0.10 * parse_q))
    band = ("Strong match" if total_score >= 80 else "Good match" if total_score >= 65 else
            "Partial match" if total_score >= 50 else "Limited match")
    return {
        "resume": resume_path, "posting": posting_path, "posting_title": p_title, "score": total_score, "band": band,
        "parts": {"skills": round(100 * skill_score), "title": round(100 * title_score),
                  "years": round(100 * years_score), "parse": round(100 * parse_q)},
        "years_found": round(years, 1), "years_needed": need_years, "sections": order, "contact": con,
        "roles": [(r["title"][:70], r["start"], r["end"]) for r in roles], "warnings": warn, "info": info,
        "skills": rows, "requirements": reqs,
        "unknown_terms": unknown_terms(posting, tax, text.lower()),
    }


# ---------------------------------------------------------------- report
def report(r):
    L = []
    L.append(f"# ATS check: {os.path.basename(r['resume'])}")
    L.append(f"\nPosting: **{r['posting_title']}** (`{r['posting']}`)\n")
    L.append(f"## Estimate: {r['score']} / 100 ({r['band']})\n")
    p = r["parts"]
    L.append("| Part | Score | Weight | What it models |\n| --- | --- | --- | --- |")
    L.append(f"| Skills match | {p['skills']} | 60% | Posting skills weighted (required > duties > preferred), synonyms merged, more credit when shown in recent experience |")
    L.append(f"| Title match | {p['title']} | 15% | Posting title words found in your headline or latest job title |")
    L.append(f"| Years | {p['years']} | 15% | {r['years_found']} years found in dated roles vs {r['years_needed'] or 'none stated'} asked |")
    L.append(f"| Parsing | {p['parse']} | 10% | Sections, contact details, dated roles, layout risks |")
    L.append("\nScores only sort candidates in real ATSs; recruiters still read. Use this to compare versions, not as a pass mark.\n")

    L.append("## Hard requirements to answer honestly (knockout risk)\n")
    if r["requirements"]:
        for k, n, s in r["requirements"]:
            L.append(f"- **{k}**: {s}")
    else:
        L.append("- None found.")

    miss_req = [s for s in r["skills"] if s["credit"] == 0 and s["required"]]
    miss = [s for s in r["skills"] if s["credit"] == 0 and not s["required"]]
    weak = [s for s in r["skills"] if 0 < s["credit"] < 1]
    L.append("\n## Missing skills the posting requires\n")
    L.append("Ask the user before adding any of these. If they have not done it, it stays a gap.\n")
    for s in miss_req or []:
        L.append(f"- **{s['skill']}** (weight {s['weight']}; posting says: {', '.join(s['posting_terms'])})")
    if not miss_req:
        L.append("- None.")
    L.append("\n## Other missing skills (responsibilities or preferred)\n")
    for s in miss:
        L.append(f"- {s['skill']} (weight {s['weight']}; posting says: {', '.join(s['posting_terms'])})")
    if not miss:
        L.append("- None.")
    L.append("\n## Shown weakly (listed only, or only in older roles)\n")
    L.append("Real matchers trust skills that appear in recent work. If true, a bullet that shows the skill earns more than a skills-list entry.\n")
    for s in weak:
        L.append(f"- {s['skill']}: {s['how']} (weight {s['weight']})")
    if not weak:
        L.append("- None.")
    if r["unknown_terms"]:
        L.append("\n## Posting terms the checker does not know (and the resume lacks)\n")
        L.append("Check by eye; add real skills to `tools/skills.json` so future checks catch them.\n")
        L.append("- " + ", ".join(r["unknown_terms"]))

    L.append("\n## Parsing\n")
    L.append(f"- Sections found, in order: {', '.join(r['sections'])}")
    L.append(f"- Contact: " + ", ".join(f"{k} {'yes' if v else 'NO'}" for k, v in r["contact"].items()))
    L.append(f"- Dated roles found: {len(r['roles'])}")
    for t, s, e in r["roles"]:
        L.append(f"  - {t} ({s // 12}-{s % 12 + 1:02d} to {e // 12}-{e % 12 + 1:02d})")
    for w in r["warnings"]:
        L.append(f"- WARNING: {w}")
    if not r["warnings"]:
        L.append("- No parsing warnings.")

    L.append("\n## All posting skills\n")
    L.append("| Skill | Kind | Weight | Required | Found as |\n| --- | --- | --- | --- | --- |")
    for s in r["skills"]:
        L.append(f"| {s['skill']} | {s['kind']} | {s['weight']} | {'yes' if s['required'] else ''} | {s['how']} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("resume")
    ap.add_argument("posting")
    ap.add_argument("--out", help="write the Markdown report here")
    ap.add_argument("--json", action="store_true", help="print the raw result as JSON")
    a = ap.parse_args()
    r = score(a.resume, a.posting)
    if a.json:
        print(json.dumps(r, indent=2, default=str))
        return
    md = report(r)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(md)
        print(f"{r['score']}/100 {r['band']}  (skills {r['parts']['skills']}, title {r['parts']['title']}, "
              f"years {r['parts']['years']}, parse {r['parts']['parse']})  -> {a.out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)


if __name__ == "__main__":
    main()
