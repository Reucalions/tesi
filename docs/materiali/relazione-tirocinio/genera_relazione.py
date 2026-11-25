"""Create the short internship report; preserve all existing report/manual files."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

HERE = Path(__file__).resolve().parent
MATERIALS = HERE.parent
sys.path.insert(0, str(MATERIALS / "report-finale"))
from genera_report import embed_docx_fonts, register_fonts

DATA = json.loads((HERE / "contenuto.json").read_text())
PDF = HERE / "RelazioneFineTirocinio_AlessandroCosta.pdf"
DOCX = PDF.with_suffix(".docx")
W, H = A4
MARGIN = 56
ACCENT = "#008195"
INK = "#193044"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected() -> dict[str, str]:
    paths = list((MATERIALS / "report-finale").rglob("*"))
    paths += [MATERIALS / "relazione.docx", MATERIALS / "relazione-aggiornata-20261029.docx"]
    return {p.relative_to(MATERIALS).as_posix(): sha(p) for p in paths if p.is_file() and "__pycache__" not in p.parts}


def page_chrome(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor(ACCENT))
    canvas.setLineWidth(0.65)
    canvas.line(MARGIN, H - 45, W - MARGIN, H - 45)
    canvas.setFont("ReportBold", 8)
    canvas.setFillColor(colors.HexColor(INK))
    canvas.drawString(MARGIN, H - 35, "POLITECNICO DI BARI")
    canvas.setFont("Report", 8)
    canvas.drawRightString(W - MARGIN, H - 35, DATA["corso"])
    canvas.setFillColor(colors.HexColor("#526577"))
    canvas.drawString(MARGIN, 29, DATA["autore"] + " · Relazione di fine tirocinio")
    canvas.drawRightString(W - MARGIN, 29, str(doc.page))
    canvas.restoreState()


def make_pdf():
    register_fonts()
    body = ParagraphStyle("Body", fontName="Report", fontSize=12, leading=16, textColor=colors.HexColor(INK), alignment=TA_JUSTIFY, spaceAfter=6, allowWidows=0, allowOrphans=0)
    title = ParagraphStyle("Title", fontName="ReportBold", fontSize=22, leading=26, textColor=colors.HexColor(ACCENT), spaceAfter=8)
    subtitle = ParagraphStyle("Subtitle", parent=body, fontSize=12.5, leading=17, alignment=0, spaceAfter=8)
    meta = ParagraphStyle("Meta", parent=body, fontSize=10.5, leading=14, alignment=0, spaceAfter=15)
    heading = ParagraphStyle("Heading", fontName="ReportBold", fontSize=14, leading=19, textColor=colors.HexColor(ACCENT), spaceAfter=11, keepWithNext=True)
    story = [Paragraph(html.escape(DATA["titolo"]), title), Paragraph(html.escape(DATA["sottotitolo"]), subtitle), Paragraph("Autore: " + html.escape(DATA["autore"]), meta)]
    for index, section in enumerate(DATA["sezioni"]):
        if index:
            story.append(PageBreak())
        story.append(Paragraph(html.escape(section["titolo"]), heading))
        for text in section["paragrafi"]:
            story.append(Paragraph(html.escape(text), body))
    doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=60, bottomMargin=51, title=DATA["titolo"], author=DATA["autore"], subject=DATA["sottotitolo"])
    doc.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)


def set_font(run, size=12, bold=False, color=INK):
    run.font.name = "PT Sans"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color.lstrip("#"))
    rf = run._element.get_or_add_rPr().get_or_add_rFonts()
    for name in ("ascii", "hAnsi", "eastAsia", "cs"):
        rf.set(qn("w:" + name), "PT Sans")


def make_docx():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(W / 72)
    section.page_height = Inches(H / 72)
    section.top_margin = Inches(60 / 72)
    section.bottom_margin = Inches(51 / 72)
    section.left_margin = section.right_margin = Inches(MARGIN / 72)
    section.header_distance = Inches(0.3)
    section.footer_distance = Inches(0.3)
    for style in doc.styles:
        if style.type not in (1, 2):
            continue
        style.font.name = "PT Sans"
        rf = style.element.get_or_add_rPr().get_or_add_rFonts()
        for name in ("ascii", "hAnsi", "eastAsia", "cs"):
            rf.set(qn("w:" + name), "PT Sans")
        for name in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            rf.attrib.pop(qn("w:" + name), None)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = Pt(16)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.widow_control = True
    header = section.header.paragraphs[0]
    set_font(header.add_run("POLITECNICO DI BARI  |  " + DATA["corso"]), 8, color="#526577")
    footer = section.footer.paragraphs[0]
    set_font(footer.add_run(DATA["autore"] + " · Relazione di fine tirocinio     "), 8, color="#526577")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = Pt(26)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(DATA["titolo"]), 22, True, ACCENT)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = Pt(17)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(DATA["sottotitolo"]), 12.5)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(15)
    p.paragraph_format.line_spacing = Pt(14)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run("Autore: " + DATA["autore"]), 10.5)
    for index, data in enumerate(DATA["sezioni"]):
        p = doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = bool(index)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(11)
        p.paragraph_format.line_spacing = Pt(19)
        p.paragraph_format.keep_with_next = True
        set_font(p.add_run(data["titolo"]), 14, True, ACCENT)
        for text in data["paragrafi"]:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            set_font(p.add_run(text))
    doc.core_properties.title = DATA["titolo"]
    doc.core_properties.author = DATA["autore"]
    doc.core_properties.subject = DATA["sottotitolo"]
    doc.core_properties.language = "it-IT"
    for name in ("embedTrueTypeFonts", "saveSubsetFonts"):
        doc.settings.element.append(OxmlElement("w:" + name))
    doc.save(DOCX)
    embed_docx_fonts(DOCX)


def main():
    before = protected()
    make_pdf()
    make_docx()
    markdown = ["# " + DATA["titolo"], "", DATA["sottotitolo"], "", "Autore: " + DATA["autore"], ""]
    for section in DATA["sezioni"]:
        markdown += ["## " + section["titolo"], ""]
        for text in section["paragrafi"]:
            markdown += [text, ""]
    (HERE / "relazione.md").write_text("\n".join(markdown))
    pdf = pymupdf.open(PDF)
    assert len(pdf) <= 3, f"Report exceeds limit: {len(pdf)} pages"
    assert len(pdf) == 2, f"Expected two pages, found {len(pdf)}"
    pdftext = "\n".join(page.get_text() for page in pdf)
    normalize = lambda text: re.sub(r"\s+", "", text)
    for section in DATA["sezioni"]:
        for text in section["paragrafi"]:
            assert normalize(text) in normalize(pdftext), text[:60]
    faces = set()
    for index, page in enumerate(pdf, 1):
        page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(HERE / f"pagina-{index}.png")
        for font in page.get_fonts(full=True):
            if "PTSans" in font[3]:
                faces.add(font[3])
                assert len(pdf.extract_font(font[0])[3]) > 0
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    assert span["bbox"][0] >= 25 and span["bbox"][2] <= W - 25
                    assert 15 <= span["bbox"][1] <= span["bbox"][3] <= H - 15
                    assert "PTSans" in span["font"]
    assert faces
    word = Document(DOCX)
    wordtext = "\n".join(p.text for p in word.paragraphs)
    for section in DATA["sezioni"]:
        for text in section["paragrafi"]:
            assert text in wordtext
    with ZipFile(DOCX) as z:
        assert len([p for p in z.namelist() if p.endswith(".odttf")]) == 4
        xml = etree.fromstring(z.read("word/document.xml"))
        assert set(xml.xpath("//w:rFonts/@w:ascii", namespaces={"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})) == {"PT Sans"}
    assert before == protected(), "An existing report/manual file changed"
    words = sum(len(p.split()) for s in DATA["sezioni"] for p in s["paragrafi"])
    verification = {"pdf_pages": len(pdf), "maximum_pages": 3, "body_words": words, "font": "PT Sans", "pdf_fonts_embedded": sorted(faces), "docx_embedded_font_files": 4, "pdf_and_docx_body_match_source": True, "pdf_text_within_page": True, "protected_existing_files_unchanged": len(before), "native_word_pagination_verified": False, "sources": ["docs/archivio/relazione-mockup.md", "docs/fonti-e-scelte.md", "docs/tecnica/demo-scenarios.md"], "files_sha256": {p.name: sha(p) for p in (PDF, DOCX, HERE / "contenuto.json", HERE / "relazione.md")}}
    (HERE / "verifica.json").write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(verification, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
