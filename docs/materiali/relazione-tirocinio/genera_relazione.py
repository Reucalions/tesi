"""Build the internship report: separate cover and three pages through the mockup."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree
from reportlab.graphics import renderPDF
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
    Spacer, Table, TableStyle,
)

HERE = Path(__file__).resolve().parent
MATERIALS = HERE.parent
ROOT = MATERIALS.parents[1]
sys.path.insert(0, str(MATERIALS / "report-finale"))
from genera_report import Diagram, embed_docx_fonts, register_fonts
from fonti import source_path

DATA = json.loads((HERE / "contenuto.json").read_text())
PDF = HERE / "RelazioneFineTirocinio_AlessandroCosta.pdf"
DOCX = PDF.with_suffix(".docx")
W, H = A4
MARGIN = 56
TEXT_WIDTH = W - 2 * MARGIN
ACCENT, INK, MUTED, LIGHT = "#008195", "#193044", "#526577", "#EAF4F5"
BODY_SIZE, LEADING = 12, 16
FIGURE = "architettura-tirocinio"
LOGO = MATERIALS / "assets/logo-poliba.png"
MOCK_SUMMARY = "output/demo-matrix-20260916T074247Z-80665fa1/summary.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected():
    paths = list((MATERIALS / "report-finale").rglob("*"))
    paths += [MATERIALS / name for name in (
        "relazione.docx", "relazione-aggiornata-20261029.docx", "presentazione.pptx",
    )]
    return {
        p.relative_to(MATERIALS).as_posix(): sha(p)
        for p in paths if p.is_file() and "__pycache__" not in p.parts
    }


def architecture():
    """A vector diagram; never writes to the final academic report directory."""
    d = Diagram(330)
    d.box(20, 5, 200, 48, "Ingresso controllato", title_size=20)
    d.box(260, 5, 680, 48, "CAMEL: coordinamento dei quattro ruoli · Ollama: modello locale", title_size=20)
    agents = [
        (20, "TelemetryAgent", "Organizza le evidenze"),
        (260, "VulnerabilityAgent", "Cerca vulnerabilità"),
        (500, "CountermeasureAgent", "Propone le alternative"),
        (740, "StrategicAgent", "Valuta e seleziona"),
    ]
    for x, title, subtitle in agents:
        d.box(x, 88, 200, 65, title, subtitle, title_size=18)
    d.arrow([(120, 53), (120, 88)])
    for x in (220, 460, 700):
        d.arrow([(x, 121), (x + 40, 121)])
    d.arrow([(220, 101), (237, 101), (237, 73), (600, 73), (600, 88)])
    d.label(415, 67, "Evidenze disponibili alle proposte", size=17)
    d.box(260, 190, 200, 50, "Lookup CTI", "simulato", title_size=20)
    d.box(740, 190, 200, 50, "Grafo e ranking", "Validazione simulata", title_size=20)
    d.arrow([(360, 153), (360, 190)])
    d.arrow([(840, 153), (840, 190)])
    d.box(20, 272, 920, 53, "Artefatti validati · Pydantic", "Evidenze | rapporto CTI | candidate | decisione e provenienza locale", title_size=21)
    for x, start in ((120, 153), (360, 240), (600, 153), (840, 240)):
        d.arrow([(x, start), (x, 272)])
    path = HERE / (FIGURE + ".pdf")
    renderPDF.drawToFile(d.drawing, str(path))
    with pymupdf.open(path) as figure:
        figure[0].get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).save(HERE / (FIGURE + ".png"))
    return d.drawing


def page_chrome(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor(ACCENT))
    canvas.setLineWidth(0.65)
    canvas.line(MARGIN, H - 45, W - MARGIN, H - 45)
    canvas.setFont("ReportBold", 8)
    canvas.setFillColor(colors.HexColor(INK))
    canvas.drawString(MARGIN, H - 35, "POLITECNICO DI BARI")
    canvas.setFont("Report", 8)
    canvas.drawRightString(W - MARGIN, H - 35, DATA["corso"])
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.drawString(MARGIN, 29, DATA["autore"] + " · Relazione finale di tirocinio interno")
    canvas.drawRightString(W - MARGIN, 29, str(doc.page))
    canvas.restoreState()


def styles():
    body = ParagraphStyle("Body", fontName="Report", fontSize=BODY_SIZE, leading=LEADING,
                          textColor=colors.HexColor(INK), alignment=TA_JUSTIFY, spaceAfter=8,
                          allowWidows=0, allowOrphans=0)
    return {
        "body": body,
        "title": ParagraphStyle("Title", parent=body, fontName="ReportBold", fontSize=22,
                                leading=27, alignment=0, textColor=colors.HexColor(ACCENT), spaceAfter=7),
        "subtitle": ParagraphStyle("Subtitle", parent=body, fontSize=12, leading=16,
                                   alignment=0, spaceAfter=11),
        "meta": ParagraphStyle("Meta", parent=body, fontSize=10.5, leading=13, alignment=0, spaceAfter=0),
        "heading": ParagraphStyle("Heading", parent=body, fontName="ReportBold", fontSize=14,
                                  leading=19, textColor=colors.HexColor(ACCENT), alignment=0,
                                  spaceAfter=10, keepWithNext=True),
        "subheading": ParagraphStyle("Subheading", parent=body, fontName="ReportBold", fontSize=12,
                                     textColor=colors.HexColor(ACCENT), alignment=0,
                                     spaceBefore=2, spaceAfter=5, keepWithNext=True),
        "caption": ParagraphStyle("Caption", parent=body, fontSize=9.5, leading=12,
                                  textColor=colors.HexColor(MUTED), alignment=0, spaceAfter=9),
        "cell": ParagraphStyle("Cell", parent=body, fontSize=10.5, leading=13, alignment=0, spaceAfter=0),
    }


def cover_pdf():
    def centered(name, size, leading, bold=False, color=INK):
        return ParagraphStyle(name, fontName="ReportBold" if bold else "Report",
                              fontSize=size, leading=leading, alignment=TA_CENTER,
                              textColor=colors.HexColor(color))
    logo_image = pymupdf.Pixmap(str(LOGO))
    logo = Image(str(LOGO), width=340, height=340 * logo_image.height / logo_image.width)
    logo.hAlign = "CENTER"
    story = [Spacer(1, 30), logo, Spacer(1, 45),
             Paragraph("TIROCINIO INTERNO", centered("CoverKind", 11, 15, color=MUTED)),
             Spacer(1, 14),
             Paragraph("Relazione finale<br/>di tirocinio interno", centered("CoverTitle", 28, 34, True, ACCENT)),
             Spacer(1, 16),
             Paragraph(html.escape(DATA["sottotitolo"]), centered("CoverSubtitle", 14, 20)),
             Spacer(1, 36)]
    for item in DATA["intestazione"]:
        if len(item["righe"]) > 1:
            story += [Paragraph(html.escape(item["etichetta"]) + ":", centered("CoverMetaLabel", 10, 14, color=MUTED)),
                      Paragraph("<br/>".join(map(html.escape, item["righe"])), centered("CoverHost", 12, 17)),
                      Spacer(1, 17)]
        else:
            story += [Paragraph("<b>" + html.escape(item["etichetta"]) + ":</b> " + html.escape(item["righe"][0]), centered("CoverMeta", 12, 18)),
                      Spacer(1, 12)]
    return story


def make_pdf(drawing):
    s = styles()
    story = cover_pdf()
    previous_page = 1
    for index, section in enumerate(DATA["sezioni"]):
        if section["pagina"] != previous_page:
            story.append(PageBreak())
        elif index:
            story.append(Spacer(1, 7))
        previous_page = section["pagina"]
        story.append(Paragraph(html.escape(section["titolo"]), s["heading"]))
        for block in section["blocchi"]:
            kind = block["tipo"]
            if kind == "paragrafo":
                story.append(Paragraph(html.escape(block["testo"]), s["body"]))
            elif kind == "sottotitolo":
                story.append(Paragraph(html.escape(block["testo"]), s["subheading"]))
            elif kind == "figura":
                scale = TEXT_WIDTH / drawing.width
                figure = drawing.expandUserNodes()
                figure.scale(scale, scale)
                figure.width, figure.height = TEXT_WIDTH, drawing.height * scale
                story.append(KeepTogether([figure, Spacer(1, 5),
                             Paragraph(html.escape(block["didascalia"]), s["caption"])]))
            elif kind == "tabella":
                rows = [[Paragraph("<b>" + html.escape(t) + "</b>", s["cell"]) for t in block["colonne"]]]
                rows += [[Paragraph(html.escape(t), s["cell"]) for t in row] for row in block["righe"]]
                table = Table(rows, colWidths=[TEXT_WIDTH * width for width in block["larghezze"]], hAlign="LEFT")
                table.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(LIGHT)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7F8")]),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor(ACCENT)),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#CAD9DE")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                story.append(KeepTogether([table, Spacer(1, 5),
                             Paragraph(html.escape(block["didascalia"]), s["caption"])]))
            else:
                raise ValueError("Unknown report block: " + kind)
    doc = BaseDocTemplate(str(PDF), pagesize=A4, title=DATA["titolo"],
                           author=DATA["autore"], subject=DATA["sottotitolo"])
    frame = Frame(MARGIN, 51, TEXT_WIDTH, H - 59 - 51, id="body",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id="report", frames=[frame], onPage=page_chrome))
    doc.build(story)


def set_font(run, size=BODY_SIZE, bold=False, color=INK):
    run.font.name = "PT Sans"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color.lstrip("#"))
    rf = run._element.get_or_add_rPr().get_or_add_rFonts()
    for name in ("ascii", "hAnsi", "eastAsia", "cs"):
        rf.set(qn("w:" + name), "PT Sans")


def word_paragraph(container, text, size=BODY_SIZE, leading=LEADING, after=8, bold=False,
                   color=INK, keep=False, justify=False):
    p = container.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = Pt(leading)
    p.paragraph_format.keep_with_next = keep
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_font(p.add_run(text), size, bold, color)
    return p


def format_cell(cell, text, size=10.5, bold=False, fill=None):
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = Pt(13)
    set_font(p.add_run(text), size, bold)
    if fill:
        shade = OxmlElement("w:shd")
        shade.set(qn("w:fill"), fill.lstrip("#"))
        cell._tc.get_or_add_tcPr().append(shade)


def make_docx():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(W / 72), Inches(H / 72)
    section.top_margin, section.bottom_margin = Inches(59 / 72), Inches(51 / 72)
    section.left_margin = section.right_margin = Inches(MARGIN / 72)
    section.header_distance = section.footer_distance = Inches(0.3)
    section.different_first_page_header_footer = True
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
    normal.font.size = Pt(BODY_SIZE)
    normal.paragraph_format.line_spacing = Pt(LEADING)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.widow_control = True
    set_font(section.header.paragraphs[0].add_run("POLITECNICO DI BARI  |  " + DATA["corso"]), 8, color=MUTED)
    footer = section.footer.paragraphs[0]
    set_font(footer.add_run(DATA["autore"] + " · Relazione finale di tirocinio interno     "), 8, color=MUTED)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    p.paragraph_format.space_after = Pt(45)
    p.paragraph_format.line_spacing = 1
    logo = p.add_run().add_picture(str(LOGO), width=Inches(340 / 72))
    logo._inline.docPr.set("descr", "Logo ufficiale del Politecnico di Bari")
    for text, size, leading, after, bold, color in (
        ("TIROCINIO INTERNO", 11, 15, 14, False, MUTED),
        ("Relazione finale\ndi tirocinio interno", 28, 34, 16, True, ACCENT),
        (DATA["sottotitolo"], 14, 20, 36, False, INK),
    ):
        p = word_paragraph(doc, text, size, leading, after, bold, color)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for item in DATA["intestazione"]:
        if len(item["righe"]) > 1:
            p = word_paragraph(doc, item["etichetta"] + ":", 10, 14, 0, color=MUTED)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p = word_paragraph(doc, "\n".join(item["righe"]), 12, 17, 17)
        else:
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = Pt(18)
            p.paragraph_format.space_after = Pt(12)
            set_font(p.add_run(item["etichetta"] + ": "), bold=True)
            set_font(p.add_run(item["righe"][0]))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    previous_page = 1
    for index, data in enumerate(DATA["sezioni"]):
        p = word_paragraph(doc, data["titolo"], 14, 19, 10, True, ACCENT, keep=True)
        p.paragraph_format.page_break_before = data["pagina"] != previous_page
        if data["pagina"] == previous_page:
            p.paragraph_format.space_before = Pt(7)
        previous_page = data["pagina"]
        for block in data["blocchi"]:
            kind = block["tipo"]
            if kind == "paragrafo":
                word_paragraph(doc, block["testo"], justify=True)
            elif kind == "sottotitolo":
                word_paragraph(doc, block["testo"], 12, 16, 5, True, ACCENT, keep=True)
            elif kind == "figura":
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(5)
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.line_spacing = 1
                inline = p.add_run().add_picture(str(HERE / (block["nome"] + ".png")), width=Inches(TEXT_WIDTH / 72))
                inline._inline.docPr.set("descr", "Architettura del mockup: quattro agenti CAMEL, strumenti simulati e artefatti validati.")
                word_paragraph(doc, block["didascalia"], 9.5, 12, 9, color=MUTED)
            elif kind == "tabella":
                table = doc.add_table(rows=1, cols=len(block["colonne"]))
                table.alignment = WD_TABLE_ALIGNMENT.LEFT
                table.autofit = False
                for i, width in enumerate(block["larghezze"]):
                    table.columns[i].width = Inches(TEXT_WIDTH * width / 72)
                for cell, text in zip(table.rows[0].cells, block["colonne"]):
                    format_cell(cell, text, bold=True, fill=LIGHT)
                for i, values in enumerate(block["righe"]):
                    row = table.add_row()
                    for cell, text in zip(row.cells, values):
                        format_cell(cell, text, fill="#F4F7F8" if i % 2 else None)
                    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                for row in table.rows:
                    for i, cell in enumerate(row.cells):
                        cell.width = Inches(TEXT_WIDTH * block["larghezze"][i] / 72)
                        cell.paragraphs[0].paragraph_format.space_after = Pt(7)
                        cell.paragraphs[0].paragraph_format.space_before = Pt(5)
                        cell.paragraphs[0].paragraph_format.keep_with_next = True
                word_paragraph(doc, block["didascalia"], 9.5, 12, 9, color=MUTED)
    doc.core_properties.title = DATA["titolo"]
    doc.core_properties.author = DATA["autore"]
    doc.core_properties.subject = DATA["sottotitolo"]
    doc.core_properties.language = "it-IT"
    for name in ("embedTrueTypeFonts", "saveSubsetFonts"):
        doc.settings.element.append(OxmlElement("w:" + name))
    doc.save(DOCX)
    embed_docx_fonts(DOCX)


def expected_strings(section=None):
    if section is None:
        yield DATA["titolo"]
        yield DATA["sottotitolo"]
        for item in DATA["intestazione"]:
            yield item["etichetta"] + ":"
            yield from item["righe"]
        for item in DATA["sezioni"]:
            yield from expected_strings(item)
        return
    yield section["titolo"]
    for block in section["blocchi"]:
        if block["tipo"] in ("paragrafo", "sottotitolo"):
            yield block["testo"]
        else:
            yield block["didascalia"]
            if block["tipo"] == "tabella":
                yield from block["colonne"]
                for row in block["righe"]:
                    yield from row


def check_experimental_evidence():
    path = source_path(MOCK_SUMMARY)
    data = json.loads(path.read_text())
    assert data["state"] == "passed"
    assert data["planned_runs"] == data["finished_runs"] == data["verified_runs"] == 8
    expected = {
        "demo_01_nominal": ("selected", "upgrade"),
        "demo_02_no_maintenance": ("selected", "monitor"),
        "demo_03_all_actions_prohibited": ("no_valid_strategy", None),
        "demo_04_unsupported_lookup": ("insufficient_evidence", None),
    }
    counts = dict.fromkeys(expected, 0)
    for run in data["runs"]:
        audit = run["audit"]
        assert run["verified"] and audit["passed"] and all(audit["checks"].values())
        assert (audit["decision_status"], audit["selected_action"]) == expected[run["scenario"]]
        counts[run["scenario"]] += 1
        if run["scenario"] == "demo_02_no_maintenance":
            checks = audit["validation_attempts"]
            assert checks[0]["valid"] is False
            assert "maintenance_window" in checks[0]["missing_requirements"]
            assert checks[1]["valid"] is True and audit["fallback_observed"]
    assert set(counts.values()) == {2}
    return {"source": MOCK_SUMMARY, "sha256": sha(path), "verified_runs": 8,
            "scenarios": 4, "repetitions_per_scenario": 2, "reported_agent_outcomes_match": True}


def verify(before, preview_dir=None):
    normalize = lambda text: re.sub(r"\s+", "", text)
    pdf = pymupdf.open(PDF)
    assert len(pdf) == 4, f"Expected a cover and three body pages, found {len(pdf)} pages"
    pdftext = "\n".join(page.get_text() for page in pdf)
    for text in expected_strings():
        assert normalize(text) in normalize(pdftext), "Missing PDF content: " + text[:65]
    faces, per_page = set(), []
    cover_text = pdf[0].get_text()
    for text in (DATA["titolo"], DATA["sottotitolo"]):
        assert normalize(text) in normalize(cover_text)
    for item in DATA["intestazione"]:
        for text in [item["etichetta"] + ":", *item["righe"]]:
            assert normalize(text) in normalize(cover_text)
    assert len(pdf[0].get_images(full=True)) == 1, "Cover must include the university logo"
    assert all(section["titolo"] not in cover_text for section in DATA["sezioni"])
    for index, page in enumerate(pdf, 1):
        page_text = page.get_text()
        for section in DATA["sezioni"]:
            if section["pagina"] == index:
                for text in expected_strings(section):
                    assert normalize(text) in normalize(page_text), f"Wrong page {index}: " + text[:65]
        spans = [span for block in page.get_text("dict")["blocks"]
                 for line in block.get("lines", []) for span in line["spans"]]
        for font in page.get_fonts(full=True):
            if "PTSans" in font[3]:
                faces.add(font[3])
                assert len(pdf.extract_font(font[0])[3]) > 0
        for span in spans:
            x0, y0, x1, y1 = span["bbox"]
            assert 25 <= x0 <= x1 <= W - 25, span
            assert 15 <= y0 <= y1 <= H - 15, span
            assert "PTSans" in span["font"], span
            assert "\ufffd" not in span["text"] and "\x00" not in span["text"]
        body_spans = [span for span in spans if 50 < span["bbox"][1] and span["bbox"][3] < H - 50]
        per_page.append({"page": index, "text_bottom_pt": round(max(s["bbox"][3] for s in body_spans), 2),
                         "body_words": len(page_text.split())})
        if preview_dir:
            preview_dir.mkdir(parents=True, exist_ok=True)
            page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False).save(preview_dir / f"pagina-{index}.png")
    assert faces
    with ZipFile(DOCX) as z:
        assert len([p for p in z.namelist() if p.endswith(".odttf")]) == 4
        xml = etree.fromstring(z.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        wordtext = "\n".join(xml.xpath("//w:t/text()", namespaces=ns))
        for text in expected_strings():
            assert normalize(text) in normalize(wordtext), "Missing Word content: " + text[:65]
        assert set(xml.xpath("//w:rFonts/@w:ascii", namespaces=ns)) == {"PT Sans"}
        assert len(xml.xpath("//w:pageBreakBefore[not(@w:val='0' or @w:val='false')]", namespaces=ns)) == 3
        assert len(xml.xpath("//*[local-name()='inline']")) == 2
        assert len(xml.xpath("//w:titlePg", namespaces=ns)) == 1
    assert before == protected(), "An existing final report/manual file changed"
    evidence = check_experimental_evidence()
    verification = {
        "pdf_pages": len(pdf), "maximum_pages": 4, "font": "PT Sans", "body_font_size": BODY_SIZE,
        "separate_cover": True, "cover_pages": 1, "body_pages": 3, "maximum_body_pages": 3,
        "university_logo": str(LOGO.relative_to(ROOT)), "university_logo_sha256": sha(LOGO),
        "body_words": sum(len(b["testo"].split()) for s in DATA["sezioni"] for b in s["blocchi"] if b["tipo"] == "paragrafo"),
        "architecture_figures": 1, "result_tables": 1, "page_layout": per_page,
        "pdf_fonts_embedded": sorted(faces), "docx_embedded_font_files": 4,
        "pdf_and_docx_content_match_source": True, "all_sections_on_assigned_pdf_pages": True,
        "pdf_text_within_page": True, "protected_existing_files_unchanged": len(before),
        "native_word_pagination_verified": False, "docx_explicit_page_breaks": 3,
        "scope": "Tirocinio interno concluso con la realizzazione e la verifica del mockup; servizi esterni simulati.",
        "experimental_evidence": evidence,
        "implementation_sources": [
            "thesis_agents/fixtures.py", "thesis_agents/orchestration/artifacts.py",
            "thesis_agents/orchestration/workforce.py", "thesis_agents/tools/vulnerability_mock.py",
            "thesis_agents/tools/ranking_mock.py", "thesis_agents/tools/semantic_mock.py",
            "thesis_agents/tools/provenance_mock.py",
        ],
        "files_sha256": {p.name: sha(p) for p in (
            PDF, DOCX, HERE / "contenuto.json", Path(__file__), HERE / "requirements.txt",
            HERE / (FIGURE + ".pdf"), HERE / (FIGURE + ".png"),
        )},
    }
    (HERE / "verifica.json").write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(verification, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-dir", type=Path, help="Optional directory for page previews; no previews are kept beside the report by default.")
    args = parser.parse_args()
    before = protected()
    register_fonts()
    drawing = architecture()
    make_pdf(drawing)
    make_docx()
    verify(before, args.preview_dir)


if __name__ == "__main__":
    main()
