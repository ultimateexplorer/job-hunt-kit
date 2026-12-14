# Resume and cover letter files

Resumes and cover letters are written as YAML files and built into Word and PDF with:

```
python tools/build.py resumes/master.yaml
```

A full example: [examples/nurse/resume.yaml](../examples/nurse/resume.yaml).

## Resume

```yaml
output: Jane Doe - Acme Staff Nurse   # file name in documents/, without .docx/.pdf
max_pages: 2                          # build reports when this is exceeded
style:                                # all optional
  font: Arial                         # Arial (default), Calibri or Georgia
  size: 10.5                          # body text size in points
  accent: 1F3A5F                      # hex color for the name and headings
  paper: letter                       # letter (US) or a4
  margin_side: 0.6                    # inches
  margin_top: 0.5

name: Jane Doe
headline: Registered Nurse  |  Telemetry  |  Charge Nurse   # optional line under the name
contact:                              # shown on one line; web addresses become links
  - Denver, CO
  - (555) 555-0100
  - jane@example.com
  - linkedin.com/in/janedoe

sections:                             # in the order they should appear
  - title: Professional Summary
    text: One paragraph.

  - title: Core Skills
    items:                            # each item is plain text, or a label with text
      - label: Clinical
        text: Telemetry, wound care, IV therapy
      - Plain bullet without a label
    compact: true                     # optional: slightly smaller text for this section

  - title: Professional Experience
    jobs:
      - employer: Example Hospital
        location: Denver, CO
        note: Career break (2019 - 2020) to care for a family member.   # optional italic line above the employer
        roles:                        # one employer can have several roles
          - title: Registered Nurse
            dates: Jun 2019 - Present # keep "Mon YYYY - Mon YYYY" or "Present": parsers read this pattern
            bullets:
              - Plain bullet.
              - label: Charge nurse
                text: Bullet with a bold lead-in.

  - title: Education
    items:
      - Bachelor of Science in Nursing, Example University, 2016
```

Section titles are free text, but standard ones ("Professional Summary", "Skills", "Professional Experience", "Education", "Licenses & Certifications", "Projects") are what applicant tracking systems look for.

YAML tips: text with a colon followed by a space, or starting with a quote or a dash, needs quotes around it. For long text, `>-` on the first line lets you wrap it over several lines.

## Cover letter

```yaml
type: letter
output: Jane Doe - Acme Staff Nurse Cover Letter
from: resumes/master.yaml     # takes name, contact line and style from this resume
date: December 14, 2026
to:
  - Hiring Team
  - Acme Health
greeting: Dear Hiring Team,
paragraphs:
  - First paragraph.
  - Second paragraph.
closing: Sincerely,
```

## PDF and Word

- The PDF is made in plain Python (the fpdf2 library), so it works on Mac, Windows and Linux without Word. It uses Arial from the system (Liberation Sans on Linux).
- The .docx is made separately for sites that ask for Word. Its line breaks can differ slightly from the PDF; the PDF is what the page count is measured on. The Python PDF leaves slightly more space between lines than Word, so a resume that fits in the PDF also fits in Word.
- To make the PDF from the .docx instead, so both match exactly: `--pdf-from word` (Microsoft Word on Windows, or on a Mac with `pip install docx2pdf`) or `--pdf-from libreoffice` (free; on a Mac `brew install --cask libreoffice`).
