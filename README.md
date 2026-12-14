# Job hunt kit

A folder you give to your AI agent (Claude Code, Antigravity, Codex, Cursor, Gemini CLI) so it can run your job search with you, honestly and with your approval at every step. It works for any field: nursing, teaching, software, sales, finance, trades.

**New here? Read [START_HERE.md](START_HERE.md).**

## What the agent does with it

- **Interviews you** about your work, a few questions at a time, and asks the specific things your field cares about (a nurse's licences, units and certifications; an engineer's systems and who built what).
- **Keeps a story bank** of everything you told it: what happened, whether you did it or your team did, and whether a number was measured or estimated. Every resume line and form answer comes from there.
- **Builds a master resume**, then a **tailored copy for each job**, as Word and PDF, single column and easy for applicant tracking systems to read. It checks the page count and layout after every change.
- **Scores each resume against the posting** two ways: a keyword checker modelled on how tracking systems parse and match, and an AI judge that grades every requirement as fit, partial or gap with quotes from your resume.
- **Turns gaps into questions for you,** never into invented claims.
- **Fills in application forms** for you to check, drafts written answers from your own stories, and submits only after your yes. You handle sign-ins, verification codes, CAPTCHAs, consent boxes and uploads.
- **Keeps records:** a tracker of every application, the exact answers you sent, and a log of what happened since.

## What it will not do

- Add a skill, number, title or credential you have not confirmed.
- Send anything without your clear yes.
- Enter passwords or codes, pay for anything, or store ID or licence numbers.

## How it is organized

| Path | What it is |
| --- | --- |
| [AGENTS.md](AGENTS.md) | The rules your agent follows (CLAUDE.md and GEMINI.md point to it) |
| [docs/onboarding.md](docs/onboarding.md) | The first interview, with questions by field |
| [docs/workflow.md](docs/workflow.md) | One job from picking it to recording the application |
| [docs/resume-files.md](docs/resume-files.md) | The resume and cover letter file format |
| [docs/ats-checker.md](docs/ats-checker.md) | How the ATS checker and AI judge work, the research behind them, and their limits |
| [docs/outside-review.md](docs/outside-review.md) | A prompt for a second agent to review an application |
| `me/` | Your profile, preferences and story bank (templates until onboarding fills them) |
| `resumes/`, `letters/` | Your resumes and cover letters as YAML files |
| `documents/` | The built Word and PDF files |
| `applications/` | Tracker, one file per application, saved postings, ATS reports |
| `tools/` | `build.py`, `ats_check.py`, `ats_judge.py`, `skills.json` |
| [examples/nurse/](examples/nurse/) | A made-up nurse's resume, cover letter and job posting to try the tools on |

Try the tools on the example:

```
pip install -r tools/requirements.txt
python tools/build.py examples/nurse/resume.yaml
python tools/ats_check.py "documents/Jordan Rivera - Resume (example).pdf" examples/nurse/posting.txt
```

## Privacy

Your copy holds personal details, so keep it private (GitHub's **Use this template** lets you choose Private). Never commit passwords, government ID numbers, licence numbers or document scans. Everything stays in your folder and your own repository; the scripts send nothing anywhere, except `ats_judge.py run`, which you would choose to use with your own Claude API key.

## Disclaimer

This is a personal tool shared as is. It does not guarantee interviews or offers, and the ATS score is an estimate, not any vendor's real formula. You are responsible for what you submit and for following each job site's terms of use.

## License

MIT. See [LICENSE](LICENSE).
