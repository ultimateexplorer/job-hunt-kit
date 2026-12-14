# Outside review by a second agent

Before an important application, the user can ask a different agent (another tool, or a fresh session) to review the resume against the posting. A fresh reader catches claims that drifted, wording that sounds copied from the posting, and layout problems the first agent stopped seeing.

The review only knows what is written in this repository. Weigh each finding against the story bank and what the user told you; reject findings that contradict confirmed facts, and say why.

## Prompt to give the reviewing agent

Fill in the angle brackets. Under "Facts you must respect", list the facts from `me/stories.md` that matter for this job, especially anything the user clarified recently, estimates, and things they have not done.

```text
Please review my application for <Company>'s "<Role>" role before I submit. Do not edit or commit anything; just report findings.

Repository: <path or repository name> (git pull first). Read AGENTS.md, me/stories.md, me/profile.md and me/preferences.md.

What to review:
- Resume: documents/<resume>.pdf (built from resumes/<company>-<role>.yaml, copied from resumes/master.yaml)
- Application file: applications/<company>-<role>.md (gaps, ATS score, AI judge report in applications/ats/)
- Posting: applications/postings/<company>-<role>.txt
- Cover letter: <file, or "not decided">

Posting in short: <location, pay, travel; what the job is; the main required and preferred qualifications>.

Facts you must respect:
- <fact, with whether it is measured, remembered or an estimate>
- <something I have not done, so it must stay off>
- My other recent resumes (<list>) must tell the same facts, dates and work. Flag anything that contradicts them.

Please check and report:
1. Any claim not supported by me/stories.md or the facts above. "I" for my own work, "we" for team work. Do numbers read as what they are (measured or estimated)?
2. How well the resume covers the posting, and anything true from me/stories.md that is missing and would fit.
3. Skills listed but never shown in a bullet: keep, drop, or show them in a bullet?
4. Wording: plain, no buzzwords, tailoring subtle (it should not look rewritten for one job).
5. Format: within the page limit, no bullet split across pages, no awkward line breaks.
6. Cover letter: would one help, and if so, what should it lead with?
Give findings as a short list, most important first, with the exact text to change and your suggested replacement.
```
