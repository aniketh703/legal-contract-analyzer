"""Convert paper/main_springer.tex (+ body.tex, abstract_springer.tex, .bbl) into the Springer Word template.
Hand-made for this paper's LaTeX subset. Build the PDF first with --keep-intermediates (it needs main_springer.bbl).
Usage: python paper/tex2docx.py paper <springer_template.docx> paper/main_springer.docx"""
import copy, re, sys
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt

paper, template, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
body = (paper / "body.tex").read_text(encoding="utf-8")
abstract = (paper / "abstract_springer.tex").read_text(encoding="utf-8")
main = (paper / "main_springer.tex").read_text(encoding="utf-8")
bbl = (paper / "main_springer.bbl").read_text(encoding="utf-8")
disclosure = (paper / "ai_disclosure.tex").read_text(encoding="utf-8").strip()

strip_comments = lambda s: "\n".join(l for l in s.splitlines() if not l.lstrip().startswith("%"))
body, abstract = strip_comments(body), strip_comments(abstract)

# ---------- references: order and numbers as in the PDF (plain style) ----------
bib_items = re.findall(r"\\bibitem\{([^}]+)\}\s*(.*?)(?=\\bibitem|\\end\{thebibliography\})", bbl, re.S)
cite_no = {k: i + 1 for i, (k, _) in enumerate(bib_items)}

# ---------- labels -> numbers ----------
labels, sec, sub, tab, fig = {}, 0, 0, 0, 0
for m in re.finditer(r"\\(section|subsection)\{[^}]*\}|\\begin\{table\}|\\begin\{figure\}|\\label\{([^}]+)\}", body):
    tok = m.group(0)
    if tok.startswith("\\section"): sec, sub, last = sec + 1, 0, ("s", None)
    elif tok.startswith("\\subsection"): sub += 1
    elif tok == "\\begin{table}": tab += 1
    elif tok == "\\begin{figure}": fig += 1
    else:
        lab = m.group(2)
        labels[lab] = (str(tab) if lab.startswith("tab:") else str(fig) if lab.startswith("fig:")
                       else f"{sec}.{sub}" if sub else str(sec))
for i in range(1, 6): pass

MATH = [(r"\rightarrow", "→"), (r"\times", "×"), (r"\sum", "Σ"), (r"\qquad", "    "), (r"\mathrm", ""),
        (r"\,", " "), ("{=}", " = "), ("^{*}", "*"), ("^{-5}", "⁻⁵"), ("_r", "ᵣ"), ("_{r \\in R}", "")]

def math(s):
    for a, b in MATH: s = s.replace(a, b)
    s = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"\1/(\2)", s)
    return s.replace("{", "").replace("}", "").strip()

def clean(s):
    s = re.sub(r"(?<!\\)%.*", "", s)
    s = re.sub(r"~?\\cite\{([^}]+)\}", lambda m: " [" + ", ".join(str(cite_no[k.strip()]) for k in m.group(1).split(",")) + "]", s)
    s = re.sub(r"\\ref\{([^}]+)\}", lambda m: labels[m.group(1)], s)
    s = re.sub(r"\$([^$]+)\$", lambda m: "\x01" + math(m.group(1)) + "\x02", s)
    for a, b in [("``", "“"), ("''", "”"), ("---", "—"), ("--", "–"), ("~", "\u00a0"), ("\\%", "%"), ("\\&", "&"),
                 ("\\ ", " "), ("\\,", "\u2009"), ("\\\\", " "), ("{\\\"u}", "ü"), ("{\\'e}", "é"), ("{\\'c}", "ć"),
                 ("{\\v{s}}", "š"), ("{\\\"a}", "ä"), ("\\url", "")]:
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()

def runs(par, text, base_bold=False, base_italic=False):
    """Add text with \\textbf/\\emph/\\textit/\\em groups and math (\x01..\x02, italic) as formatted runs."""
    pos, stack = 0, []
    tokens = re.split(r"(\\textbf\{|\\emph\{|\\textit\{|\{\\em |\x01|\x02|\{|\})", text)
    bold = italic = 0
    for t in tokens:
        if not t: continue
        if t == "\\textbf{": stack.append("b"); bold += 1
        elif t in ("\\emph{", "\\textit{", "{\\em "): stack.append("i"); italic += 1
        elif t == "{": stack.append("")
        elif t == "}":
            k = stack.pop() if stack else ""
            bold -= k == "b"; italic -= k == "i"
        elif t == "\x01": italic += 1
        elif t == "\x02": italic -= 1
        else:
            r = par.add_run(t.replace("\\", ""))
            r.bold = bool(bold) or base_bold or None
            r.italic = bool(italic) or base_italic or None
    return par

