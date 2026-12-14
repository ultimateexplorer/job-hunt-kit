"""Build a resume or cover letter from a YAML file into Word (.docx) and PDF, then check the layout.

Usage:
    python tools/build.py resumes/master.yaml
    python tools/build.py letters/acme-nurse.yaml
    python tools/build.py resumes/acme-nurse.yaml --pdf-from word        # PDF made by Microsoft Word instead
    python tools/build.py resumes/acme-nurse.yaml --pdf-from libreoffice

Writes documents/<output>.docx and documents/<output>.pdf (<output> comes from the YAML file).

The PDF is made in plain Python by default (fpdf2), so it works the same on Mac, Windows and Linux with no
Word or LibreOffice installed. The PDF is the file to upload and the one the page count is measured on. The .docx
is for sites that ask for Word; its line breaks can differ slightly from the PDF. If Word or LibreOffice is
installed, --pdf-from makes the PDF from the .docx instead, so both files match exactly.

The file format is described in docs/resume-files.md. Layout is single column with standard headings and no
tables, text boxes, images or icons, which is what applicant tracking systems parse best.
"""
import argparse, os, platform, re, shutil, subprocess, sys, tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_STYLE = {"font": "Arial", "size": 10.5, "accent": "1F3A5F", "paper": "letter",
                 "margin_side": 0.6, "margin_top": 0.5}


# ---------------------------------------------------------------- input
def load(path):
    data = yaml.safe_load(open(path, encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected a YAML mapping at the top level")
    data.setdefault("type", "resume")
    if data["type"] == "letter" and data.get("from"):
        src = os.path.join(ROOT, data["from"]) if not os.path.isabs(data["from"]) else data["from"]
        base = yaml.safe_load(open(src, encoding="utf-8"))
        for k in ("name", "contact", "style"):
            data.setdefault(k, base.get(k))
    data["style"] = {**DEFAULT_STYLE, **(data.get("style") or {})}
    data.setdefault("output", os.path.splitext(os.path.basename(path))[0])
    data.setdefault("max_pages", 1 if data["type"] == "letter" else 2)
    if not data.get("name"):
        raise SystemExit(f"{path}: 'name' is missing")
    return data


def as_item(x):
    """A list item is either plain text or {label, text}."""
    if isinstance(x, dict):
        return x.get("label"), str(x.get("text", ""))
    return None, str(x)


def link_for(text):
    t = text.strip()
    if "@" in t and " " not in t:
        return "mailto:" + t
    if re.match(r"^(https?://|www\.|[\w-]+\.(com|org|net|io|dev|me|co|ai|edu)(/|$))", t, re.I):
        return t if t.lower().startswith("http") else "https://" + t
    return None


# ---------------------------------------------------------------- Word (.docx)
def build_docx(d, out):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    st = d["style"]
    accent = RGBColor.from_string(st["accent"])
    size = float(st["size"])
    doc = Document()
    sec = doc.sections[0]
    pw, ph = (8.27, 11.69) if st["paper"].lower() == "a4" else (8.5, 11.0)
    sec.page_width, sec.page_height = Inches(pw), Inches(ph)
    sec.left_margin = sec.right_margin = Inches(st["margin_side"])
    sec.top_margin = sec.bottom_margin = Inches(st["margin_top"])
    text_w = pw - 2 * st["margin_side"]
    doc.styles["Normal"].font.name = st["font"]
    doc.styles["Normal"].font.size = Pt(size)

    def run(p, text, sz=size, bold=False, italic=False, color=None):
        r = p.add_run(text)
        r.font.name = st["font"]
        r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), st["font"])
        r.font.size = Pt(sz); r.bold = bold; r.italic = italic
        if color is not None:
            r.font.color.rgb = color
        return r

    def para(before=0, after=0, align=None):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), 1.0
        if align:
            p.alignment = align
        return p

    def hyperlink(p, text, url, sz):
        rid = doc.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                                 is_external=True)
        h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
        r = run(p, text, sz, color=accent); r.underline = True
        h.append(r._r); p._p.append(h)

    def right_tab(p):
        tabs = OxmlElement("w:tabs"); t = OxmlElement("w:tab")
        t.set(qn("w:val"), "right"); t.set(qn("w:pos"), str(int(text_w * 1440)))
        tabs.append(t); p._p.get_or_add_pPr().append(tabs)

    def rule(p):
        bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", st["accent"])):
            b.set(qn("w:" + k), v)
        bdr.append(b); p._p.get_or_add_pPr().append(bdr)

    def bullet(label, text, sz=size):
        p = doc.add_paragraph(style="List Bullet")
        pf = p.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(1.5), 1.0
        pf.left_indent, pf.first_line_indent = Inches(0.25), Inches(-0.18)
        if label:
            run(p, label + ": ", sz, bold=True)
        run(p, text, sz)

    def contact_line(items, align):
        p = para(after=4, align=align)
        for i, c in enumerate(items or []):
            if i:
                run(p, "  |  ", size - 0.5)
            url = link_for(c)
            if url and not url.startswith("mailto:"):
                hyperlink(p, c, url, size - 0.5)
            else:
                run(p, c, size - 0.5)

    C = WD_ALIGN_PARAGRAPH.CENTER
    if d["type"] == "letter":
        run(para(after=0), d["name"], 16, bold=True, color=accent)
        contact_line(d.get("contact"), None)
        for line in [d.get("date")] + list(d.get("to") or []):
            if line:
                run(para(after=0), str(line))
        run(para(before=10, after=6), d.get("greeting", "Dear Hiring Team,"))
        for t in d.get("paragraphs") or []:
            run(para(after=6), str(t))
        run(para(before=4, after=0), d.get("closing", "Sincerely,"))
        run(para(before=14), d["name"])
    else:
        run(para(align=C), d["name"], 20, bold=True, color=accent)
        if d.get("headline"):
            run(para(after=1, align=C), d["headline"], size + 0.5, bold=True)
        contact_line(d.get("contact"), C)
        for s in d.get("sections") or []:
            p = para(before=5, after=2); rule(p)
            run(p, str(s["title"]).upper(), size + 1, bold=True, color=accent)
            if s.get("text"):
                run(para(after=2), str(s["text"]))
            for x in s.get("items") or []:
                bullet(*as_item(x), sz=size - (0.5 if s.get("compact") else 0))
            for job in s.get("jobs") or []:
                if job.get("note"):
                    run(para(before=5), job["note"], italic=True)
                p = para(before=5); right_tab(p)
                run(p, job.get("employer", ""), size + 0.5, bold=True, color=accent)
                if job.get("location"):
                    run(p, "\t" + job["location"])
                for role in job.get("roles") or []:
                    p = para(before=2, after=2); right_tab(p)
                    run(p, role.get("title", ""), bold=True)
                    if role.get("dates"):
                        run(p, "\t" + role["dates"], bold=True)
                    for b in role.get("bullets") or []:
                        bullet(*as_item(b))
    doc.core_properties.author = d["name"]
    doc.core_properties.title = d["output"]
    doc.save(out)


