# One job, start to finish

The loop for every application. Steps marked **(user)** wait for the user.

## 1. Pick the job

- If the user saves jobs on a job board (LinkedIn Saved, Indeed, a company's site), read every page of that list and add any job not yet in `applications/saved-jobs.md` (company, title, job id, link, date seen).
- Check each new job against `me/preferences.md`: pay floor, location, remote or on site, travel, schedule, deal-breakers. Note when pay is not listed.
- Recommend the best few with one line each on why (fit, pay, age of the posting, number of applicants). **(user)** They pick.

## 2. Save the posting

- Copy the full text into `applications/postings/<company>-<role>.txt`. Keep its headings ("Responsibilities", "Required", "Preferred") because the ATS checker weighs requirements by heading. Add the job id, link, pay range, location and the date you read it at the top.
- Open the apply link and check the job is still open on the company's own site. Job boards often keep listing jobs that have closed.
- Create `applications/<company>-<role>.md` from `applications/_template.md` and add a row to `applications/README.md` with status `Drafting`.

## 3. Baseline and gaps

- Run the ATS check with the master resume (or the closest tailored one) to see where it starts.
- List what the posting asks for that the resume does not show. Check `me/stories.md` first; then ask the user short, specific questions about the rest. A "no" is a fine answer: it goes on the gap list.
- Record new facts in the story bank straight away.

## 4. Tailor the resume

- Copy the master to `resumes/<company>-<role>.yaml` and set `output` to a file name like `Firstname Lastname - <Company> <Role>`.
- Adjust the headline toward the job title (only titles that are honest for them), the summary, the order of skills and bullets, and wording toward the posting's terms where the meaning is the same. Do not add anything unconfirmed.
- Build, fix the layout checks (page count, split bullets, hanging words), rebuild.

## 5. Check it

- ATS check and AI judge (see AGENTS.md). Save both under `applications/ats/`.
- Read them with the user: score, missing required skills, skills only listed and not shown in a bullet, knockout requirements (licence, years, authorization, location). Suggest honest changes; apply the approved ones; rebuild; recheck.
- Optional: an outside review by another agent, using [outside-review.md](outside-review.md). Weigh its findings against the story bank; it only knows what is written down.
- Set the status to `Ready`. **(user)** They approve the resume.

## 6. Cover letter (if the form takes one, or the user wants one)

- **(user)** Ask which two or three stories to lead with. Suggest the ones that answer what the posting stresses.
- Write `letters/<company>-<role>.yaml` (see [resume-files.md](resume-files.md)), build it, keep it to 1 page, show it. **(user)** They approve.

## 7. Fill in the application

Needs an agent that can drive a browser. If yours cannot, give the user the answers to paste, field by field.

- Open the application. If it needs an account or a sign-in, the user does that.
- Fill the fields from `me/profile.md`. For each written question, draft an answer from the story bank and show the exact text. **(user)** They approve each answer word for word.
- Things the user does: uploading files (give them the full path of the PDF), passwords, codes, CAPTCHAs, consent and acknowledgement boxes.
- Watch for the site's own rules: a suggested file name, a character limit, a limit on how many jobs you can apply for at that company.
- Before submitting, read every field back and show the user a short summary of what will be sent. **(user)** Submit only after a clear yes. Then check the confirmation page or email.

## 8. Record it

- In the application file: status `Applied`, the date, every form value and each written answer exactly as submitted, the file names sent, and a log line.
- Update the tracker row and `applications/saved-jobs.md`.
- If the user keeps a tracker on the job board, move the job to Applied there too.
- Add the application to the "Used in" line of each story you used.
- Mark the tailored resume as sent: never edit its YAML again.
- Commit and push.

## After applying

- When a recruiter writes, an interview is set or a decision arrives, log it with the date and update the status.
- Before an interview, build a short prep sheet from the posting, the resume that was sent and the stories: likely questions, the story for each, questions to ask them.