# ---------- start from the template, keep styles and page setup ----------
doc = Document(template)
bodyel = doc.element.body
for el in list(bodyel):
    if el.tag != qn("w:sectPr"): bodyel.remove(el)

def para(style, text="", **kw):
    p = doc.add_paragraph(style=style)
    if text: runs(p, text, **kw)
    return p

title = re.search(r"\\title\{(.*?)\}\s*\\titlerunning", main, re.S).group(1)
para("papertitle", clean(title))
a = para("author"); a.add_run("Vustepalle Aniketh"); s = a.add_run("1"); s.font.superscript = True
a.add_run(" and Mansi A. Radke"); s = a.add_run("2"); s.font.superscript = True
for i, line in enumerate(["Department of Electronics and Communication Engineering, Visvesvaraya National Institute of Technology, Nagpur, India",
                          "anikethvustepalle03@gmail.com",
                          "Project Supervisor, Department of Computer Science and Engineering, Visvesvaraya National Institute of Technology, Nagpur, India"]):
    p = para("address")
    if i != 1:
        s = p.add_run("1 " if i == 0 else "2 "); s.font.superscript = True
    p.add_run(line)
p = para("abstract"); r = p.add_run("Abstract. "); r.bold = True; runs(p, clean(abstract))
kw = re.search(r"\\keywords\{(.*?)\}", main, re.S).group(1)
p = para("keywords"); r = p.add_run("Keywords: "); r.bold = True; p.add_run(clean(kw) + ".")

# ---------- tables ----------
def border(cell, sides, sz):
    tcPr = cell._tc.get_or_add_tcPr(); b = tcPr.find(qn("w:tcBorders"))
    if b is None: b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for side in sides:
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), "000000")
        b.append(e)

def add_table(src):
    cap = re.search(r"\\caption\{(.*?)\}\s*\\label", src, re.S).group(1)
    lab = re.search(r"\\label\{([^}]+)\}", src).group(1)
    p = para("tablecaption"); r = p.add_run(f"Table {labels[lab]}. "); r.bold = True; runs(p, clean(cap))
    p.paragraph_format.keep_with_next = True
    tab = re.search(r"\\begin\{tabular\}\{(?:[^{}]|\{[^{}]*\})*\}(.*?)\\end\{tabular\}", src, re.S).group(1)
    note = re.search(r"\\multicolumn\{\d+\}\{[^}]*\}\{(.*?)\}\s*\\\\?\s*$", tab.strip(), re.S)
    tab = re.sub(r"\\multicolumn.*", "", tab, flags=re.S)
    rows, mid_after = [], None
    for chunk in re.split(r"\\\\", tab):
        if "\\midrule" in chunk and rows: mid_after = len(rows)
        chunk = re.sub(r"\\(toprule|midrule|bottomrule)", "", chunk).strip()
        if chunk: rows.append([clean(c) for c in chunk.split("&")])
    if mid_after is None: mid_after = 1
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.paragraphs[0].style = doc.styles["Normal"]
            pf = c.paragraphs[0].paragraph_format; pf.first_line_indent = Cm(0); pf.space_after = Pt(0)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            runs(c.paragraphs[0], val)
            for r in c.paragraphs[0].runs: r.font.size = Pt(9)
            if i == 0: border(c, ["top"], 8)
            if i == mid_after - 1: border(c, ["bottom"], 4)
            if i == len(rows) - 1: border(c, ["bottom"], 8)
    ncol = len(rows[0]); first_w = 5.0 if ncol <= 4 else 3.6; rest = (12.2 - first_w) / (ncol - 1)
    t.autofit = False
    for i, row in enumerate(t.rows):
        for j, c in enumerate(row.cells):
            c.width = Cm(first_w if j == 0 else rest)
            if i < len(rows) - 1: c.paragraphs[0].paragraph_format.keep_with_next = True
    if note:
        p = para("Normal"); runs(p, clean(re.sub(r"\\footnotesize", "", note.group(1))))
        for r in p.runs: r.font.size = Pt(8)
    para("Normal")