# ---------------------------------------------------------------- PDF in plain Python
FONT_FILES = {
    # family: [(regular, bold, italic, bold italic) candidates per OS]
    "Arial": [("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
               "/System/Library/Fonts/Supplemental/Arial Italic.ttf", "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"),
              ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf", "C:/Windows/Fonts/arialbi.ttf"),
              ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf")],
    "Calibri": [("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf", "C:/Windows/Fonts/calibrii.ttf", "C:/Windows/Fonts/calibriz.ttf"),
                ("/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibri.ttf", "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibrib.ttf",
                 "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibrii.ttf", "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibriz.ttf")],
    "Georgia": [("/System/Library/Fonts/Supplemental/Georgia.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
                 "/System/Library/Fonts/Supplemental/Georgia Italic.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf"),
                ("C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgiai.ttf", "C:/Windows/Fonts/georgiaz.ttf")],
}


def find_font(family):
    for fam in [family, "Arial"]:
        for files in FONT_FILES.get(fam, []):
            if all(os.path.exists(f) for f in files):
                return fam, files
    return None, None


def latin1(s):
    """Only for the last-resort built-in font, which cannot show characters outside Latin-1."""
    for a, b in {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "•": "-", "…": "...", "→": "->"}.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def build_pdf(d, out):
    from fpdf import FPDF
    st = d["style"]
    size = float(st["size"])
    acc = tuple(int(st["accent"][i:i + 2], 16) for i in (0, 2, 4))
    pdf = FPDF(unit="in", format="A4" if st["paper"].lower() == "a4" else "Letter")
    pdf.set_margins(st["margin_side"], st["margin_top"], st["margin_side"])
    pdf.set_auto_page_break(True, st["margin_top"])
    pdf.set_title(d["output"]); pdf.set_author(d["name"])
    fam, files = find_font(st["font"])
    if fam:
        for style, f in zip(("", "B", "I", "BI"), files):
            pdf.add_font("Body", style, f)
        face, T, dot = "Body", (lambda s: s), "•"
    else:
        print("Note: no TrueType font found; using the PDF built-in Helvetica (accented letters may be lost).")
        face, T, dot = "Helvetica", latin1, "-"
    pdf.add_page()
    LM = st["margin_side"]
    W = pdf.w - 2 * LM

    def lh(sz):
        return sz / 72 * 1.17  # line height in inches, close to Word's single spacing

    def font(sz, style="", color=(0, 0, 0)):
        pdf.set_font(face, style, sz); pdf.set_text_color(*color)

    def gap(pt):
        pdf.set_y(pdf.get_y() + pt / 72)

    def centered(text, sz, style="", color=(0, 0, 0)):
        font(sz, style, color)
        pdf.multi_cell(W, lh(sz), T(text), align="C", new_x="LMARGIN", new_y="NEXT")

    def contact_line(items, center):
        items = [str(c) for c in items or []]
        if not items:
            return
        sz = size - 0.5
        font(sz)
        sep = "  |  "
        widths = [pdf.get_string_width(T(c)) for c in items]
        total = sum(widths) + pdf.get_string_width(sep) * (len(items) - 1)
        if total > W:  # too long for one line: let it wrap, without links
            pdf.multi_cell(W, lh(sz), T(sep.join(items)), align="C" if center else "L", new_x="LMARGIN", new_y="NEXT")
            return
        pdf.set_x(LM + ((W - total) / 2 if center else 0))
        for i, (c, w) in enumerate(zip(items, widths)):
            if i:
                font(sz); pdf.cell(pdf.get_string_width(sep), lh(sz), sep)
            url = link_for(c)
            if url and not url.startswith("mailto:"):
                font(sz, "U", acc); pdf.cell(w, lh(sz), T(c), link=url)
            else:
                font(sz); pdf.cell(w, lh(sz), T(c))
        pdf.ln(lh(sz))

    def left_right(left, right, sz, lstyle, lcolor, rstyle):
        y = pdf.get_y()
        if y + lh(sz) > pdf.h - st["margin_top"]:
            pdf.add_page(); y = pdf.get_y()
        font(sz, rstyle)
        rw = pdf.get_string_width(T(right)) if right else 0
        font(sz, lstyle, lcolor)
        pdf.set_xy(LM, y)
        pdf.multi_cell(W - rw - 0.15, lh(sz), T(left), align="L", new_x="LMARGIN", new_y="NEXT")
        y_after = pdf.get_y()
        if right:
            font(sz, rstyle)
            pdf.set_xy(LM, y); pdf.cell(W, lh(sz), T(right), align="R")
        pdf.set_xy(LM, max(y_after, y + lh(sz)))

    def bullet(label, text, sz=size):
        if pdf.get_y() + lh(sz) > pdf.h - st["margin_top"]:
            pdf.add_page()
        font(sz)
        pdf.set_x(LM + 0.07); pdf.cell(0.18, lh(sz), dot)
        pdf.set_left_margin(LM + 0.25); pdf.set_x(LM + 0.25)
        if label:
            font(sz, "B"); pdf.write(lh(sz), T(label + ": "))
        font(sz); pdf.write(lh(sz), T(text))
        pdf.ln(lh(sz)); pdf.set_left_margin(LM); pdf.set_x(LM)
        gap(1.5)

    def heading(text):
        sz = size + 1
        gap(5)
        if pdf.get_y() + 3 * lh(size) > pdf.h - st["margin_top"]:  # keep a heading with its first lines
            pdf.add_page()
        font(sz, "B", acc)
        pdf.cell(W, lh(sz), T(text.upper()), new_x="LMARGIN", new_y="NEXT")
        y = pdf.get_y() + 0.02
        pdf.set_draw_color(*acc); pdf.set_line_width(0.01); pdf.line(LM, y, LM + W, y)
        pdf.set_y(y + 0.04)

    if d["type"] == "letter":
        font(16, "B", acc); pdf.cell(W, lh(16), T(d["name"]), new_x="LMARGIN", new_y="NEXT")
        contact_line(d.get("contact"), False)
        gap(10)
        font(size)
        for line in [d.get("date")] + list(d.get("to") or []):
            if line:
                pdf.multi_cell(W, lh(size), T(str(line)), new_x="LMARGIN", new_y="NEXT")
        gap(10)
        pdf.multi_cell(W, lh(size), T(d.get("greeting", "Dear Hiring Team,")), new_x="LMARGIN", new_y="NEXT")
        for t in d.get("paragraphs") or []:
            gap(6)
            pdf.multi_cell(W, lh(size), T(str(t)), align="L", new_x="LMARGIN", new_y="NEXT")
        gap(10)
        pdf.multi_cell(W, lh(size), T(d.get("closing", "Sincerely,")), new_x="LMARGIN", new_y="NEXT")
        gap(14)
        pdf.multi_cell(W, lh(size), T(d["name"]), new_x="LMARGIN", new_y="NEXT")
    else:
        centered(d["name"], 20, "B", acc)
        if d.get("headline"):
            centered(d["headline"], size + 0.5, "B")
        gap(1)
        contact_line(d.get("contact"), True)
        for s in d.get("sections") or []:
            heading(str(s["title"]))
            if s.get("text"):
                font(size)
                pdf.multi_cell(W, lh(size), T(str(s["text"])), align="L", new_x="LMARGIN", new_y="NEXT")
                gap(2)
            for x in s.get("items") or []:
                bullet(*as_item(x), sz=size - (0.5 if s.get("compact") else 0))
            for job in s.get("jobs") or []:
                gap(5)
                if job.get("note"):
                    font(size, "I")
                    pdf.multi_cell(W, lh(size), T(job["note"]), new_x="LMARGIN", new_y="NEXT")
                    gap(4)
                left_right(job.get("employer", ""), job.get("location", ""), size + 0.5, "B", acc, "")
                for role in job.get("roles") or []:
                    gap(2)
                    left_right(role.get("title", ""), role.get("dates", ""), size, "B", (0, 0, 0), "B")
                    gap(2)
                    for b in role.get("bullets") or []:
                        bullet(*as_item(b))
    pdf.output(out)


# ---------------------------------------------------------------- PDF from the .docx (optional)
def soffice_path():
    for c in [shutil.which("soffice"), shutil.which("libreoffice"),
              "/Applications/LibreOffice.app/Contents/MacOS/soffice",
              r"C:\Program Files\LibreOffice\program\soffice.exe"]:
        if c and os.path.exists(c):
            return c
    return None


def pdf_from_docx(docx, pdf, how):
    if how == "libreoffice":
        exe = soffice_path()
        if not exe:
            raise SystemExit("LibreOffice not found. Mac: brew install --cask libreoffice. Or drop --pdf-from.")
        outdir = tempfile.mkdtemp()
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", outdir, docx], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.move(os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf"), pdf)
        return
    if platform.system() == "Windows":
        ps = ("$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
              f"$d = $w.Documents.Open('{os.path.abspath(docx)}'); $d.ExportAsFixedFormat('{os.path.abspath(pdf)}', 17); "
              "$d.Close($false); $w.Quit()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
        return
    try:
        from docx2pdf import convert  # Mac: drives Microsoft Word; Word may ask once for file access
    except ImportError:
        raise SystemExit("On a Mac, --pdf-from word needs: pip install docx2pdf (and Microsoft Word).")
    convert(os.path.abspath(docx), os.path.abspath(pdf))


# ---------------------------------------------------------------- layout checks
def check(pdf_path, max_pages):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(pdf_path)
    pages = [p.get_text() for p in doc]
    n = len(pages)
    print(f"Pages: {n} (limit {max_pages})" + ("" if n <= max_pages else "  <-- TOO LONG, shorten it"))
    if n < max_pages and max_pages > 1:
        fill = (doc[-1].get_text("blocks")[-1][3] if doc[-1].get_text("blocks") else 0) / doc[-1].rect.height
        if fill < 0.5:
            print(f"Last page is about {round(fill * 100)}% full.")
    issues = []
    for w in re.findall(r"\b\w+-\n\w+", "".join(pages)):
        issues.append(f"word split at a hyphen across lines: {w!r}")
    for i in range(1, n):
        last = [l for l in pages[i - 1].split("\n") if l.strip()][-1:]
        first = [l for l in pages[i].split("\n") if l.strip()][:1]
        print(f"Page {i} ends: ...{last[0].strip()[-70:] if last else ''}")
        print(f"Page {i + 1} starts: {first[0].strip()[:70] if first else ''}")
        if first and first[0].strip()[:1].islower():
            issues.append(f"page {i + 1} starts in the middle of a sentence (a bullet is split across pages)")
    lines = [l.strip() for l in "\n".join(pages).split("\n")]
    for a, b in zip(lines, lines[1:]):
        if b and 0 < len(b.split()) <= 2 and b.endswith(".") and len(a) > 60:
            issues.append(f"a line with only '{b}' (one or two words hanging at the end of a paragraph)")
    for x in issues:
        print("CHECK:", x)
    if not issues:
        print("No layout problems found.")
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("yaml")
    ap.add_argument("--pdf-from", choices=["word", "libreoffice"], help="make the PDF from the .docx with this app")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "documents"))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    d = load(a.yaml)
    os.makedirs(a.outdir, exist_ok=True)
    base = os.path.join(a.outdir, d["output"])
    build_docx(d, base + ".docx")
    if a.pdf_from:
        pdf_from_docx(base + ".docx", base + ".pdf", a.pdf_from)
    else:
        build_pdf(d, base + ".pdf")
    print(f"Wrote {base}.docx and {base}.pdf")
    n = check(base + ".pdf", d["max_pages"])
    sys.exit(1 if n > d["max_pages"] else 0)


if __name__ == "__main__":
    main()
