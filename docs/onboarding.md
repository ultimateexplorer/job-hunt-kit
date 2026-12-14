# Onboarding interview (first session)

Goal: learn enough about the user to fill `me/profile.md`, `me/preferences.md` and `me/stories.md`, then build `resumes/master.yaml`. This usually takes one or two sessions. Do not rush it: everything later depends on it.

## How to run the interview

- Explain in two or three sentences what you are going to do and why: you will ask about their work so you can write resumes and answers that are true and specific, and nothing is sent anywhere without their yes.
- Ask a few questions at a time (three to five), not fifty at once. Let them answer in their own words, by voice or text, as long or short as they like.
- Accept "skip", "not sure" and "I'll come back to it". Keep a list of open questions at the end of `me/stories.md`.
- Repeat back what you understood when it matters, especially numbers, titles and dates.
- Ask whether each number was measured or is their estimate. Ask who did the work: them alone, or their team.
- Write things down as you go (rule: update the story bank in the same session), not at the end.

## Step 1. What they already have

Ask them to share any of these (upload, paste, or a file path):

- Their current resume or CV, old resumes, a LinkedIn profile export or text.
- Performance reviews, awards, certificates, a portfolio.
- Two or three job postings they would like to apply for.

Read them first, then use the interview to confirm, correct and fill gaps. A resume is a starting point, not the truth: ask about anything that looks vague, inflated or out of date.

## Step 2. Basics for forms (goes in `me/profile.md`)

- Legal name as it should appear on forms, and the name they want on the resume (they can differ).
- Email, phone, city and state (or country), LinkedIn or portfolio link.
- Work authorization in the country of the job, and whether they need visa sponsorship now or later.
- Where they will work: on site, hybrid, remote; cities; willing to relocate; travel they accept (as a percentage).
- Pay: the lowest they would accept and what they are aiming for. These are for you to judge postings, not for every form.
- Earliest start date and notice period.
- Schedule limits (shifts, nights, weekends, on call), driving licence or a car if jobs need one.
- Optional, only if they want: voluntary self-identification answers (gender, race, veteran status, disability). "Decline to answer" is always fine. Record exactly what they choose.
- References: names and relationships only when they are ready; ask permission before storing phone numbers.

## Step 3. What they want (goes in `me/preferences.md`)

- Job titles they want and would accept; industries; company size; seniority.
- Deal-breakers (pay below a floor, commute, night shifts, travel over a limit).
- How they like to sound: formal or plain, words they dislike, anything they do not want mentioned (a gap year, a former employer).
- Page limits for resumes, and whether they want cover letters by default.

## Step 4. Career walk-through (goes in `me/stories.md`)

Go role by role, newest first. For each role:

- Employer, title (and any title changes), city, start and end month and year.
- What the team or unit did, its size, and who they reported to.
- What they did day to day, in their own words.
- Systems, tools, equipment and methods they used.
- Two or three things they are proud of: what was the situation, what did they do, what changed afterwards. Any numbers, and whether measured or estimated.
- Anything they led, taught, fixed, improved or started.
- Why they left (for interviews; never on the resume unless they want it).

Also ask about gaps between jobs (a break, caring for family, study, relocation) and how they want to describe them.

## Step 5. Credentials

- Degrees, diplomas and training, with school and year. Use the exact official name of each degree.
- Licences: type, state or country, status and expiry. Record that a licence exists, never its number.
- Certifications: name, issuer, expiry.
- Languages and level.

## Step 6. Stories for questions and interviews

Ask for one example of each, in their words, and record it with who did what:

- A hard problem they solved.
- A mistake or failure and what they learned.
- A disagreement or a difficult person, and how it ended.
- A time they led without being the manager, or taught someone.
- A time they improved how something was done.
- A time they went beyond their job.

## Questions by field

Use the ones that fit; ask what else matters in their field. These are examples, not a script.

**Nursing and healthcare**
- Licence type (RN, LPN/LVN, NP), states, multistate compact.
- Certifications: BLS, ACLS, PALS, NRP, TNCC, specialty (CCRN, PCCN, CMSRN, CEN, OCN, and so on), with expiry dates.
- Units and specialties (med-surg, telemetry, ICU, ED, OR, L&D, pediatrics, home health), bed count, typical patient ratio.
- Charge nurse, preceptor, float pool, travel contracts, committees, rapid response.
- Electronic health records (Epic, Cerner, Meditech) and equipment.
- Shifts they can work; quality or safety projects (falls, infections, readmissions).

**Teaching and education**
- Licence or credential, state, subjects and grade levels, endorsements (special education, ESL).
- Class sizes, curriculum work, assessment results, IEP or 504 experience, coaching or clubs.

**Software and technology**
- Languages, frameworks, cloud, databases; what they built and shipped, its scale and users.
- Their part versus the team's; production incidents; code reviews; design decisions.

**Sales and customer success**
- What they sold, to whom, deal sizes, quota and attainment (only real figures), sales cycle, CRM.
- Biggest wins and losses, territories, renewals.

**Finance and accounting**
- CPA or other credentials, close process, reporting, audits, ERP and tools, industries.

**Skilled trades, operations and logistics**
- Licences and certifications (electrical, HVAC, CDL, forklift, OSHA), equipment, safety record, team size, shifts.

**Customer service, retail and hospitality**
- Volume handled, systems, languages, handling complaints, training others, promotions.

**Office, administration and project work**
- Tools (Excel, ERP, scheduling), budgets, events, projects run from start to finish.

**New graduates and career changers**
- Clinical rotations, internships, capstone or class projects, volunteer work, transferable skills from earlier jobs.

**Returning after a break**
- What they did during it, what they kept current (courses, volunteering), and how they want to say it in one line.

## Step 7. Build the master resume

1. Copy `examples/nurse/resume.yaml` (or start from `resumes/master.yaml`) and fill it from what you learned. Put every true, relevant thing in it; tailoring removes, it does not add.
2. Build it: `python tools/build.py resumes/master.yaml`. Show the user the PDF (link and full path).
3. Ask what is wrong, missing or not how they would say it. Fix, rebuild, repeat until they approve.
4. Commit and push.

Then ask whether they want to start with a job: see [workflow.md](workflow.md).