# ---------- figure: render the TikZ diagram from the compiled PDF ----------
def add_figure(src):
    pdf = pymupdf.open(paper / "main_springer.pdf")
    for pg in pdf:
        top, bot = pg.search_for("Input: Contract"), pg.search_for("Output: risk report")
        if top and bot:
            clip = pymupdf.Rect(top[0].x0 - 40, top[0].y0 - 6, top[0].x1 + 40, bot[0].y1 + 6)
            clip.x0, clip.x1 = pg.rect.x0 + 60, pg.rect.x1 - 60
            png = Path(out).with_suffix(".fig1.png"); pg.get_pixmap(dpi=300, clip=clip).save(str(png)); break
    p = para("image"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(png), width=Cm(11.5))
    cap = re.search(r"\\caption\{(.*?)\}\s*\\label", src, re.S).group(1)
    p = para("figurecaption"); r = p.add_run("Fig. 1. "); r.bold = True; runs(p, clean(cap))

# Word equation (OMML) for RRF(d) = sum_{r in R} 1/(k + rank_r(d)),  k = 60
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
def rrf_omml():
    from lxml import etree
    r = lambda t, sty="i": f'<m:r><m:rPr><m:sty m:val="{sty}"/></m:rPr><m:t xml:space="preserve">{t}</m:t></m:r>'
    sub = lambda base, s: f'<m:sSub><m:e>{base}</m:e><m:sub>{s}</m:sub></m:sSub>'
    xml = (f'<m:oMath xmlns:m="{M}">' + r("RRF", "p") + r("(d) = ")
           + '<m:nary><m:naryPr><m:chr m:val="\u2211"/><m:limLoc m:val="undOvr"/><m:supHide m:val="1"/></m:naryPr>'
           + f'<m:sub>{r("r")}{r("∈")}{r("R")}</m:sub><m:sup/><m:e>'
           + f'<m:f><m:num>{r("1", "p")}</m:num><m:den>{r("k + ")}{sub(r("rank", "p"), r("r"))}{r("(d)")}</m:den></m:f>'
           + '</m:e></m:nary>' + r(",    k = 60", "p") + '</m:oMath>')
    return etree.fromstring(xml)

# ---------- body ----------
blocks = re.split(r"(\\begin\{(?:table|figure|equation|enumerate)\}.*?\\end\{(?:table|figure|equation|enumerate)\})", body, flags=re.S)
first = True
for blk in blocks:
    if blk.startswith("\\begin{table}"): add_table(blk); first = True; continue
    if blk.startswith("\\begin{figure}"): add_figure(blk); first = True; continue
    if blk.startswith("\\begin{equation}"):
        eq = re.search(r"\\begin\{equation\}(.*?)\\label", blk, re.S).group(1)
        p = para("equation"); p.add_run("\t"); p._p.append(rrf_omml()); p.add_run("\t(1)")
        first = False; continue
    if blk.startswith("\\begin{enumerate}"):
        for k, item in enumerate(re.findall(r"\\item\s*(.*?)(?=\\item|\\end\{enumerate\})", blk, re.S), 1):
            p = para("numitem"); runs(p, clean(item))
        first = False; continue
    for chunk in re.split(r"\n\s*\n", blk):
        chunk = re.sub(r"\\label\{[^}]+\}", "", chunk).strip()
        if not chunk: continue
        m = re.match(r"\\(section|subsection)\{(.*?)\}\s*(.*)", chunk, re.S)
        if m:
            para("heading1" if m.group(1) == "section" else "heading2", clean(m.group(2)))
            first = True; chunk = m.group(3).strip()
            if not chunk: continue
        if chunk.startswith("\\noindent") or "\\end{" in chunk: chunk = chunk.replace("\\noindent", "")
        para("p1a" if first else "Normal", clean(chunk)); first = False

# ---------- back matter ----------
p = para("p1a"); r = p.add_run("Acknowledgments. "); r.bold = True
p.add_run("The authors thank the Department of Electronics and Communication Engineering, Visvesvaraya National "
          "Institute of Technology, Nagpur, for its support of this work. " + clean(disclosure))
p = para("p1a"); r = p.add_run("Disclosure of Interests. "); r.bold = True
p.add_run("The authors have no competing interests to declare that are relevant to the content of this article.")
para("heading1", "References")
for i, (key, txt) in enumerate(bib_items, 1):
    txt = re.sub(r"\\newblock\s*", "", txt)
    p = para("referenceitem"); runs(p, clean(txt))

doc.core_properties.title = clean(title); doc.core_properties.author = "Vustepalle Aniketh; Mansi A. Radke"
doc.save(out)
print("saved", out, "| sections", sec, "| tables", tab, "| refs", len(bib_items))
