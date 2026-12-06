# -*- coding: utf-8 -*-
"""Build the Korean technical document for the 3D Memory Museum submission."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image

BASE = Path(r"D:\新建文件夹 (5)\3D记忆馆")
SUB = BASE / "submission"
ASSETS = SUB / "assets"
OUT = SUB / "3D_기억관_기술문서.docx"

FONT = "Malgun Gothic"
MONO = "Consolas"
NAVY = RGBColor(0x1B, 0x22, 0x2C)
INK = RGBColor(0x22, 0x26, 0x2D)
MUTED = RGBColor(0x5F, 0x66, 0x70)
GOLD = RGBColor(0x9A, 0x74, 0x32)
GOLD_LIGHT = "F6F1E6"
LIGHT = "F4F5F7"
BORDER = "D8DCE3"
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


# ---------------------------------------------------------------- low level
def set_run_font(run, name=FONT, size=None, bold=None, color=None, italic=None):
    run.font.name = name
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:eastAsia"), name)
    rFonts.set(qn("w:cs"), name)


def shade(cell, hex_color):
    if not isinstance(hex_color, str):
        hex_color = str(hex_color)
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def cell_margins(cell, top=70, bottom=70, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def cell_border(cell, color=BORDER, sz=4):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(paragraph, instr, size=8.5, color=MUTED):
    run = paragraph.add_run()
    fld = OxmlElement("w:fldChar"); fld.set(qn("w:fldCharType"), "begin"); run._r.append(fld)
    run = paragraph.add_run()
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    run._r.append(it)
    run = paragraph.add_run()
    fld = OxmlElement("w:fldChar"); fld.set(qn("w:fldCharType"), "separate"); run._r.append(fld)
    run = paragraph.add_run("1"); set_run_font(run, FONT, size, color=color)
    run = paragraph.add_run()
    fld = OxmlElement("w:fldChar"); fld.set(qn("w:fldCharType"), "end"); run._r.append(fld)


def page_break(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- content helpers
def body(doc, text="", size=9.6, color=INK, space_after=4.5, space_before=0,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, line=1.42, indent=0.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line
    pf.first_line_indent = Cm(indent)
    p.alignment = align
    if text:
        r = p.add_run(text)
        set_run_font(r, FONT, size, bold=bold, color=color)
    return p


def bullet(doc, text, size=9.4, color=INK, space_after=2.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.28)
    r = p.add_run(text)
    set_run_font(r, FONT, size, color=color)
    return p


def h1(doc, num, title, new_page=True):
    if new_page:
        page_break(doc)
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(10)
    pf.keep_with_next = True
    r = p.add_run(f"{num:02d}")
    set_run_font(r, FONT, 21, bold=True, color=GOLD)
    r = p.add_run("   ")
    set_run_font(r, FONT, 21, bold=True, color=GOLD)
    r = p.add_run(title)
    set_run_font(r, FONT, 19, bold=True, color=NAVY)
    # gold rule under section title
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "7")
    bottom.set(qn("w:color"), "B08D4F")
    pbdr.append(bottom)
    pPr.append(pbdr)
    return p


def h2(doc, num, title):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(11)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    r = p.add_run(f"{num}  ")
    set_run_font(r, FONT, 11.5, bold=True, color=GOLD)
    r = p.add_run(title)
    set_run_font(r, FONT, 12.2, bold=True, color=NAVY)
    return p


def h3(doc, title):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(7)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    r = p.add_run(title)
    set_run_font(r, FONT, 10.2, bold=True, color=GOLD)
    return p


def caption(doc, text, space_after=7):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    set_run_font(r, FONT, 8.2, color=MUTED, italic=True)
    return p


def figure(doc, path, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(doc, cap)


def table(doc, headers, rows, widths=None, font_size=8.5, header_fill=NAVY,
          align_center=False, first_col_bold=False):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    hdr = t.rows[0]
    repeat_header(hdr)
    no_split(hdr)
    for i, htext in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        shade(c, header_fill)
        cell_margins(c, 85, 85, 100, 100)
        cell_border(c, "2D3646", 4)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(htext)
        set_run_font(r, FONT, font_size, bold=True, color=WHITE)

    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        no_split(t.rows[-1])
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            if ridx % 2 == 1:
                shade(c, "FAFBFC")
            cell_margins(c, 70, 70, 100, 100)
            cell_border(c, BORDER, 4)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.25
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (align_center or i > 0) else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val))
            set_run_font(r, FONT, font_size, bold=(first_col_bold and i == 0),
                         color=INK)

    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    # small spacer after table
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    sp.add_run("").font.size = Pt(2)
    return t


def code_block(doc, code, size=7.6):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    c = t.rows[0].cells[0]
    c.text = ""
    c.width = Cm(16.4)
    shade(c, "F5F6F8")
    cell_margins(c, 105, 105, 150, 110)
    tcPr = c._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge, color, sz in (("top", "E3E5EA", 4), ("bottom", "E3E5EA", 4),
                            ("right", "E3E5EA", 4), ("left", "B08D4F", 18)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.06
    for i, line in enumerate(code.split("\n")):
        if i:
            p.add_run().add_break()
        r = p.add_run(line if line else " ")
        set_run_font(r, MONO, size, color=RGBColor(0x2B, 0x31, 0x3A))
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.add_run("").font.size = Pt(2)


def callout(doc, title, text, color=GOLD_LIGHT):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    c = t.rows[0].cells[0]
    c.text = ""
    c.width = Cm(16.4)
    shade(c, color)
    cell_margins(c, 115, 115, 170, 150)
    tcPr = c._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge, col, sz in (("top", "E7DCC6", 4), ("bottom", "E7DCC6", 4),
                          ("right", "E7DCC6", 4), ("left", "B08D4F", 24)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), col)
        borders.append(el)
    tcPr.append(borders)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(title)
    set_run_font(r, FONT, 8.6, bold=True, color=GOLD)
    p2 = c.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.38
    r = p2.add_run(text)
    set_run_font(r, FONT, 9.0, color=INK)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.add_run("").font.size = Pt(2)


def add_header_footer(section):
    section.different_first_page_header_footer = True
    # header
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.space_after = Pt(2)
    r = hp.add_run("3D 기억 박물관  ·  기술 문서")
    set_run_font(r, FONT, 7.8, color=MUTED)
    # gold hairline
    pPr = hp._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), "D8C7A6")
    pbdr.append(bottom); pPr.append(pbdr)

    # footer
    fp = section.footer.paragraphs[0]
    fp.paragraph_format.space_before = Pt(2)
    fp.paragraph_format.tab_stops.clear_all()
    usable = section.page_width - section.left_margin - section.right_margin
    fp.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
    r = fp.add_run("2026 Capstone Project  ·  3D Memory Museum")
    set_run_font(r, FONT, 7.6, color=MUTED)
    r = fp.add_run("\t")
    set_run_font(r, FONT, 7.6, color=MUTED)
    add_field(fp, "PAGE", 8.2, MUTED)


# ---------------------------------------------------------------- document
def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.15)
    sec.right_margin = Cm(2.15)
    sec.top_margin = Cm(1.95)
    sec.bottom_margin = Cm(1.85)
    sec.header_distance = Cm(0.85)
    sec.footer_distance = Cm(0.85)
    add_header_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(9.6)
    normal.paragraph_format.line_spacing = 1.4
    normal.paragraph_format.space_after = Pt(4)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts"); rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), FONT); rFonts.set(qn("w:hAnsi"), FONT)
    rFonts.set(qn("w:eastAsia"), FONT)

    doc.core_properties.title = "3D 기억 박물관 기술 문서"
    doc.core_properties.subject = "Capstone Project Technical Document"
    doc.core_properties.author = "3D Memory Museum"
    doc.core_properties.language = "ko-KR"

    # ------------------------------------------------------------ cover
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run("CAPSTONE PROJECT  ·  2026")
    set_run_font(r, FONT, 8.4, bold=True, color=GOLD)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run("3D 기억 박물관")
    set_run_font(r, FONT, 34, bold=True, color=NAVY)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(9)
    r = p.add_run("기술 문서")
    set_run_font(r, FONT, 17, bold=False, color=GOLD)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run("6개의 전시품, 한 번의 클릭,\n그리고 다시 돌아오는 시선.")
    set_run_font(r, FONT, 12.2, color=INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("C++14  ·  Win32 API  ·  OpenGL 1.1  ·  Visual Studio 2022")
    set_run_font(r, FONT, 8.6, color=MUTED)

    # cover image
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(ASSETS / "01_hall.jpg"), width=Cm(16.5))
    caption(doc, "3D 기억 박물관 메인 홀 — 6개의 전시품과 서재 디오라마", 8)

    # meta table
    meta = [
        ("구현 규모", "museum.cpp 2,429 lines  ·  OBJ 24개  ·  절차적 텍스처 3종"),
        ("추가 기능", "전시품 정보 카드 + 포커스  ·  게임형 마우스 시점"),
        ("검증", "x64 / x86 빌드  ·  데모 스크린샷 10종  ·  클릭/포커스/복귀 테스트"),
        ("제출", "2026. 12. 09  ·  GitHub 저장소 포함"),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.autofit = False
    t.allow_autofit = False
    for k, v in meta:
        cells = t.add_row().cells
        cells[0].width = Cm(3.2); cells[1].width = Cm(13.2)
        for idx, val in enumerate((k, v)):
            c = cells[idx]
            c.text = ""
            cell_border(c, "E6E8EC", 4)
            cell_margins(c, 45, 45, 80, 80)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(val)
            set_run_font(r, FONT, 7.8, bold=(idx == 0), color=(GOLD if idx == 0 else MUTED))

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("2026. 12. 09  ·  한양대학교 ERICA 소프트웨어융합대학")
    set_run_font(r, FONT, 8.0, color=MUTED)

    # ------------------------------------------------------------ at a glance / TOC
    page_break(doc)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("PROJECT AT A GLANCE")
    set_run_font(r, FONT, 8.4, bold=True, color=GOLD)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("프로젝트 한눈에")
    set_run_font(r, FONT, 20, bold=True, color=NAVY)

    body(doc, "이 문서는 2026 캡스톤 프로젝트로 제작한 1인칭 3D 전시관, "
              "‘3D 기억 박물관’의 구현 과정과 결과를 정리한 기술 문서다. "
              "평가 기준의 여섯 항목(개요, 기본 기능, 추가 기능, 실행/시연, 기여도, 배운 점)에 맞춰 구성했다.",
         space_after=9)

    stat = [
        ("6", "전시품", "시계 · 스탠드 · 카메라 · 휴대폰 · 주전자 · PC"),
        ("2,429", "C++ lines", "단일 소스 파일 museum.cpp"),
        ("24", "OBJ 모델", "내장 모델러가 생성하고 다시 로드"),
        ("0", "외부 라이브러리", "Win32 / OpenGL 1.1 / GDI만 사용"),
    ]
    t = doc.add_table(rows=3, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    for i, (num, label, desc) in enumerate(stat):
        for ridx, val in enumerate((num, label, desc)):
            c = t.rows[ridx].cells[i]
            c.text = ""
            shade(c, "FBF8F1" if ridx < 2 else "FFFFFF")
            cell_border(c, "E7DCC6", 4)
            cell_margins(c, 60 if ridx < 2 else 40, 60 if ridx < 2 else 55, 60, 60)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(val)
            if ridx == 0:
                set_run_font(r, FONT, 21, bold=True, color=GOLD)
            elif ridx == 1:
                set_run_font(r, FONT, 7.8, bold=True, color=NAVY)
            else:
                set_run_font(r, FONT, 7.2, color=MUTED)
    for row in t.rows:
        for i in range(4):
            row.cells[i].width = Cm(4.05)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(2)

    h2(doc, "", "목차")
    toc = [
        ("01", "프로젝트 개요", "시나리오, 기획 의도, 사용자 경험, 구현 범위"),
        ("02", "기본 기능 구현", "카메라, 프리셋, 회전, 조명, 텍스처, 스크린샷, 자산 파이프라인"),
        ("03", "추가 기능 구현", "전시품 탐색(정보 카드 + 포커스), 게임형 마우스 시점"),
        ("04", "실행 및 시연 결과", "빌드, 10종 데모, 테스트, 실행 화면"),
        ("05", "팀원별 기여도", "역할과 산출물, 기여 비율"),
        ("06", "배운 점과 아쉬운 점", "기술적 교훈, 한계, 다음 단계"),
        ("07", "기술 정보", "외부 라이브러리/에셋, AI 도구, GitHub"),
    ]
    for num, title, desc in toc:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(f"{num}   ")
        set_run_font(r, FONT, 9.0, bold=True, color=GOLD)
        r = p.add_run(title)
        set_run_font(r, FONT, 10.4, bold=True, color=NAVY)
        p2 = doc.add_paragraph()
        p2.paragraph_format.left_indent = Cm(1.15)
        p2.paragraph_format.space_after = Pt(2)
        p2.paragraph_format.line_spacing = 1.15
        r = p2.add_run(desc)
        set_run_font(r, FONT, 8.2, color=MUTED)

    callout(doc, "이 문서의 관점",
            "모델의 정교함보다 ‘전시관이 하나의 완성된 경험으로 동작하는가’에 초점을 맞췄다. "
            "기본 기능이 안정적으로 맞물리고, 추가 기능이 실제 사용 흐름을 바꾸는지를 중심으로 서술한다.")

    # ------------------------------------------------------------ 1
    h1(doc, 1, "프로젝트 개요")
    body(doc, "3D 기억 박물관은 1970~2000년대 한국 가정에서 흔히 보던 생활 물건을 소재로 한 "
              "1인칭 전시관이다. 사용자는 WASD로 걷고 마우스로 둘러보며, 전시품을 클릭해 이름과 "
              "시대, 짧은 이야기를 읽는다. 선택된 전시품은 카메라와 조명이 함께 집중하며 관람자의 "
              "시선을 붙잡는다.", space_after=8)

    h2(doc, "1.1", "시나리오: 사라지는 물건을 걷는 전시관")
    body(doc, "전시관 중앙에는 6개의 받침대가 놓여 있고, 각 받침대 위에는 기계식 좌종, 따뜻한 스탠드, "
              "필름 카메라, 버튼 휴대폰, 에나멜 주전자, 데스크톱 컴퓨터가 있다. 뒤쪽에는 책상과 의자, "
              "스탠드로 구성된 작은 서재 디오라마가 있다. 관람자는 정해진 동선 없이 홀을 걸으며 "
              "자신의 기억과 연결되는 물건을 찾는다.", space_after=6)
    body(doc, "물건은 사실적인 고해상도 모델이 아니라, 형태와 색으로 즉시 알아볼 수 있는 낮은 폴리곤 "
              "스타일로 만들었다. 이 선택은 제작 시간을 줄이기 위한 타협이면서, 동시에 ‘기억은 선명하지만 "
              "완벽하지 않다’는 전시의 태도이기도 하다. 모든 모델과 텍스처는 외부 에셋 없이 코드로 생성한다.",
         space_after=8)

    h2(doc, "1.2", "기획 의도: 설명보다 경험")
    body(doc, "전시관에서 가장 중요한 것은 물건을 ‘보는’ 행위다. 그래서 설명을 화면 가득 띄우기보다, "
              "관람자가 먼저 걸어가고, 가까이 보고, 필요할 때만 정보를 꺼내도록 설계했다. 클릭 한 번에 "
              "정보 카드가 나타나고 카메라가 다가가며 조명이 바뀌는 흐름은, ‘이 물건을 지금 보고 있다’는 "
              "감각을 만드는 장치다.", space_after=8)

    h2(doc, "1.3", "사용자 경험: 5단계")
    table(doc,
          ["단계", "사용자 행동", "시스템 반응", "의도"],
          [
              ["01", "전시관 입장", "와이드 뷰 + 하단 힌트", "공간을 먼저 인지"],
              ["02", "걷고 둘러보기", "WASD 이동, 마우스 시점", "자유로운 관람"],
              ["03", "전시품 조준", "점 조준선, 호버 시 금색", "선택 가능성 표시"],
              ["04", "클릭", "정보 카드 + 카메라/조명 포커스", "기억에 집중"],
              ["05", "빈 곳/ESC", "카드 사라짐, 원래 시점 복귀", "관람 흐름 유지"],
          ],
          widths=[1.2, 3.6, 7.0, 4.6], font_size=8.0)
    body(doc, "각 단계는 별도 화면 전환 없이 같은 3D 공간에서 이어진다. 정보 카드는 화면을 덮지 않고 "
              "좌상단에 머물며, 포커스가 해제되면 카메라가 사용자가 보던 자리로 돌아간다. 이 ‘돌아옴’이 "
              "전시관의 연속성을 만든다.", space_after=8)

    h2(doc, "1.4", "구현 범위")
    body(doc, "기본 기능 6개(카메라, 프리셋, 회전, 조명, 텍스처, 스크린샷)와 추가 기능 2개"
              "(전시품 탐색, 게임형 마우스 시점)를 구현했다. 추가 기능은 단순한 UI가 아니라, 레이 피킹, "
              "카메라 보간, 조명 재배치, GDI→OpenGL 텍스처, 포인터 잠금까지 서로 다른 기술을 요구한다. "
              "아래 장에서 각 기능의 기술과 구현을 순서대로 설명한다.", space_after=6)

    # ------------------------------------------------------------ 2
    h1(doc, 2, "기본 기능 구현", new_page=False)
    body(doc, "기본 기능은 전시관이 ‘전시관’으로 성립하기 위한 최소 요소다. 각 기능은 museum.cpp 안의 "
              "독립된 함수와 전역 상태로 구현했고, 매 프레임 같은 순서로 갱신된다.", space_after=8)

    table(doc,
          ["#", "기능", "핵심 기술", "대표 함수"],
          [
              ["1", "카메라 내비게이션", "yaw/pitch/FOV, WASD, 충돌 클램프", "updateCamera()"],
              ["2", "프리셋 6종", "ViewDef, 방향 역산", "setView()"],
              ["3", "전시품 회전", "glRotatef, 공유 각도", "drawExhibit()"],
              ["4", "조명", "LIGHT0 fill + LIGHT1~7 spot", "setupLights()"],
              ["5", "절차적 텍스처", "256×256 RGB, LCG 노이즈", "genFloorTex() 등"],
              ["6", "스크린샷", "glReadPixels, BMP/PNG 직접 인코딩", "captureFrame()"],
              ["+", "자산 파이프라인", "내장 모델러 → OBJ → 로더", "ensureModels()"],
          ],
          widths=[1.0, 3.8, 7.3, 4.3], font_size=8.2)

    h2(doc, "2.1", "카메라 내비게이션")
    body(doc, "카메라는 위치(gCamPos), yaw, pitch, FOV 네 값으로 정의된다. 전진/우측 벡터를 yaw로부터 "
              "계산하고, WASD 입력과 곱해 위치를 갱신한다. 시선은 yaw/pitch로 만들고, 마지막에 "
              "makeLookAt()과 makePerspective()가 만든 4×4 행렬을 glLoadMatrixf()로 OpenGL에 넘긴다. "
              "고정 파이프라인에서도 카메라 행렬을 직접 제어하면 원하는 시점을 정확히 만들 수 있다.",
         space_after=5)
    code_block(doc,
               "CamState s = currentCamState();\n"
               "makeLookAt(view, s.pos, vadd(s.pos, camForward()), V3(0, 1, 0));\n"
               "makePerspective(proj, s.fov, (float)gW / (float)gH, 0.05f, 80.0f);\n"
               "glMatrixMode(GL_PROJECTION); glLoadMatrixf(proj);\n"
               "glMatrixMode(GL_MODELVIEW);  glLoadMatrixf(view);")
    body(doc, "이동 범위는 홀 바닥과 벽 안쪽으로 제한했다. 눈높이는 0.6~4.6m, FOV는 26~78°로 클램프해 "
              "벽을 뚫거나 과도하게 확대되는 상황을 막는다. 프리셋 이동이나 포커스 애니메이션 중에는 "
              "사용자 입력이 우선하도록 애니메이션을 즉시 취소한다.", space_after=6)

    h2(doc, "2.2", "프리셋 카메라 6종")
    body(doc, "6개의 프리셋은 위치, 바라보는 점, FOV를 ViewDef 배열에 저장한다. setView(i)는 "
              "target - pos 방향을 정규화해 pitch와 yaw를 역산하고 FOV를 복사한다. 숫자 키 1~6을 누르면 "
              "포커스를 해제한 뒤 해당 뷰로 순간 이동한다. 전시관 입구, 측면 통로, 시계 근접, 서재, "
              "회전 뷰, 와이드 뷰를 제공해 사용자가 공간을 빠르게 파악할 수 있게 했다.", space_after=6)
    callout(doc, "설계 판단 — 포커스와 프리셋의 충돌",
            "포커스 중에 프리셋 키를 누르면 ‘원래 카메라로 돌아가는 애니메이션’과 ‘프리셋으로 이동’이 "
            "동시에 발생한다. setView() 전에 abandonSelection()을 호출해 선택 상태만 해제하고, "
            "복귀 애니메이션은 시작하지 않도록 분리했다.")

    h2(doc, "2.3", "전시품 자동 회전")
    body(doc, "6개의 전시품은 같은 gSpinAngle을 공유하며 초당 42°로 회전한다. 회전은 월드 좌표를 바꾸는 "
              "대신 drawExhibit() 안에서 받침대 위로 이동한 뒤 glRotatef(spin, 0, 1, 0)을 적용한다. "
              "따라서 전시품은 제자리에서 돌고, 받침대와 조명은 고정된다. R 또는 Space로 회전을 멈추거나 "
              "재개할 수 있고, 선택/포커스 중에도 회전은 계속된다.", space_after=6)

    h2(doc, "2.4", "조명 제어")
    body(doc, "OpenGL 고정 파이프라인 라이팅을 사용한다. LIGHT0은 정면 위쪽의 fill light, LIGHT1~7은 "
              "전시품 6개와 디오라마 1개에 대응하는 스포트라이트다. 각 스포트라이트는 위치, 확산광, "
              "반사광, 방향, 컷오프, 집중 지수, 감쇠를 매 프레임 설정한다. L 또는 LeftAlt로 스포트라이트를 "
              "끌 수 있으며, LeftAlt는 WM_KEYDOWN이 불안정한 경우를 대비해 GetAsyncKeyState()로 폴링한다.",
         space_after=6)
    body(doc, "조명은 단순한 밝기 조절이 아니라 ‘어디를 보게 할 것인가’를 설계하는 도구로 사용했다. "
              "포커스 시 선택된 스포트라이트를 front-right로 옮기고 컷오프를 좁혀, 받침대 상판의 "
              "하이라이트와 전시품의 그림자를 분리했다.", space_after=6)

    h2(doc, "2.5", "절차적 텍스처")
    body(doc, "바닥·벽·나무 텍스처는 이미지 파일을 읽지 않고 코드로 생성한다. 각각 256×256 RGB 배열을 "
              "만들고 LCG(선형 합동 생성기)로 노이즈를 만든 뒤 0~255로 변환한다. uploadTex()가 "
              "glTexImage2D()로 업로드하고, drawRoom()과 drawObj()가 glBindTexture()로 바인딩한다.",
         space_after=5)
    body(doc, "바닥과 벽은 작은 쿼드로 세분화해 그린다. 고정 파이프라인 라이팅은 정점 단위로 계산되기 "
              "때문에 큰 쿼드 하나로 그리면 스포트라이트의 빛 웅덩이가 뭉개진다. 쿼드를 나누면 정점이 "
              "많아져 감쇠가 부드러워지고, 결과적으로 전시관의 공간감이 살아난다.", space_after=6)

    h2(doc, "2.6", "스크린샷 캡처")
    body(doc, "F12 또는 F를 누르면 gWantShot이 서고, 다음 프레임의 renderScene() 직후 captureFrame()이 "
              "호출된다. glReadPixels()로 백 버퍼를 RGB로 읽고, 같은 데이터를 BMP와 PNG로 각각 저장한다. "
              "BMP는 헤더를 직접 쓰고, PNG는 zlib 압축과 CRC/Adler 체크섬을 직접 구현했다. 외부 이미지 "
              "라이브러리 없이 두 형식을 모두 지원한다.", space_after=5)
    body(doc, "인터랙티브 모드에서는 screenshots/photo_NN.png로 저장하고, 기존 파일 번호를 이어받아 "
              "덮어쓰지 않는다. --shots 데모 모드에서는 runShots()가 10개의 고정 샷을 순서대로 렌더링해 "
              "01_hall_overview.png부터 10_camera_selected.png까지 저장한다.", space_after=6)

    h2(doc, "2.7", "자산 파이프라인: 코드가 모델을 만든다")
    body(doc, "모델과 텍스처는 모두 코드에서 시작한다. 내장 모델러가 정점/노멀/UV를 만들고, OBJ로 저장한 뒤 "
              "다시 읽어 gMeshes[]에 넣는다. models/ 폴더가 비어 있으면 첫 실행 시 자동 생성하고, "
              "그 다음부터는 OBJ를 로드한다. 이 구조 덕분에 저장소에는 바이너리 에셋이 없고, 모델의 "
              "삼각형 구성을 텍스트로 검토할 수 있다.", space_after=6)
    figure(doc, BASE / "report_materials" / "기술문서" / "pipeline.png", 16.3,
           "그림 1. 모델/텍스처 자산 파이프라인 — 외부 다운로드 없이 실행 중에 생성된다.")
    body(doc, "총 24개의 OBJ가 시계, 스탠드, 카메라, 휴대폰, 주전자, PC, 디오라마, 조명/천장을 구성한다. "
              "모델 수는 많지만 각각은 단순한 박스/실린더 조합이므로, 로딩과 렌더링 비용이 낮고 "
              "수정이 쉽다.", space_after=6)

    # ------------------------------------------------------------ 3
    h1(doc, 3, "추가 기능 구현")
    body(doc, "추가 기능은 ‘전시품 탐색’과 ‘게임형 마우스 시점’ 두 가지다. 전자는 정보 카드와 포커스를 "
              "하나의 관람 흐름으로 묶고, 후자는 전시관을 걷는 감각 자체를 바꾼다. 두 기능 모두 기본 "
              "기능 위에 얹혀 있지만, 요구하는 기술과 상태 관리의 난이도는 다르다.", space_after=8)

    h2(doc, "3.1", "추가 기능 1 — 전시품 탐색: 정보 카드 + 포커스")
    body(doc, "전시품을 클릭하면 세 가지가 동시에 일어난다. (1) 화면 좌상단에 이름·시대·설명 카드가 "
              "나타나고, (2) 카메라가 0.85초 동안 전시품 앞 3/4 각도로 이동하며, (3) 다른 조명은 어두워지고 "
              "선택된 전시품의 조명과 재질이 밝아진다. 빈 곳을 클릭하거나 같은 전시품을 다시 클릭하거나 "
              "ESC를 누르면 카드가 사라지고 카메라가 원래 위치로 돌아간다.", space_after=6)

    h3(doc, "3.1.1 레이 피킹 — 화면 좌표를 월드로 바꾸기")
    body(doc, "클릭 지점에서 카메라 방향으로 월드 공간 레이를 만들고, 6개 전시품의 오브젝트 구와 받침대 "
              "구 중 가장 가까운 교차점을 고른다. 화면 좌표를 NDC로 바꾼 뒤 카메라의 right/up/forward "
              "기저를 곱해 방향을 만든다. 별도의 피킹 버퍼 없이도 6개 규모에서는 충분히 빠르고 정확하다.",
         space_after=5)
    code_block(doc,
               "V3 rd = pixelRay(mx, my);\n"
               "for (int i = 0; i < 6; ++i) {\n"
               "    float tObj, tPed;\n"
               "    bool hitObj = raySphere(eye, rd, objCenter[i], 0.50f, tObj);\n"
               "    bool hitPed = raySphere(eye, rd, pedCenter[i], 0.42f, tPed);\n"
               "    // 가장 가까운 교차만 선택\n"
               "}")
    body(doc, "카드 영역을 클릭했을 때는 뒤의 전시품이 선택되지 않도록 pointInInfoCard()로 먼저 "
              "걸러낸다. 드래그와 클릭도 4픽셀 임계값으로 구분한다.", space_after=6)

    h3(doc, "3.1.2 정보 카드 — GDI로 그리고 OpenGL로 올리기")
    body(doc, "카드는 GDI의 32비트 DIB에 그린다. 배경 그라데이션, 금색 액센트 바, 전시품 번호, 한글 이름, "
              "영문 이름, 시대, 설명, 하단 안내를 그린 뒤 BGRA 픽셀을 RGB로 바꿔 glTexImage2D()로 "
              "업로드한다. 폰트는 Windows 기본 Malgun Gothic을 사용해 한글이 깨지지 않게 했다. 카드 "
              "크기는 620×252px이고, 화면 크기에 따라 0.62~1.35배로 스케일한다.", space_after=5)
    code_block(doc,
               "uiCanvasBegin(c, 620, 252);\n"
               "uiFill(c, 0, 0, 620, 252, RGB(14, 16, 21));\n"
               "uiText(c.dc, 34, 34, 31, FW_BOLD, RGB(242, 240, 234), name);\n"
               "uiUpload(c, gInfoTex);\n"
               "uiCanvasEnd(c);")
    body(doc, "drawOverlay()는 glOrtho(0, gW, gH, 0, -1, 1)로 픽셀 좌표계를 만들고, 깊이 테스트를 끈 "
              "상태에서 알파 블렌딩으로 카드를 그린다. drawUiTexture()는 텍스처의 V 좌표를 뒤집어 "
              "GDI의 top-down 좌표와 OpenGL의 bottom-up 좌표를 맞춘다. 카드 텍스처는 선택이 바뀔 때만 "
              "다시 만들고, 페이드는 gInfoAlpha로 처리해 매 프레임 비용을 줄였다.", space_after=6)

    h3(doc, "3.1.3 포커스 — 카메라·조명·재질·링")
    body(doc, "포커스 카메라는 전시품 앞 3/4 각도, 거리 2.05m, 높이 1.46m, FOV 35°로 잡는다. 현재 카메라를 "
              "gSavedCam에 저장한 뒤 smoothstep으로 위치·yaw·pitch·FOV를 보간한다. yaw는 라디안 기준 "
              "±π로 정규화해, 마우스로 여러 바퀴를 돌린 뒤에도 짧은 방향으로만 움직인다. 복귀는 0.75초이며, 복귀 중 다른 전시품을 "
              "클릭하면 원래 저장한 카메라를 유지한다.", space_after=5)
    table(doc,
          ["요소", "기본 상태", "포커스 상태", "효과"],
          [
              ["환경광", "0.150", "0.075", "전체를 어둡게"],
              ["fill light", "1.00", "× 0.32", "배경 억제"],
              ["비선택 스팟", "1.00", "× 0.14", "다른 전시품 어둡게"],
              ["선택 스팟 컷오프", "27°", "19°", "빛 웅덩이 축소"],
              ["선택 스팟 exponent", "12", "26", "중심 집중"],
              ["선택 오브젝트 emission", "0", "+0.26", "어두운 재질 가시화"],
          ],
          widths=[4.2, 3.6, 3.6, 5.0], font_size=8.2)
    body(doc, "선택된 스포트라이트는 front-right로 이동해 그림자와 하이라이트를 분리한다. 금색 링은 "
              "GL_TRIANGLE_STRIP으로 그리고, 바닥 링은 깊이 버퍼에 쓰지 않고 알파 블렌딩해 테라조 위에 "
              "빛이 얹힌 것처럼 보이게 했다. 받침대 위 링은 PED_TOP+0.008에 그리며, 받침대보다 나중에 "
              "호출해야 가려지지 않는다.", space_after=6)
    figure(doc, ASSETS / "09_clock_focus.jpg", 15.8,
           "그림 2. 기계식 좌종 선택 — 정보 카드, 금색 링, 카메라 접근, 조명 집중이 동시에 적용된다.")
    callout(doc, "설계 판단 — 카드와 카메라를 분리한 이유",
            "정보 카드는 ‘읽기’를, 카메라는 ‘보기’를 담당한다. 카드만 띄우면 전시품은 그대로 멀리 있고, "
            "카메라만 움직이면 설명이 없다. 두 출력을 같은 선택 상태(gSelected)에서 파생시키되, "
            "카드 텍스처는 선택 시 한 번만 만들고 카메라는 매 프레임 보간해 역할을 분리했다.")

    h2(doc, "3.2", "추가 기능 2 — 게임형 1인칭 마우스 시점")
    body(doc, "기본 카메라는 드래그로 시점을 돌리는 방식이지만, 전시관을 ‘걷는’ 감각을 위해 게임처럼 "
              "마우스 움직임만으로 시점이 돌아가는 모드를 기본값으로 했다. 커서를 숨기고 창 중앙에 "
              "고정한 뒤, 중앙에서 벗어난 거리만큼 yaw/pitch를 갱신한다. 화면 중앙에는 점 조준선이 "
              "있고, 이 점이 선택 지점이 된다.", space_after=5)
    code_block(doc,
               "if (gMouseLook && GetForegroundWindow() == gHwnd) {\n"
               "    GetCursorPos(&mouse);\n"
               "    float dx = (float)(mouse.x - screenCenter.x);\n"
               "    float dy = (float)(mouse.y - screenCenter.y);\n"
               "    if (moved) {\n"
               "        gYaw   += dx * 0.005f;\n"
               "        gPitch -= dy * 0.005f;\n"
               "        gPitch  = clampf(gPitch, -1.15f, 1.15f);\n"
               "        SetCursorPos(screenCenter.x, screenCenter.y);\n"
               "    }\n"
               "}")
    body(doc, "가장 까다로운 부분은 ‘커서를 중앙으로 되돌리는 좌표’와 ‘실제 마우스 좌표’를 구분하는 "
              "것이었다. SetCursorPos()가 성공하면 마지막 좌표를 중앙으로, 실패하면 현재 좌표로 갱신해 "
              "같은 오프셋이 매 프레임 누적되는 현상을 막았다. 창이 비활성화되면 자동으로 커서를 "
              "보여주고, 다시 활성화되면 숨기고 중앙에 고정한다.", space_after=5)
    body(doc, "M 키로 마우스 시점과 자유 커서를 전환한다. 자유 커서에서는 기존처럼 드래그로 시점을 "
              "돌리고, 카드나 창을 클릭할 수 있다. 마우스 시점에서는 왼쪽 클릭이 중앙 조준선의 전시품을 "
              "선택한다. 두 모드를 모두 두어 ‘몰입’과 ‘정확한 클릭’을 상황에 따라 선택할 수 있게 했다.",
         space_after=6)
    h2(doc, "3.3", "두 추가 기능의 상호작용")
    table(doc,
          ["상황", "마우스 시점 (기본)", "자유 커서 (M)"],
          [
              ["시점 회전", "마우스 이동", "왼쪽 드래그"],
              ["전시품 선택", "중앙 조준선 + 클릭", "커서 위치 + 클릭"],
              ["정보 카드 클릭", "카드 영역은 선택 무시", "카드 영역은 선택 무시"],
              ["포커스 해제", "빈 곳 클릭 / ESC", "빈 곳 클릭 / ESC"],
              ["커서 표시", "숨김 · 중앙 고정", "표시 · 자유 이동"],
          ],
          widths=[4.0, 6.0, 6.0], font_size=8.4)
    body(doc, "두 모드는 같은 선택·포커스 상태를 공유한다. 모드를 바꿔도 gSelected, gInfoAlpha, "
              "gCamAnim은 유지되므로, 자유 커서로 카드 위치를 확인한 뒤 다시 마우스 시점으로 돌아와도 "
              "관람 흐름이 끊기지 않는다.", space_after=6)
    figure(doc, ASSETS / "11_mouse.jpg", 15.8,
           "그림 3. 기본 마우스 시점 — 커서 대신 화면 중앙에 점 조준선이 표시된다.")

    # ------------------------------------------------------------ 4
    h1(doc, 4, "실행 및 시연 결과", new_page=False)
    body(doc, "빌드는 build_release.bat이 담당한다. Visual Studio 2022의 v143 도구 세트와 Windows SDK "
              "10.0.22621.0을 사용하고, C++14·/utf-8·정적 CRT(/MT)로 컴파일한다. 링크 라이브러리는 "
              "opengl32.lib, gdi32.lib, user32.lib 세 개뿐이다. x64와 x86을 각각 빌드해 museum.exe와 "
              "museum_x86.exe를 만든다.", space_after=6)
    code_block(doc,
               "> build_release.bat\n"
               "[1/2] x64 ...  museum.cpp\n"
               "[2/2] x86 ...  museum.cpp\n"
               "Done.\n"
               "  museum.exe      (x64)\n"
               "  museum_x86.exe  (x86, for 32-bit Windows)\n\n"
               "> museum.exe --shots\n"
               "[OK] 10 PNG + 10 BMP  ->  screenshots/")
    body(doc, "데모 모드는 10개의 고정 샷을 렌더링한다. 입구 와이드, 측면 통로, 시계 근접, 서재, 회전 0°/45°, "
              "조명 ON/OFF, 시계 선택, 카메라 선택으로 구성해 기본 기능과 추가 기능을 모두 확인할 수 있게 했다.",
         space_after=6)
    table(doc,
          ["#", "파일", "확인하는 기능"],
          [
              ["01", "01_hall_overview.png", "전체 홀, 6개 전시품, 조명"],
              ["02", "02_side_aisle.png", "측면 통로, 카메라 이동"],
              ["03", "03_clock_closeup.png", "근접 뷰, 텍스처/모델"],
              ["04", "04_diorama.png", "서재 디오라마"],
              ["05", "05_camera_rotate_00.png", "전시품 회전 기준"],
              ["06", "06_camera_rotate_45.png", "45° 회전 후"],
              ["07", "07_lighting_on.png", "스포트라이트 ON"],
              ["08", "08_lighting_off.png", "스포트라이트 OFF"],
              ["09", "09_clock_selected.png", "정보 카드 + 포커스"],
              ["10", "10_camera_selected.png", "다른 전시품 포커스"],
          ],
          widths=[1.2, 7.0, 8.0], font_size=8.2)
    body(doc, "검증 결과는 다음과 같다. x64와 x86 모두 빌드 성공, --shots 실행 시 10 PNG와 10 BMP 생성, "
              "stderr 없음. 인터랙티브 테스트에서는 전시품 클릭 → 카드/포커스 → 빈 곳 클릭 → 원래 시점 복귀, "
              "M 키로 자유 커서 전환, 점 조준선 표시를 확인했다. 마우스 시점의 실제 회전은 창이 전면일 때 "
              "동작하며, 백그라운드 자동화에서는 SetCursorPos()가 거부되어 정지/복귀만 검증했다.", space_after=6)

    # 2x2 screenshots
    fig_rows = [
        (ASSETS / "01_hall.jpg", "메인 홀 — 6개 전시품과 서재"),
        (ASSETS / "09_clock_focus.jpg", "전시품 선택 — 카드와 포커스"),
        (ASSETS / "10_camera_focus.jpg", "카메라 선택 — 다른 전시품"),
        (ASSETS / "11_mouse.jpg", "게임형 마우스 시점 — 점 조준선"),
    ]
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    for idx, (path, cap) in enumerate(fig_rows):
        cell = t.rows[idx // 2].cells[idx % 2]
        cell.width = Cm(8.0)
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(path), width=Cm(7.7))
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(4)
        r = p2.add_run(cap)
        set_run_font(r, FONT, 7.6, color=MUTED, italic=True)
    caption(doc, "그림 4. 실행 화면 — 전체 홀, 전시품 포커스, 다른 전시품, 마우스 시점.", 7)

    h2(doc, "4.1", "실행 방법")
    body(doc, "ZIP을 완전히 압축 해제한 뒤 play.bat을 더블클릭한다. 64비트 Windows는 museum.exe, "
              "32비트는 museum_x86.exe를 자동 선택한다. 전시관이 열리면 마우스로 둘러보고, 중앙 점 "
              "조준선을 전시품에 맞춰 클릭한다. M은 자유 커서, 1~6은 프리셋, F12는 스크린샷, ESC는 "
              "포커스 해제 후 종료다.", space_after=6)
    caption(doc, "표 4. 최종 빌드 산출물 (2026-12-06 기준)", 4)
    table(doc,
          ["파일", "크기", "SHA-256 (앞 16자)"],
          [
              ["museum.exe (x64)", "279,552 B", "4DAA1A25F9304E1B"],
              ["museum_x86.exe (x86)", "239,616 B", "56E9B1DB25ECC756"],
              ["museum.cpp", "91,476 B · 2,429 lines", "—"],
          ],
          widths=[6.6, 5.2, 5.2], font_size=8.2)
    body(doc, "두 실행 파일 모두 같은 소스에서 빌드했고, 10종 데모와 인터랙티브 클릭 테스트를 "
              "통과했다. 전체 해시와 테스트 로그는 GitHub의 TEST_REPORT.md에 기록했다.",
         size=8.4, color=MUTED, space_after=8)

    # ------------------------------------------------------------ 5
    h1(doc, 5, "팀원별 기여도")
    body(doc, "본 프로젝트는 2인 팀(장런화, 허빅토리아)으로 진행했다. 구현은 장런화가 60%, 설계·카피·문서·"
              "발표는 허빅토리아가 40%를 담당했고, 최종 검증과 제출물 점검은 함께 진행했다. 아래 표는 "
              "역할과 산출물을 정리한 것이다.", space_after=6)
    table(doc,
          ["구분", "담당", "주요 작업", "산출물", "비중"],
          [
              ["구현·빌드", "장런화", "C++/OpenGL, 카메라·프리셋·피킹, GDI 카드, 포커스/링, x64/x86 패키징", "museum.cpp, 실행 파일", "40%"],
              ["추가 기능", "장런화", "정보 카드, 카메라/조명 포커스, 게임형 마우스 시점", "museum.cpp", "20%"],
              ["설계·카피", "허빅토리아", "전시 시나리오, 6개 전시품 선정, 한국어 카피, UI/비주얼 리뷰", "기획안, ViewDef 6종", "20%"],
              ["문서·발표", "허빅토리아", "기술 문서, 데모 스크립트, 발표 자료, GitHub/제출 체크리스트", "문서, PPT, ZIP", "20%"],
          ],
          widths=[2.4, 2.0, 7.0, 3.4, 1.4], font_size=8.2)
    body(doc, "기여도는 단순 코드 줄 수가 아니라 ‘해당 기능을 끝까지 책임졌는가’를 기준으로 나눴다. "
              "구현과 문서를 병렬로 진행하되, 코드 변경이 문서·발표의 수치와 스크린샷에 즉시 반영되도록 "
              "같은 빌드에서 검증하는 규칙을 두었다.", space_after=6)
    callout(doc, "2인 협업의 장단점",
            "구현과 문서를 나누어 병렬로 진행할 수 있었지만, 기능 변경이 문서와 발표 자료에 즉시 "
            "반영되어야 했다. 그래서 코드 변경 후 같은 날 문서의 수치·스크린샷을 갱신하고, "
            "최종 제출물은 두 사람이 함께 점검했다.")

    # ------------------------------------------------------------ 6
    h1(doc, 6, "배운 점과 아쉬운 점")
    h2(doc, "6.1", "배운 점")
    bullet(doc, "고정 파이프라인에서도 행렬을 직접 제어하면 원하는 카메라를 만들 수 있다. glLoadMatrixf()와 "
                "makeLookAt()/makePerspective()를 직접 구성하면서 좌표계와 투영을 깊게 이해했다.")
    bullet(doc, "GDI와 OpenGL은 좌표계와 픽셀 순서가 다르다. DIB의 top-down, OpenGL의 bottom-up, BGRA/RGB "
                "차이를 직접 다루면서 ‘텍스처 업로드’가 단순 복사가 아니라는 점을 배웠다.")
    bullet(doc, "상태 기반 UI는 ‘언제 다시 그릴 것인가’가 핵심이다. 카드 텍스처는 선택 시 한 번만 만들고, "
                "알파/카메라/조명은 매 프레임 보간해 비용과 반응성을 분리했다.")
    bullet(doc, "입력은 항상 예외가 있다. 포커스가 없는 창, SetCursorPos()가 거부되는 환경, 드래그와 클릭의 "
                "경계, 카드 위 클릭 등 작은 예외가 실제 사용감을 크게 바꾼다.")

    h2(doc, "6.2", "아쉬운 점")
    bullet(doc, "모델이 단순하다. 형태는 알아보지만 표면 디테일과 재질 다양성이 부족해, 첫 화면에서 "
                "‘완성도’가 아니라 ‘프로토타입’처럼 보일 수 있다.")
    bullet(doc, "홀의 벽과 천장이 비어 있고, 액자 이미지가 검게 보인다. 전시 공간의 밀도와 분위기를 "
                "높이는 배경 요소가 더 필요하다.")
    bullet(doc, "마우스 시점의 실제 회전을 자동 테스트하지 못했다. 창이 전면이어야 SetCursorPos()가 "
                "동작하는 Windows 제약 때문에, 최종 확인은 사람이 직접 해야 했다.")
    bullet(doc, "사운드, 관람 가이드, 전시 순서 등 ‘전시 연출’ 요소가 없다. 기술 검증에 비해 감성적 "
                "완성도는 아쉽다.")

    h2(doc, "6.3", "다음 단계")
    bullet(doc, "3개 히어로 전시품에 디테일을 더하고, 나머지는 현재 스타일을 유지해 제작 비용과 완성도의 "
                "균형을 맞춘다.")
    bullet(doc, "벽 라벨, 벤치, 카펫, 식물 등으로 홀의 밀도를 높이고, 검은 액자를 추상 패널/포스터로 교체한다.")
    bullet(doc, "짧은 자동 도슨트(10초 인트로)와 전시품별 사운드를 추가해 ‘기억’의 분위기를 강화한다.")
    bullet(doc, "가능하면 OpenGL 2.0+ 셰이더 기반으로 확장해 재질/그림자 품질을 높인다.")

    # ------------------------------------------------------------ 7
    h1(doc, 7, "기술 정보")
    h2(doc, "7.1", "외부 라이브러리")
    body(doc, "외부 라이브러리는 0개다. 아래 세 개는 Windows SDK에 포함된 시스템 라이브러리이며, "
              "Visual Studio가 pragma comment로 자동 링크한다. OpenGL 1.1은 Windows 기본 opengl32.dll로 "
              "동작하고, 정적 CRT(/MT)를 사용해 Visual C++ 런타임 DLL도 필요 없다.", space_after=5)
    table(doc,
          ["라이브러리", "용도", "배포"],
          [
              ["opengl32.lib", "3D 렌더링, 고정 파이프라인", "Windows 기본"],
              ["gdi32.lib", "정보 카드/힌트 텍스처, 폰트", "Windows 기본"],
              ["user32.lib", "창, 입력, 메시지 루프", "Windows 기본"],
          ],
          widths=[5.0, 8.5, 3.5], font_size=8.4)

    h2(doc, "7.2", "에셋과 AI 도구")
    body(doc, "모든 3D 모델과 텍스처는 프로젝트에서 직접 제작했다. 외부 사이트에서 다운로드한 에셋은 없다. "
              "모델 24개는 내장 모델러가 생성하고, 텍스처 3종은 코드의 LCG 노이즈로 만든다. 폰트는 "
              "Windows 기본 Malgun Gothic을 사용하며, 이는 에셋이 아니라 시스템 폰트다.", space_after=5)
    body(doc, "생성형 AI 도구는 코드 구조 정리, 문서 초안, 표현 다듬기에 사용했다. 최종 코드는 직접 빌드·"
              "실행·검증했고, 문서의 수치와 스크린샷은 실제 산출물에서 확인했다. AI가 만든 결과를 그대로 "
              "제출하지 않고, 사실 관계와 재현 가능성을 사람이 확인하는 것을 원칙으로 했다.", space_after=6)

    h2(doc, "7.3", "사용한 OpenGL 기능")
    table(doc,
          ["영역", "사용 기술", "구현 지점"],
          [
              ["투영/뷰", "glLoadMatrixf, makePerspective, makeLookAt", "renderScene()"],
              ["조명", "LIGHT0 fill + LIGHT1~7 spot, 감쇠/컷오프", "setupLights()"],
              ["재질", "glMaterialfv(GL_EMISSION)", "drawObj()"],
              ["텍스처", "glGenTextures, glTexImage2D, GL_REPEAT", "uploadTex()"],
              ["블렌딩 / 2D UI", "GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA / glOrtho, glDisable(GL_DEPTH_TEST)", "drawOverlay(), selectionRing()"],
              ["픽킹", "화면→월드 레이, 구 교차", "pixelRay(), raySphere()"],
          ],
          widths=[3.3, 8.2, 5.0], font_size=8.3)

    h2(doc, "7.4", "GitHub 및 제출물")
    body(doc, "소스, 모델, 실행 파일, 스크린샷은 아래 저장소에 정리했다. 문서와 발표 자료는 LMS에 "
              "별도 제출하고, 저장소는 제출 기간에 맞춰 공개로 전환하거나 교수 계정을 collaborator로 "
              "초대해야 한다.", space_after=4)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("https://github.com/zrenhua101-gif/3d-memory-museum")
    set_run_font(r, FONT, 9.0, bold=True, color=RGBColor(0x1F, 0x4E, 0x79))
    body(doc, "제출물: museum.cpp / museum.exe / museum_x86.exe / models/ / screenshots/ / "
              "기술문서(DOCX·PDF) / 발표자료(PPTX·PDF) / teaser image / README", space_after=6)
    caption(doc, "표 6. 제출 전 체크리스트", 4)
    table(doc,
          ["항목", "기한 · 상태"],
          [
              ["GitHub 공개 전환 또는 교수 계정 collaborator 초대", "제출 전 · 필요"],
              ["Teaser image 제출", "2026-12-08 18:00"],
              ["발표 자료 LMS 업로드", "2026-12-09 13:00"],
              ["기말 발표 (10분 내외 + 시연)", "2026-12-09 15:00"],
          ],
          widths=[12.0, 6.0], font_size=8.4)

    # ------------------------------------------------------------ appendix
    h1(doc, 8, "부록: 코드 인덱스")
    body(doc, "줄 번호는 museum.cpp 2,429줄 기준이다. 코드가 수정되면 달라질 수 있으므로 함수명을 함께 "
              "표기한다.", space_after=6)
    table(doc,
          ["기능", "함수", "줄"],
          [
              ["모델 생성/로드", "ensureModels(), saveOBJ(), loadOBJ()", "208–526"],
              ["텍스처", "genFloorTex(), genWallTex(), genWoodTex(), uploadTex()", "527–608"],
              ["카메라", "updateCamera(), camForward()", "1850–1957"],
              ["프리셋", "setView(), currentCamState()", "883–900"],
              ["포커스 카메라", "focusCamFor(), startCamAnimTo(), cancelCamAnim()", "901–937"],
              ["선택/해제", "selectExhibit(), deselectExhibit(), abandonSelection()", "940–965"],
              ["정보 카드", "buildInfoTexture(), drawOverlay(), drawUiTexture()", "1126–1268"],
              ["조명", "setupLights()", "775–877"],
              ["링/포커스 FX", "selectionRing(), drawSelectionFx()", "1483–1528"],
              ["레이 피킹", "pixelRay(), raySphere(), pickExhibit(), updateHover()", "1958–2031"],
              ["마우스 시점", "setCursorHidden(), centerMouse(), setMouseLook()", "1816–1849"],
              ["스크린샷", "captureFrame(), saveBMPFrom(), savePNGFrom(), runShots()", "1656–1802, 2240–2340"],
              ["윈도우 프로시저", "wndProc()", "2032–2134"],
          ],
          widths=[4.3, 9.2, 3.0], font_size=7.9)
    body(doc, "빌드: Visual Studio 2022에서 museum.sln을 열고 Release|x64로 빌드하거나, 프로젝트 폴더에서 "
              "build_release.bat을 실행한다. 실행: play.bat 또는 museum.exe. 데모: museum.exe --shots.",
         space_after=6)

    # end mark
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    r = p.add_run("—  3D 기억 박물관  ·  기술 문서 끝  —")
    set_run_font(r, FONT, 8.2, color=MUTED)

    doc.save(str(OUT))
    print("saved", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    build()
