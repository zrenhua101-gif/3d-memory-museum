# -*- coding: utf-8 -*-
"""Edit the supplied capstone template deck instead of rebuilding it from scratch."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path

SRC = Path(r"3D记忆馆/report_materials/3D_Virtual_Museum_Final_Revised.pptx")
OUT = Path(r"3D记忆馆/submission/3D_기억관_발표자료.pptx")
SHOTS = Path(r"3D记忆馆/screenshots")
ASSETS = Path(r"3D记忆馆/submission/assets")

BG = RGBColor(0xFA, 0xF7, 0xF2)
BLUE = RGBColor(0x2F, 0x6D, 0xB5)
NAVY = RGBColor(0x14, 0x21, 0x3D)
MUTED = RGBColor(0x5B, 0x65, 0x73)
LINE = RGBColor(0xD9, 0xDE, 0xE7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GOLD = RGBColor(0xB8, 0x8A, 0x3E)


def set_bg(slide, color=BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def tx(slide, text, x, y, w, h, size=10, color=NAVY, bold=False,
       font="Arial", align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line=1.1):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def rect(slide, x, y, w, h, fill=WHITE, line=LINE, rounded=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.9)
    shp.shadow.inherit = False
    if rounded:
        shp.adjustments[0] = 0.06
    return shp


def header(slide, kicker, title, subtitle, page):
    set_bg(slide)
    rect(slide, 0, 0, 0.18, 7.5, BLUE, None)
    tx(slide, kicker, 0.55, 0.27, 7.2, 0.22, 10, BLUE, True)
    tx(slide, title, 0.52, 0.55, 8.6, 0.62, 26, NAVY, True)
    tx(slide, subtitle, 0.55, 1.12, 8.6, 0.25, 10.5, MUTED, False, "Malgun Gothic")
    conn = slide.shapes.add_connector(1, Inches(0.55), Inches(1.42), Inches(12.75), Inches(1.42))
    conn.line.color.rgb = LINE
    conn.line.width = Pt(1.0)
    tx(slide, "HANYANG UNIVERSITY ERICA", 10.45, 0.26, 2.35, 0.22, 7.2, BLUE, True)
    tx(slide, "COLLEGE OF COMPUTING", 10.45, 0.46, 2.35, 0.18, 6.3, BLUE, False)
    footer(slide, page)


def footer(slide, page):
    tx(slide, "3D Memory Museum of Everyday Objects  ·  Team 13  ·  Computer Graphics",
       0.55, 7.12, 7.0, 0.2, 8.0, MUTED, False)
    rect(slide, 12.55, 7.05, 0.55, 0.24, WHITE, LINE, True)
    tx(slide, f"{page:02d}", 12.55, 7.08, 0.55, 0.18, 8.0, MUTED, False, align=PP_ALIGN.CENTER)


def set_text(shape, old, new):
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return True
    return False


def find_text(slide, needle):
    for sh in slide.shapes:
        if sh.has_text_frame and needle in sh.text_frame.text:
            return sh
    return None


def replace(slide, old, new):
    sh = find_text(slide, old)
    if not sh:
        print("MISS", old)
        return False
    # exact or substring; preserve first run style
    if sh.text_frame.text.strip() == old:
        p = sh.text_frame.paragraphs[0]
        p.runs[0].text = new
        return True
    return set_text(sh, old, new)


def build_challenges(prs, page):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "04 · ENGINEERING", "Four problems behind one click",
           "한 번의 클릭 뒤에는 서로 다른 네 개의 문제가 있다.", page)
    cards = [
        ("01", "GDI → OpenGL",
         "DIB is top-down BGRA; OpenGL expects bottom-up RGB.\n"
         "The upload path flips V and swaps channels.",
         "uiUpload()  ·  V-flip + channel swap"),
        ("02", "Ray picking",
         "Pixel → NDC → camera basis → world ray.\n"
         "Six object + pedestal spheres; nearest hit wins.",
         "pixelRay()  ·  raySphere()"),
        ("03", "Camera + light",
         "0.85 s smoothstep dolly; yaw takes the short path.\n"
         "Seven spots rebalance around the selected object.",
         "startCamAnimTo()  ·  smoothstep"),
        ("04", "Pointer lock",
         "SetCursorPos can fail; the same offset would stack.\n"
         "A last-cursor guard makes the failure harmless.",
         "setMouseLook()  ·  gLastCursor guard"),
    ]
    for i, (num, title, body, code) in enumerate(cards):
        x = 0.55 + (i % 2) * 6.2
        y = 1.72 + (i // 2) * 2.32
        rect(s, x, y, 5.9, 2.08, WHITE, LINE, True)
        tx(s, num, x + 0.25, y + 0.2, 0.4, 0.22, 9, BLUE, True)
        tx(s, title, x + 0.72, y + 0.18, 4.9, 0.28, 13, BLUE, True)
        tx(s, body, x + 0.25, y + 0.65, 5.4, 1.15, 9.2, NAVY, False, "Malgun Gothic", line=1.35)
        tx(s, code, x + 0.25, y + 1.66, 5.4, 0.22, 7.2, MUTED, False, "Consolas")
    tx(s, "Each problem is isolated behind a function and can be tested independently.",
       0.55, 6.72, 11.9, 0.25, 8.8, MUTED, False)
    s.notes_slide.notes_text_frame.text = (
        "이 네 가지가 이 프로젝트의 기술적 도전입니다. GDI 카드와 OpenGL의 좌표계·채널 차이, "
        "화면 좌표를 월드 레이로 바꾸는 레이 피킹, 카메라와 조명을 같은 시간축으로 보간하는 일, "
        "그리고 커서 고정이 실패할 때의 예외 처리입니다. 각각을 함수로 분리해 따로 검증했습니다.")
    return s


def build_verification(prs, page):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "06 · VERIFICATION", "What we verified",
           "빌드·데모·클릭·복귀까지 같은 소스에서 확인했다.", page)
    stats = [("x64 + x86", "build", "MSVC v143 · /MT"),
             ("10 + 10", "demo PNG/BMP", "no stderr"),
             ("6 + 2", "basics + advanced", "all implemented"),
             ("0", "external libraries", "Windows SDK only")]
    for i, (num, label, sub) in enumerate(stats):
        x = 0.55 + i * 3.05
        rect(s, x, 1.7, 2.85, 1.12, WHITE, LINE, True)
        tx(s, num, x + 0.2, 1.82, 2.45, 0.4, 21, GOLD, True)
        tx(s, label, x + 0.2, 2.30, 2.45, 0.22, 8.5, NAVY, True)
        tx(s, sub, x + 0.2, 2.52, 2.45, 0.22, 7.5, MUTED, False)
    # test log
    rect(s, 0.55, 3.12, 7.25, 3.35, WHITE, LINE, True)
    tx(s, "TEST LOG", 0.8, 3.3, 2.0, 0.22, 8.5, BLUE, True)
    rows = [("Click → card → camera / lights", "PASS"),
            ("Empty click / ESC → saved view", "PASS"),
            ("M → free cursor; card click", "PASS"),
            ("10 demo shots + x64/x86 build", "PASS"),
            ("Mouse rotation (foreground only)", "MANUAL")]
    for i, (label, status) in enumerate(rows):
        y = 3.65 + i * 0.5
        tx(s, label, 0.8, y, 5.7, 0.25, 9.0, NAVY, False, "Malgun Gothic")
        col = RGBColor(0x2E, 0x7D, 0x4F) if status == "PASS" else GOLD
        tx(s, status, 6.55, y, 0.95, 0.25, 8.0, col, True, align=PP_ALIGN.RIGHT)
        if i < len(rows) - 1:
            conn = s.shapes.add_connector(1, Inches(0.8), Inches(y + 0.36), Inches(7.45), Inches(y + 0.36))
            conn.line.color.rgb = RGBColor(0xEA, 0xED, 0xF2)
            conn.line.width = Pt(0.7)
    # build panel
    rect(s, 8.05, 3.12, 4.65, 3.35, NAVY, None, True)
    tx(s, "BUILD ARTIFACTS", 8.3, 3.3, 3.5, 0.22, 8.5, RGBColor(0xBF, 0xD3, 0xEA), True)
    tx(s, "museum.exe", 8.3, 3.7, 2.2, 0.25, 10, WHITE, True)
    tx(s, "279,552 B", 10.55, 3.7, 1.8, 0.25, 9, RGBColor(0xBF, 0xD3, 0xEA), False, align=PP_ALIGN.RIGHT)
    tx(s, "SHA 4DAA1A25F9304E1B", 8.3, 3.98, 3.9, 0.22, 7.2, RGBColor(0xBF, 0xD3, 0xEA))
    tx(s, "museum_x86.exe", 8.3, 4.42, 2.4, 0.25, 10, WHITE, True)
    tx(s, "239,616 B", 10.55, 4.42, 1.8, 0.25, 9, RGBColor(0xBF, 0xD3, 0xEA), False, align=PP_ALIGN.RIGHT)
    tx(s, "SHA 56E9B1DB25ECC756", 8.3, 4.70, 3.9, 0.22, 7.2, RGBColor(0xBF, 0xD3, 0xEA))
    tx(s, "2,429 lines  ·  24 OBJ  ·  0 external assets", 8.3, 5.25, 3.9, 0.5, 8.0,
       RGBColor(0xBF, 0xD3, 0xEA), False, "Malgun Gothic", line=1.3)
    tx(s, "Windows blocks SetCursorPos for background processes; mouse rotation was checked in a foreground window. This limit is recorded in the document.",
       0.55, 6.58, 12.1, 0.38, 7.5, MUTED, False, "Malgun Gothic", line=1.2)
    s.notes_slide.notes_text_frame.text = (
        "검증은 빌드, 데모, 클릭과 복귀, 마우스 모드로 나눴습니다. x64와 x86 모두 빌드되고 "
        "10종 데모가 PNG와 BMP로 저장되며 stderr가 없습니다. 클릭 후 카드와 포커스, 빈 곳 클릭으로 "
        "복귀, M 키 전환까지 확인했습니다. 마우스 회전만 전면 창에서 수동 확인했고, 이 한계도 문서에 적었습니다.")
    return s


def reorder(prs, new_order):
    xml_slides = prs.slides._sldIdLst
    ids = list(xml_slides)
    for sld in ids:
        xml_slides.remove(sld)
    for i in new_order:
        xml_slides.append(ids[i])


def replace_pictures(prs):
    """Keep the supplied layout, but refresh every embedded screenshot."""
    media = {
        1: [ASSETS / "09_clock_focus.jpg"],
        2: [ASSETS / "01_hall.jpg"],
        4: [ASSETS / "01_hall.jpg", ASSETS / "03_clock.jpg"],
        5: [ASSETS / "06_rotation.jpg", ASSETS / "07_lighting_on.jpg",
            ASSETS / "04_diorama.jpg", ASSETS / "09_clock_focus.jpg"],
        6: [ASSETS / "09_clock_focus.jpg"],
        7: [ASSETS / "01_hall.jpg", ASSETS / "10_camera_focus.jpg"],
        9: [ASSETS / "01_hall.jpg", ASSETS / "09_clock_focus.jpg",
            ASSETS / "08_lighting_off.jpg"],
    }
    for slide_no, paths in media.items():
        pics = [sh for sh in prs.slides[slide_no - 1].shapes if sh.shape_type == 13]
        if len(pics) != len(paths):
            raise RuntimeError(f"slide {slide_no}: {len(pics)} pictures, expected {len(paths)}")
        for sh, path in zip(pics, paths):
            _part, rId = sh.part.get_or_add_image_part(str(path))
            sh._element.blipFill.blip.rEmbed = rId


def main():
    prs = Presentation(SRC)

    # ---- text updates on existing slides
    replace(prs.slides[1], "2,157", "2,429")
    replace(prs.slides[1],
            "WASD + mouse to explore the hall, 1–6 for six preset views, click a pedestal to open its card, then press Esc or click empty space to return.",
            "WASD + mouse-look to explore; M toggles free cursor; 1–6 for presets; click a pedestal for its card; Esc or empty click returns.")
    replace(prs.slides[2], "6 presets + ray pick", "mouse + 6 presets")
    replace(prs.slides[3],
            "WASD + left-drag; wheel changes FOV; E/Q adjusts height; Tab = 2× speed.",
            "WASD + mouse-look; wheel FOV; E/Q height; Tab = 2× speed.")
    replace(prs.slides[3],
            "Free movement is clamped inside the room.",
            "M toggles free cursor; dot crosshair aims and selects.")
    replace(prs.slides[3],
            "All six Basics are implemented in the same build.",
            "All six Basics and game-style mouse look ship in the same build.")
    replace(prs.slides[5], "buildInfoTexture() L1123  ·  drawOverlay() L1203",
            "buildInfoTexture() L1126  ·  drawOverlay() L1225")
    replace(prs.slides[7], "screenshots/photo_09.png", "screenshots/08_lighting_off.png")
    replace(prs.slides[7], "Launch the museum and walk in.", "Launch; mouse-look; M toggles free cursor.")
    replace(prs.slides[8], "17-page tech doc · revised deck · GitHub",
            "18-page tech doc · revised deck · GitHub")
    replace(prs.slides[9],
            "Working prototype: all six basics and both advanced features are implemented. The next step is richer physical interaction and feedback.",
            "Working prototype: all six basics, both advanced features and game-style mouse look are implemented. The next step is richer interaction and feedback.")

    # ---- add two slides
    ch = build_challenges(prs, 8)
    ver = build_verification(prs, 10)

    # current order: 0..9 old + 10 ch + 11 ver
    reorder(prs, [0, 1, 2, 3, 4, 5, 6, 10, 7, 11, 8, 9])

    # ---- section labels and page numbers after reorder
    replace(prs.slides[8], "04 · RESULTS & DEMO", "05 · RESULTS & DEMO")
    replace(prs.slides[10], "05 · TEAM CONTRIBUTIONS", "07 · TEAM CONTRIBUTIONS")
    replace(prs.slides[11], "06 · LESSONS & LIMITATIONS", "08 · LESSONS & LIMITATIONS")
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip().isdigit() and sh.left > Inches(12.0):
                p = sh.text_frame.paragraphs[0]
                if p.runs:
                    p.runs[0].text = f"{i:02d}"

    replace_pictures(prs)
    prs.save(OUT)
    print("saved", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    main()
