"""Export the formal HTML report as an editable Word document.

Dependencies: python-docx, beautifulsoup4.
Run after generate_report.py: ./venv/bin/python export_word.py
"""

import argparse
import base64
import re
from io import BytesIO
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.image.image import Image
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor


FONT = "Thonburi"
NARRATIVE = False


def text_of(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True))


def font(run, size=None):
    run.font.name = FONT
    if size:
        run.font.size = Pt(size)
    props = run._element.get_or_add_rPr()
    names = props.find(qn("w:rFonts"))
    for name in ("ascii", "hAnsi", "eastAsia", "cs"):
        names.set(qn(f"w:{name}"), FONT)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "th-TH")
    props.append(lang)


def bookmark_name(anchor):
    return "sec_" + re.sub(r"[^a-zA-Z0-9_]", "_", anchor)


def inline(paragraph, node, bold=False, italic=False, sub=False, sup=False):
    for child in node.children:
        if isinstance(child, NavigableString):
            value = re.sub(r"\s+", " ", str(child))
            if not value.strip() and not paragraph.runs:
                continue
            run = paragraph.add_run(value)
            font(run)
            run.bold, run.italic = True if bold else None, True if italic else None
            run.font.subscript, run.font.superscript = sub, sup
        elif child.name == "br":
            paragraph.add_run().add_break()
        elif child.name == "a":
            link = OxmlElement("w:hyperlink")
            href = child.get("href", "")
            if href.startswith("#"):
                link.set(qn("w:anchor"), bookmark_name(href[1:]))
            else:
                from docx.opc.constants import RELATIONSHIP_TYPE
                rid = paragraph.part.relate_to(href, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
                link.set(qn("r:id"), rid)
            run = OxmlElement("w:r")
            props = OxmlElement("w:rPr")
            color = OxmlElement("w:color")
            color.set(qn("w:val"), "163B5C")
            props.append(color)
            run.append(props)
            text = OxmlElement("w:t")
            text.text = text_of(child)
            run.append(text)
            link.append(run)
            paragraph._p.append(link)
        else:
            inline(paragraph, child, bold or child.name in ("strong", "b"),
                   italic or child.name in ("em", "i"), sub or child.name == "sub", sup or child.name == "sup")


def figure(container, node, max_width=168, max_height=87):
    img = node.find("img")
    data = base64.b64decode(img["src"].split(",", 1)[1])
    image = Image.from_blob(data)
    width = min(max_width, max_height * image.px_width / image.px_height)
    paragraph = container.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(BytesIO(data), width=Mm(width))
    caption = container.add_paragraph(style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = caption.add_run(text_of(node.find("figcaption")))
    font(run, 8 if max_width < 100 else 9)


def render(container, node):
    if isinstance(node, NavigableString):
        return
    tag = node.name
    classes = node.get("class", [])
    if tag in ("h1", "h2", "h3"):
        style = {"h1": "Title", "h2": "Heading 1", "h3": "Heading 2"}[tag]
        paragraph = container.add_paragraph(style=style)
        inline(paragraph, node)
        if tag == "h1":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif tag == "figure":
        figure(container, node, max_height=135 if "montage-figure" in classes else 83 if "validation-figure" in classes else 87)
    elif tag == "table":
        rows = node.find_all("tr")
        count = len(rows[0].find_all(["td", "th"], recursive=False))
        output = container.add_table(rows=0, cols=count)
        output.style = "Table Grid"
        output.alignment = WD_TABLE_ALIGNMENT.CENTER
        output.autofit = False
        fractions = ([.39] + [.61/(count-1)]*(count-1)) if "parameters" in classes else [1/count]*count
        if "parameter-explanation" in classes:
            fractions = [.21, .39] + [.4/(count-2)]*(count-2)
        if count == 4 and "ชื่อแฟ้ม" in text_of(rows[0]):
            fractions = [.12, .43, .24, .21]
        for column, fraction in zip(output.columns, fractions):
            column.width = Mm(168*fraction)
        for index, row in enumerate(rows):
            cells = output.add_row().cells
            no_split = OxmlElement("w:cantSplit")
            output.rows[-1]._tr.get_or_add_trPr().append(no_split)
            if index == 0:
                output.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            for cell, source, fraction in zip(cells, row.find_all(["td", "th"], recursive=False), fractions):
                cell.width = Mm(168*fraction)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.space_after = Pt(3)
                paragraph.paragraph_format.space_before = Pt(3)
                paragraph.paragraph_format.line_spacing = 1.25
                inline(paragraph, source, bold=index == 0)
                for run in paragraph.runs:
                    font(run, 8 if NARRATIVE else 8.5)
                    if "changed" in source.get("class", []):
                        run.bold = True
                if index == 0:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:fill"), "F0ECE1" if NARRATIVE else "EDF1F4")
                    cell._tc.get_or_add_tcPr().append(shade)
                elif "changed" in source.get("class", []):
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:fill"), "FFF2BD")
                    cell._tc.get_or_add_tcPr().append(shade)
        container.add_paragraph().paragraph_format.space_after = Pt(2)
    elif "diagnostic-grid" in classes:
        figures = node.find_all("figure")
        grid = container.add_table(rows=(len(figures)+1)//2, cols=2)
        grid.autofit = False
        for column in grid.columns:
            column.width = Mm(84)
        for i, fig in enumerate(figures):
            cell = grid.cell(i//2, i%2)
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
            figure(cell, fig, max_width=78, max_height=float(node.get("data-image-height", 40)))
            grid.rows[i//2]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    elif tag in ("ol", "ul"):
        for i, item in enumerate(node.find_all("li", recursive=False), 1):
            paragraph = container.add_paragraph()
            paragraph.paragraph_format.left_indent = Mm(5)
            paragraph.paragraph_format.first_line_indent = Mm(-5)
            paragraph.add_run(f"{i}. " if tag == "ol" else "• ")
            inline(paragraph, item)
    elif tag == "pre":
        paragraph = container.add_paragraph()
        paragraph.paragraph_format.line_spacing = 1.15 if "source-code" in classes else 1.2
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(node.get_text())
        run.font.name = "Menlo"
        run.font.size = Pt(7 if "source-code" in classes else 8)
    elif tag == "p" or any(c in classes for c in ("cover-kicker", "cover-bottom", "pipeline", "equation")):
        paragraph = container.add_paragraph()
        inline(paragraph, node)
        if any(c in classes for c in ("cover-kicker", "cover-bottom", "english-title", "pipeline", "equation")):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if "cover-kicker" in classes:
            paragraph.paragraph_format.space_before = Mm(33)
            paragraph.paragraph_format.space_after = Mm(16)
        if "cover-bottom" in classes:
            paragraph.paragraph_format.space_before = Mm(55)
        if "table-caption" in classes:
            paragraph.paragraph_format.keep_with_next = True
        if "note" in classes:
            for run in paragraph.runs:
                font(run, 9)
    else:
        for child in node.children:
            render(container, child)


def main():
    global NARRATIVE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=Path("output/report.html"))
    parser.add_argument("--output", type=Path, default=Path("Term_Project_Report.docx"))
    args = parser.parse_args()
    soup = BeautifulSoup(args.html.read_text(), "html.parser")
    NARRATIVE = "narrative" in soup.body.get("class", [])
    doc = Document()
    layout = doc.sections[0]
    layout.page_width, layout.page_height = Mm(210), Mm(297)
    layout.top_margin, layout.bottom_margin = Mm(18), Mm(19)
    layout.left_margin, layout.right_margin = Mm(22), Mm(20)
    layout.different_first_page_header_footer = True
    for name, size in (("Normal", 10.5), ("Title", 23), ("Heading 1", 15), ("Heading 2", 11.5), ("Caption", 9)):
        style = doc.styles[name]
        style.font.name, style.font.size = FONT, Pt(size)
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
        style.paragraph_format.line_spacing = 1.6
        style.paragraph_format.space_after = Pt(6)
        if name.startswith("Heading"):
            style.font.bold = True
            style.font.color.rgb = RGBColor.from_string("162B40")
            style.paragraph_format.keep_with_next = True
        elif name == "Title":
            style.font.bold = True
    if NARRATIVE:
        layout.left_margin, layout.right_margin = Mm(17), Mm(16)
        heading = doc.styles["Heading 1"]
        heading.font.size = Pt(12)
        heading.font.color.rgb = RGBColor.from_string("111111")
        borders = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("sz", "8"), ("color", "B58A28"), ("space", "5")):
            bottom.set(qn(f"w:{key}"), value)
        borders.append(bottom)
        heading.element.get_or_add_pPr().append(borders)
    footer = layout.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    for index, sheet in enumerate(soup.body.find_all("section", recursive=False)):
        first_paragraph = len(doc.paragraphs)
        bookmark = doc.add_paragraph()
        bookmark.paragraph_format.page_break_before = bool(index)
        bookmark.paragraph_format.space_after = Pt(0)
        bookmark.paragraph_format.line_spacing = Pt(1)
        start = OxmlElement("w:bookmarkStart")
        start.set(qn("w:id"), str(index))
        start.set(qn("w:name"), bookmark_name(sheet["id"]))
        end = OxmlElement("w:bookmarkEnd")
        end.set(qn("w:id"), str(index))
        bookmark._p.extend([start, end])
        for child in sheet.children:
            render(doc, child)
        if "cover" in sheet.get("class", []):
            for paragraph in doc.paragraphs[first_paragraph:]:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.title = "การตรวจหาและนับผลมะนาวจากภาพถ่ายด้วยการประมวลผลภาพดิจิทัลแบบดั้งเดิม"
    doc.core_properties.subject = "รายงานโครงงานการประมวลผลภาพดิจิทัล"
    author = soup.find("meta", attrs={"name": "author"})
    doc.core_properties.author = author.get("content", "") if author else ""
    doc.core_properties.language = "th-TH"
    doc.save(args.output)
    print(f"Created {args.output.resolve()}")


if __name__ == "__main__":
    main()
