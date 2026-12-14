# ATS checker

`tools/ats_check.py` reads a resume the way an applicant tracking system (ATS) does and scores it against one job posting. Use it to compare versions of a tailored resume and to find gaps worth asking the user about. It is a model built from what the vendors document, not a copy of any vendor's formula: none of them publishes one.

## How to run it

```
python tools/ats_check.py "documents/<resume>.pdf" applications/postings/<company>-<role>.txt --out applications/ats/<company>-<role>-ats.md
```

- Save each posting's full text with its headings ("Required Qualifications", "Nice to Have"): the checker uses them to tell required skills from preferred ones.
- Output: a score from 0 to 100, a match band, and a report listing hard requirements, missing skills, weakly shown skills, posting terms it does not recognise, and parsing problems.
- Leave out `--out` to print the report.

The skill list (`tools/skills.json`) covers technology, healthcare and nursing, education, sales, finance and general business. Each skill lists the phrases that count as the same skill. For another field, add its skills as postings show them.

## AI judging mode

`tools/ats_judge.py` grades each requirement in the posting as **fit**, **partial** or **gap**, quotes the resume as evidence, and lists claims a reviewer would discount. It models how Workday's HiredScore describes its grading (a fit and gap analysis per qualification) and how newer matchers read meaning rather than exact words. Use it with `ats_check.py`: the word checker shows what a keyword search finds, the judge shows what a careful reader would conclude.

Score: required items weigh 3, responsibilities 2, preferred 1; fit counts 1, partial 0.5, gap 0. Letter grade A (85+), B (70+), C (55+), D; two required gaps cap it at C, one at B.

**Two ways to run it, same prompt and JSON format:**

- **Agent as judge (default, no API key):**
  1. `python tools/ats_judge.py prepare "documents/<resume>.pdf" applications/postings/<file>.txt --out <folder>` writes `<folder>/judge_prompt.md`.
  2. The agent reads that prompt and writes its answer as `<folder>/judgment.json`. A fresh sub-agent, if your tool has them, judges more independently than the agent that wrote the resume.
  3. `python tools/ats_judge.py report <folder>/judgment.json --out applications/ats/<company>-<role>-judgment.md` checks the JSON, scores it and writes the report. `--out` is a file path.
- **Claude API:** `python tools/ats_judge.py run "documents/<resume>.pdf" applications/postings/<file>.txt --out report.md` (needs `pip install anthropic` and an `ANTHROPIC_API_KEY`). `--model` picks the model.

**Safeguards:** the report command rejects a judgment that breaks the schema (an unknown grade, a fit without evidence) and flags any evidence quote that is not in the resume word for word. Suggestions may only reword what the resume already says; anything else is written as "Ask the user: ...".

## What the research found (December 2026)

**Who runs what.** Workday is the most common ATS at Fortune 500 companies (about 40%, with SAP SuccessFactors about 12%). Across a broader set of companies, Greenhouse, Workday, Lever and iCIMS each hold 14–19%.

**What they do with a resume:**

1. **Parse it into fields.** The parser extracts plain text (no OCR), finds sections by their headings, and pulls out employers, titles, dates and education. Two-column layouts, tables, text boxes, images and icon fonts are the most common causes of scrambled or lost data. Workday notes that parsing results depend on format and word order.
2. **Knock out on hard requirements.** Knockout questions (work authorization, sponsorship, location, licenses, sometimes years) are the one place ATSs reliably reject automatically. In a recruiter survey, 92% said their system does not auto-reject on resume content; the 8% who did tied it to hard criteria.
3. **Match and rank.** The newer AI features score the match and sort candidates; they do not reject:
   - **Greenhouse Talent Matching:** the hiring team "calibrates" 4–6 weighted skills; several resume terms can map to one skill; candidates land in Strong, Good, Partial or Limited match, or Needs manual review. It "does not automatically advance or reject candidates."
   - **Workday:** a machine-learning skills match compares Skills Cloud skills from the application and resume with the requisition's skills; required skills weigh more. HiredScore (Workday) grades each candidate with a fit and gap analysis against each qualification.
   - **iCIMS Role Fit:** an AI ranking that groups candidates into tiers.
