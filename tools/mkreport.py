"""Невелика бібліотека для збирання звітів (DOCX) з реальних артефактів запуску."""
import os
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"


def new_doc():
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
    st = d.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.line_spacing = 1.15
    st.paragraph_format.space_after = Pt(6)
    for name, size in (("Heading 1", 16), ("Heading 2", 14)):
        h = d.styles[name]
        h.font.name = FONT
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = RGBColor(0, 0, 0)
        h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
        h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.keep_with_next = True
    return d


def title_page(d, lab_no, topic, discipline="DevOps та основи Cloud-застосунків"):
    def line(text, size=14, bold=False, after=6, align=WD_ALIGN_PARAGRAPH.CENTER):
        p = d.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        return p
    line("МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ", 14, True, 0)
    line("ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ", 14, True, 120)
    line(f"ПРАКТИЧНИЙ ПРОЄКТ № {lab_no}", 18, True, 6)
    line(f"з дисципліни «{discipline}»", 14, False, 6)
    line(f"Тема: {topic}", 14, False, 150)
    line("Виконав: студент групи ІТШІ-24-3", 14, False, 0, WD_ALIGN_PARAGRAPH.RIGHT)
    line("Шевченко Ярослав", 14, False, 12, WD_ALIGN_PARAGRAPH.RIGHT)
    line("Перевірив: Бібічков І. Є.", 14, False, 120, WD_ALIGN_PARAGRAPH.RIGHT)
    line("Харків 2026", 14, False, 0)
    d.add_page_break()


def h1(d, t):
    d.add_heading(t, level=1)


def h2(d, t):
    d.add_heading(t, level=2)


def para(d, t, bold=False, italic=False):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(t)
    r.bold, r.italic = bold, italic
    return p


def bullets(d, items):
    for it in items:
        p = d.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run(it)


def _shade(p, fill="F2F2F2"):
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def code(d, text, size=8.5, fill="F2F2F2"):
    """Моноширинний блок (лістинг або вивід терміналу)."""
    text = text.replace("\t", "    ").rstrip("\n")
    p = d.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Cm(0)
    _shade(p, fill)
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        r = p.add_run(ln)
        r.font.name = "Consolas"
        r.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(size)
        if i < len(lines) - 1:
            r.add_break()


def file_listing(d, path, caption=None, lang=None):
    h = caption or os.path.basename(path)
    p = d.add_paragraph()
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(h)
    r.bold = True
    r.font.size = Pt(12)
    with open(path, encoding="utf-8") as f:
        code(d, f.read())


def terminal(d, path, caption=None):
    if caption:
        p = d.add_paragraph()
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption)
        r.italic = True
        r.font.size = Pt(12)
    with open(path, encoding="utf-8") as f:
        lines = [l.rstrip() for l in f.read().split("\n")]
    out = []
    for l in lines:
        if not l and (not out or not out[-1]):
            continue  # без подвійних порожніх рядків
        out.append(l)
    code(d, "\n".join(out), fill="EEF3F8")


def figure(d, path, caption, width_cm=15.5):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    c = d.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(caption)
    r.font.size = Pt(12)
    r.italic = True


def pagenum(d):
    sec = d.sections[0]
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        if tag:
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), tag)
            r._r.append(f)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = txt
            r._r.append(it)
