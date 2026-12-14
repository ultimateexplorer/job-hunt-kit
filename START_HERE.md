# Start here

## What you need

- **An AI agent that can read and write files and run commands** in a folder on your computer: Claude Code, Antigravity, Codex, Cursor, Gemini CLI or similar. To have it fill in application forms, it also needs a browser it can drive (Claude Code's browser tools, Antigravity's browser, or a browser extension).
- **Python 3.10 or newer.** Mac: open Terminal and run `python3 --version`; if it is missing, install it from [python.org](https://www.python.org/downloads/) or with `brew install python`. Your agent can help with this.
- **Optional, recommended:** a free GitHub account, so your job search is saved and backed up in a private repository.

You do **not** need Microsoft Word: the PDF is made in plain Python on Mac, Windows and Linux.

## 1. Get your own private copy

Your copy will hold your phone number, pay expectations and work history, so it must be **private**.

- **With GitHub:** on this repository's page, click **Use this template** > **Create a new repository**, choose **Private**, and create it. Then clone it to your computer (`git clone <your repository's address>`), or ask your agent to.
- **Without GitHub:** click **Code** > **Download ZIP** and unzip it into a folder.

## 2. Install the tools

In a terminal, inside the folder:

```
pip install -r tools/requirements.txt
```

On a Mac, use `pip3` if `pip` is not found. Or simply ask your agent to do it.

## 3. Start your agent in that folder and paste this

```text
This folder is my job search kit. Read AGENTS.md and follow it exactly. I'm a new user: start the onboarding interview in docs/onboarding.md. I'll share my current resume first.
```

The agent will ask about your work a few questions at a time, write down your stories, build your master resume and show it to you. After that, for any job:

```text
Here's a job I want to apply for: <link or pasted posting>. Follow docs/workflow.md.
```

## If your assistant can't run code or keep files (ChatGPT or Claude in a browser)

You can still use the method, without the scripts. Paste this at the start of a conversation, and keep the profile and story bank it writes in a document you paste back next time.

```text
Act as my job search assistant. Rules: never add a skill, number, title or credential I have not confirmed; turn gaps into questions for me. Use "I" for my own work and "we" for team work. Mark estimates as estimates. Ask me before choosing an example or story. Keep tailoring subtle: reorder and adjust wording, never invent. Nothing is submitted without my yes.

First, interview me a few questions at a time: my current resume (I'll paste it), each job (what I did, tools, results and whether numbers were measured or estimated), licences and certifications, what jobs I want, pay floor, location and schedule limits. Then write: (1) my profile of standard form answers, (2) a story bank of everything I told you, with who did it and how verified, (3) a master resume in plain text, single column, standard headings, dates as "Mon YYYY - Mon YYYY".

For each job I give you: list its required and preferred qualifications, grade my resume on each as fit, partial or gap with quotes from my resume as evidence, ask me about the gaps, then tailor a copy of the resume and draft any form answers for my approval.
```

## Good to know

- Nothing is sent to an employer without your clear yes, and you do the sign-ins, codes, CAPTCHAs, consent boxes and file uploads yourself.
- The ATS score is an estimate for comparing versions of your resume against one job, not a pass mark. Real recruiters still read.
- Some job sites limit automated use. You can always do the final click yourself.