4. **Recruiters search.** Recruiters filter and search the parsed records by keywords and titles, so the posting's own words matter.

**Jobscan**, the best-known resume checker, ranks hard skills first, then education (only when the posting asks for an advanced degree), then job title, then soft skills, and suggests aiming for a 75% match.

## How the checker models this

| Stage | What it does | Based on |
| --- | --- | --- |
| Parse | Extracts text with PyMuPDF (as a parser would), finds standard headings, contact details and "Mon YYYY - Mon YYYY" roles, adds up years without double-counting overlapping roles, and warns about columns, tables, images, ligatures and icon fonts | Parser behaviour and common failures |
| Knockout | Lists years, degree, licence, certification, sponsorship, clearance, travel, location, schedule and background-check requirements to answer honestly | Knockout questions |
| Match (60%) | Finds the posting's skills through `tools/skills.json` (each skill with its synonyms). Weights them by where they appear (required 3, responsibilities 2, preferred 1, title 3), with a cap so repetition helps but does not dominate. Soft skills count half. Credit: 1.0 if shown in a role from the last 5 years (or, for licences, certifications and degrees, listed in those sections), 0.75 if only in older roles, 0.6 if only in the skills list or summary | Greenhouse calibration and skill mapping, Workday required-skill weighting, HiredScore's fit and gap per qualification, Jobscan's hard skills first |
| Title (15%) | Share of the posting title's words found in the headline or latest job title | Jobscan, recruiter title searches |
| Years (15%) | Years found against the highest "N+ years" in the posting | Knockout and HiredScore requirements |
| Parse (10%) | Drops 15 points per parsing warning | Parser failures |

Bands follow Greenhouse: 80+ Strong, 65–79 Good, 50–64 Partial, below 50 Limited.

## How to use the results

- **Missing required skills are questions for the user, not words to add** (AGENTS.md rule 1). If they have not done it, it stays a gap and goes in the application file's gap list.
- **"Listed only" skills** are the best place to gain points honestly: if the user has done the work, a bullet that shows it earns more than a skills-list entry.
- **Compare versions, not absolute numbers.** A tailored resume should beat the master on its own posting. A few points of difference is noise.
- **Unknown terms:** if a real skill shows up there, add it to `tools/skills.json` with its synonyms.

## Limits

- No real ATS formula is public; the weights here are judgment calls based on the documented behaviour above.
- Real matchers use language models and can credit related experience this checker misses (and the reverse). Treat a difference of a few points as noise.
- Requirement detection relies on the posting's headings; a posting without them is weighted as responsibilities throughout.
- Title matching is word overlap only; "Staff Nurse, 4 West" earns little toward "Registered Nurse - PCU" even though the work matches.

## Sources

- [Jobscan: Fortune 500 ATS usage](https://jobscan.co/blog/fortune-500-use-applicant-tracking-systems/)
- [Greenhouse Support: Talent Matching](https://support.greenhouse.io/hc/en-us/articles/41396009937307-Talent-Matching)
- [Workday admin guide: candidate skills match](https://doc.workday.com/admin-guide/en-us/human-capital-management/recruiting/candidates/candidate-skills-match/bmj1604095304483.html)
- [Workday blog: review candidates faster (HiredScore grading)](https://blog.workday.com/en-us/screen-candidates-50-faster-workday-recruiting.html)
- [Enhancv: how iCIMS works (Role Fit)](https://enhancv.com/blog/how-does-icims-work/)
- [Enhancv: does ATS reject resumes (recruiter survey)](https://enhancv.com/blog/does-ats-reject-resumes/)
- [The Forage: knockout questions](https://www.theforage.com/blog/basics/applicant-tracking-system)
- [Jobscan tutorial: match rate priorities](https://www.jobscan.co/jobscan-tutorial)
- [Recruiterflow: where resume parsing fails](https://recruiterflow.com/blog/resume-parsing/)
- [ATS parsing failures](https://atsverification.com/blog/10-most-common-ats-parsing-failures/)
