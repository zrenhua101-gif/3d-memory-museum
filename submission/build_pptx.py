# -*- coding: utf-8 -*-
"""Build the Korean capstone presentation deck."""
from pathlib import Path
from PIL import Image, ImageEnhance
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
PIPE = ROOT.parent / "report_materials" / "기술문서" / "pipeline.png"
OUT = ROOT / "3D_기억관_발표자료.pptx"

FONT = "Malgun Gothic"
BG = RGBColor(0x0C, 0x10, 0x16)
PANEL = RGBColor(0x16, 0x1B, 0x23)
PANEL2 = RGBColor(0x1D, 0x23, 0x2D)
TEXT = RGBColor(0xF2, 0xEF, 0xE9)
MUTED = RGBColor(0x9A, 0xA1, 0xAB)
GOLD = RGBColor(0xC8, 0xA9, 0x6A)
GOLD2 = RGBColor(0xE6, 0xCD, 0x96)
LINE = RGBColor(0x33, 0x3B, 0x47)
GREEN = RGBColor(0x8F, 0xC9, 0xA8)

SW, SH = 13.333, 7.5


def rgb(hexstr):
    hexstr = hexstr.lstrip("#")
    return RGBColor(int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def set_bg(slide, color=BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def box(slide, x, y, w, h, fill=None, line=None, radius=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.8)
    shp.shadow.inherit = False
    if radius:
        shp.adjustments[0] = 0.08
    return shp


def tx(slide, text, x, y, w, h, size=18, color=TEXT, bold=False, italic=False,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line=1.18, font=FONT,
       space_after=0, margins=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def kicker(slide, text, x, y, w=8.0, color=GOLD):
    tx(slide, text, x, y, w, 0.32, 10, color, True, line=1.0)


def rule(slide, x, y, w, color=GOLD, h=0.018):
    box(slide, x, y, w, h, fill=color)


def footer(slide, num):
    rule(slide, 0.7, 7.05, 11.95, LINE, 0.01)
    tx(slide, "3D 기억 박물관  ·  2026 캡스톤 프로젝트", 0.7, 7.13, 8.0, 0.25, 8.5, MUTED)
    tx(slide, f"{num:02d}", 12.1, 7.12, 0.55, 0.25, 8.5, MUTED, align=PP_ALIGN.RIGHT)


def image_cover(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    ir, br = iw / ih, w / h
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if ir > br:
        cut = (1 - br / ir) / 2
        pic.crop_left = cut
        pic.crop_right = cut
    elif ir < br:
        cut = (1 - ir / br) / 2
        pic.crop_top = cut
        pic.crop_bottom = cut
    return pic


def darken(src, dst, factor=0.55, contrast=1.06):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return dst
    im = Image.open(src).convert("RGB")
    im = ImageEnhance.Brightness(im).enhance(factor)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im.save(dst, quality=92)
    return dst


def card(slide, x, y, w, h, title, body, num=None, fill=PANEL):
    box(slide, x, y, w, h, fill=fill, line=LINE, radius=True)
    if num:
        tx(slide, num, x + 0.28, y + 0.22, 0.6, 0.3, 10, GOLD, True)
        ty = y + 0.56
    else:
        ty = y + 0.28
    tx(slide, title, x + 0.28, ty, w - 0.56, 0.36, 16, TEXT, True, line=1.05)
    tx(slide, body, x + 0.28, ty + 0.44, w - 0.56, h - (ty - y) - 0.55, 10.5, MUTED, line=1.35)


def code_box(slide, x, y, w, h, lines, size=10):
    box(slide, x, y, w, h, fill=rgb("11161D"), line=LINE)
    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.12), Inches(w - 0.36), Inches(h - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.18
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = ln
        r.font.name = "Consolas"
        r.font.size = Pt(size)
        r.font.color.rgb = rgb("C9D4E2") if not ln.strip().startswith("//") else rgb("6F7C8E")


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def build():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    blank = prs.slide_layouts[6]

    # ---------------------------------------------------------------- 1 cover
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    image_cover(s, ASSETS / "teaser_1920x1080.png", 0, 0, SW, SH)
    notes(s, "안녕하세요. 2026 캡스톤 프로젝트 '3D 기억 박물관' 발표를 시작하겠습니다. "
             "이 프로젝트는 한국 가정의 오래된 생활 물건 여섯 점을 1인칭 3D 전시관으로 옮긴 작품입니다. "
             "오늘은 무엇을 만들었는지보다, 왜 이렇게 만들었고 어디까지 검증했는지를 중심으로 말씀드리겠습니다.")

    # ---------------------------------------------------------------- 2 why
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "01  ·  PROBLEM", 0.75, 0.42)
    tx(s, "전시는 왜\n기억에 남지 않을까", 0.72, 0.85, 6.4, 1.75, 40, TEXT, True, line=1.08)
    tx(s, "설명을 읽는 순간, 전시품은 다시 배경이 된다.\n"
          "관람객은 여섯 개의 물건을 지나치지만, 기억에 남는 것은 한두 개뿐이다.",
       0.75, 2.75, 5.9, 1.2, 15.5, MUTED, line=1.5)
    # three statements
    items = [
        ("01", "보는 전시", "유리 너머의 물건은 감각보다 정보로 남는다."),
        ("02", "걷는 전시", "몸을 움직여 다가갈 때 공간이 기억이 된다."),
        ("03", "다시 걷는 전시", "카메라가 돌아오면, 관람의 흐름도 남는다."),
    ]
    for i, (n, t, b) in enumerate(items):
        y = 4.25 + i * 0.78
        tx(s, n, 0.78, y, 0.5, 0.3, 10, GOLD, True)
        tx(s, t, 1.35, y - 0.02, 1.55, 0.3, 14, TEXT, True)
        tx(s, b, 2.95, y - 0.02, 3.6, 0.55, 10.5, MUTED, line=1.25)
    # image panel
    image_cover(s, darken(ASSETS / "01_hall.jpg", ASSETS / "pptx_hall_dark.jpg", 0.62), 7.15, 0.65, 5.55, 6.0)
    box(s, 7.15, 0.65, 5.55, 6.0, fill=None, line=rgb("3A3325"))
    notes(s, "첫 질문은 '왜 전시관을 3D로 만드는가'였습니다. 전시는 원래 보는 것이지만, "
             "설명을 읽는 순간 물건은 배경으로 밀려납니다. 그래서 이 프로젝트의 목표를 "
             "'정보를 더 잘 보여주는 것'이 아니라 '몸으로 걷는 경험'에 두었습니다.")

    # ---------------------------------------------------------------- 3 overview
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "02  ·  AT A GLANCE", 0.75, 0.42)
    tx(s, "프로젝트 한눈에", 0.72, 0.82, 8.0, 0.65, 32, TEXT, True)
    tx(s, "6개의 전시품, 1인칭 시점, 그리고 다시 돌아오는 카메라.", 0.75, 1.48, 9.0, 0.35, 12.5, MUTED)
    stats = [("6", "전시품", "시계 · 스탠드 · 카메라\n휴대폰 · 주전자 · PC"),
             ("2,274", "C++ lines", "단일 소스 museum.cpp"),
             ("24", "OBJ 모델", "내장 모델러가 생성"),
             ("0", "외부 라이브러리", "Win32 · OpenGL 1.1\nGDI만 사용")]
    for i, (num, label, sub) in enumerate(stats):
        x = 0.7 + i * 3.08
        box(s, x, 2.0, 2.88, 1.55, fill=PANEL, line=LINE)
        tx(s, num, x + 0.2, 2.12, 2.2, 0.55, 28, GOLD2, True, line=1.0)
        tx(s, label, x + 0.2, 2.64, 2.5, 0.25, 9, MUTED, True)
        tx(s, sub, x + 0.2, 2.94, 2.5, 0.5, 8.5, MUTED, line=1.25)
    # three columns
    cols = [
        ("공간", "6개의 받침대와 서재 디오라마.\n어두운 홀과 스포트라이트로 시선을 유도한다."),
        ("상호작용", "마우스 시점 · 클릭 선택 · 정보 카드 ·\n카메라/조명 포커스 · 6개 프리셋."),
        ("검증", "x64/x86 빌드 · 10종 데모 ·\n클릭/포커스/복귀 · 2,274줄 코드 인덱스."),
    ]
    for i, (h, b) in enumerate(cols):
        x = 0.7 + i * 4.12
        tx(s, h, x, 4.15, 1.0, 0.28, 11, GOLD, True)
        rule(s, x, 4.5, 3.4, LINE, 0.012)
        tx(s, b, x, 4.66, 3.55, 1.05, 10.5, MUTED, line=1.4)
    tx(s, "1인 개발 · 기획/모델링/렌더링/UI/문서/발표 100%", 0.7, 6.7, 8.0, 0.25, 8.5, MUTED)
    notes(s, "규모는 크지 않습니다. 2,274줄의 단일 C++ 파일, 24개의 로우폴리 OBJ, 외부 라이브러리 0개입니다. "
             "대신 여섯 전시품, 1인칭 시점, 선택과 포커스, 10종 데모까지 한 흐름으로 묶는 데 집중했습니다. "
             "1인 개발로 전 과정을 수행해 기여도는 100%입니다.")

    # ---------------------------------------------------------------- 4 basic 1
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "03  ·  BASICS 1", 0.75, 0.42)
    tx(s, "걷는 카메라", 0.72, 0.82, 6.0, 0.65, 32, TEXT, True)
    tx(s, "WASD로 이동하고, 마우스로 둘러본다.\n"
          "여섯 개의 프리셋은 관람 동선을 빠르게 바꾼다.",
       0.75, 1.55, 5.4, 0.95, 14, MUTED, line=1.45)
    pts = [
        ("이동", "WASD · Q/E 높이 · Tab 가속\n벽/바닥 충돌로 홀 밖으로 나가지 않는다."),
        ("시점", "yaw/pitch/FOV를 직접 계산해\nglLoadMatrixf()로 OpenGL에 전달."),
        ("프리셋", "입구·측면·시계·서재·회전·와이드\n1~6 키로 즉시 전환."),
    ]
    for i, (h, b) in enumerate(pts):
        y = 2.9 + i * 1.18
        tx(s, "0%d" % (i + 1), 0.78, y, 0.4, 0.25, 9, GOLD, True)
        tx(s, h, 1.3, y - 0.03, 1.1, 0.3, 14, TEXT, True)
        tx(s, b, 2.5, y - 0.03, 3.25, 0.75, 10.2, MUTED, line=1.35)
    code_box(s, 0.75, 6.2, 5.25, 0.72,
             ["gYaw   += dx * 0.005f;",
              "gPitch -= dy * 0.005f;"])
    image_cover(s, darken(ASSETS / "11_mouse.jpg", ASSETS / "pptx_mouse_dark.jpg", 0.62), 6.55, 0.65, 6.1, 6.2)
    box(s, 6.55, 0.65, 6.1, 6.2, fill=None, line=rgb("3A3325"))
    tx(s, "기본 마우스 시점  ·  중앙 점 조준선", 6.75, 6.45, 4.5, 0.25, 8.5, GOLD2)
    notes(s, "기본 기능의 첫 번째는 카메라입니다. 위치와 yaw/pitch/FOV를 직접 들고 있으면서 "
             "매 프레임 lookAt과 perspective 행렬을 만들어 OpenGL에 넘깁니다. "
             "WASD 이동, Q/E 높이, Tab 가속, 여섯 개의 프리셋을 넣어 관람 동선을 빠르게 바꿀 수 있게 했습니다.")

    # ---------------------------------------------------------------- 5 basic 2
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "04  ·  BASICS 2", 0.75, 0.42)
    tx(s, "빛과 재질", 0.72, 0.82, 6.0, 0.65, 32, TEXT, True)
    tx(s, "텍스처 한 장 없이, 코드로 공간의 질감을 만든다.", 0.75, 1.5, 8.5, 0.35, 13, MUTED)
    imgs = [("03_clock.jpg", "절차적 텍스처", "256×256 RGB · LCGL 노이즈"),
            ("06_rotation.jpg", "42° 자동 회전", "받침대는 고정, 전시품만 회전"),
            ("01_hall.jpg", "LIGHT0 + 7 spots", "필 라이트 + 전시품별 스포트라이트")]
    for i, (fn, t, b) in enumerate(imgs):
        x = 0.7 + i * 4.1
        image_cover(s, darken(ASSETS / fn, ASSETS / ("pptx_" + fn), 0.72), x, 2.05, 3.8, 2.14)
        box(s, x, 2.05, 3.8, 2.14, fill=None, line=rgb("3A3325"))
        tx(s, t, x, 4.33, 3.7, 0.28, 12, TEXT, True)
        tx(s, b, x, 4.65, 3.7, 0.3, 9.5, MUTED)
    tx(s, "바닥·벽·나무 텍스처는 코드가 픽셀을 만들고, 업로드 후 GL_REPEAT로 타일링한다.\n"
          "스포트라이트는 전시품마다 하나씩 두고, 선택 시 그 빛만 좁고 밝게 바꾼다.",
       0.75, 5.55, 11.9, 0.85, 11.5, MUTED, line=1.45)
    notes(s, "두 번째 기본 기능은 조명과 재질입니다. 외부 이미지 없이 256x256 텍스처를 코드로 생성하고, "
             "LIGHT0 필 라이트와 일곱 개의 스포트라이트로 공간을 구성했습니다. "
             "전시품은 42도씩 자동 회전하지만 받침대는 고정해, 물건만 살아 움직이는 느낌을 냅니다.")

    # ---------------------------------------------------------------- 6 pipeline
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "05  ·  PIPELINE", 0.75, 0.42)
    tx(s, "자산 파이프라인", 0.72, 0.82, 8.0, 0.65, 32, TEXT, True)
    tx(s, "실행할 때 모델이 없으면, 코드가 모델을 만들고 OBJ로 저장한 뒤 다시 읽는다.",
       0.75, 1.5, 11.0, 0.35, 12.5, MUTED)
    image_cover(s, PIPE, 0.8, 2.0, 11.75, 3.35)
    # steps
    steps = [("01", "내장 모델러", "정점/노멀/UV를 코드로 생성"),
             ("02", "OBJ 저장", "models/ 폴더에 24개 파일"),
             ("03", "임포터", "loadOBJ() → gMeshes[24]"),
             ("04", "렌더", "glDrawElements + 조명/재질")]
    for i, (n, t, b) in enumerate(steps):
        x = 0.8 + i * 2.95
        tx(s, n, x, 5.65, 0.4, 0.25, 9, GOLD, True)
        tx(s, t, x + 0.4, 5.62, 1.8, 0.28, 11, TEXT, True)
        tx(s, b, x + 0.4, 5.95, 2.35, 0.45, 8.8, MUTED, line=1.3)
    tx(s, "외부 에셋 0개  ·  바이너리 에셋 없이 소스만으로 재현 가능", 0.8, 6.65, 10.5, 0.25, 8.5, GOLD2)
    notes(s, "세 번째 기본 기능은 자산 파이프라인입니다. 실행 시 models 폴더에 OBJ가 없으면 "
             "내장 모델러가 24개 모델을 생성해 저장하고, 다시 loadOBJ로 읽어 gMeshes에 올립니다. "
             "외부 에셋이 0개라 저장소만 받아도 그대로 재현된다는 점이 이 구조의 장점입니다.")

    # ---------------------------------------------------------------- 7 feature 1
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "06  ·  ADVANCED 1", 0.75, 0.42)
    tx(s, "클릭하면,\n전시가 열린다", 0.72, 0.85, 5.0, 1.65, 31, TEXT, True, line=1.1)
    tx(s, "한 번의 클릭이 카드·카메라·조명·링을\n동시에 깨운다.",
       0.75, 2.65, 4.3, 0.8, 13.5, MUTED, line=1.4)
    flow = [("01", "선택", "레이 피킹으로 전시품 판별"),
            ("02", "정보", "이름·시대·설명 카드"),
            ("03", "포커스", "0.85초 카메라 이동"),
            ("04", "조명", "선택 스팟만 좁고 밝게"),
            ("05", "복귀", "빈 곳/ESC로 원위치")]
    for i, (n, t, b) in enumerate(flow):
        y = 3.55 + i * 0.6
        tx(s, n, 0.78, y, 0.4, 0.22, 8.5, GOLD, True)
        tx(s, t, 1.28, y - 0.02, 0.85, 0.24, 11, TEXT, True)
        tx(s, b, 2.18, y - 0.02, 2.4, 0.28, 8.8, MUTED)
    # images
    image_cover(s, darken(ASSETS / "01_hall.jpg", ASSETS / "pptx_before.jpg", 0.82), 5.15, 0.8, 3.85, 2.0)
    image_cover(s, ASSETS / "09_clock_focus.jpg", 5.15, 3.2, 3.85, 2.0)
    box(s, 5.15, 0.8, 3.85, 2.0, fill=None, line=rgb("3A3325"))
    box(s, 5.15, 3.2, 3.85, 2.0, fill=None, line=rgb("3A3325"))
    tx(s, "선택 전  ·  전체 홀", 5.3, 2.86, 3.5, 0.22, 8, GOLD2)
    tx(s, "선택 후  ·  카드 + 포커스", 5.3, 5.26, 3.5, 0.22, 8, GOLD2)
    # right panel numbers
    box(s, 9.35, 0.8, 3.3, 2.35, fill=PANEL, line=LINE)
    tx(s, "2.05 m", 9.6, 0.95, 2.4, 0.4, 24, GOLD2, True)
    tx(s, "포커스 카메라 거리", 9.6, 1.42, 2.4, 0.25, 8.5, MUTED)
    tx(s, "35°", 9.6, 1.82, 1.3, 0.4, 24, GOLD2, True)
    tx(s, "좁아진 FOV", 10.7, 1.9, 1.6, 0.25, 8.5, MUTED)
    tx(s, "0.26", 9.6, 2.42, 1.3, 0.4, 22, GOLD2, True)
    tx(s, "선택 재질 emission", 10.4, 2.5, 2.0, 0.25, 8.5, MUTED)
    tx(s, "카메라가 움직여도 정보 카드는\n화면 왼쪽에 고정된다.\n"
          "카드 클릭은 선택으로 오인하지 않는다.",
       9.35, 3.45, 3.4, 1.1, 9.8, MUTED, line=1.4)
    notes(s, "첫 번째 추가 기능은 전시품 탐색입니다. 클릭하면 레이 피킹으로 물건을 찾고, "
             "정보 카드가 뜨면서 카메라가 2.05미터 앞 3/4 각도로 0.85초 동안 이동합니다. "
             "동시에 선택된 스포트라이트만 좁아지고 밝아지며, 받침대에 금색 링이 생깁니다. "
             "빈 곳을 클릭하거나 ESC를 누르면 원래 카메라로 돌아옵니다.")

    # ---------------------------------------------------------------- 8 feature 2
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "07  ·  ADVANCED 2", 0.75, 0.42)
    tx(s, "게임처럼\n걷는 시점", 0.72, 0.85, 5.0, 1.65, 31, TEXT, True, line=1.1)
    tx(s, "커서를 숨기고 중앙에 고정한다.\n중앙에서 벗어난 거리만큼 yaw/pitch가 돈다.",
       0.75, 2.65, 5.2, 0.85, 13, MUTED, line=1.45)
    # mode cards
    box(s, 0.75, 3.75, 2.45, 1.0, fill=PANEL, line=LINE)
    tx(s, "기본", 0.95, 3.88, 0.8, 0.22, 9, GOLD, True)
    tx(s, "마우스 이동 = 시점", 0.95, 4.15, 2.0, 0.25, 10.5, TEXT, True)
    box(s, 3.35, 3.75, 2.45, 1.0, fill=PANEL, line=LINE)
    tx(s, "M 키", 3.55, 3.88, 0.8, 0.22, 9, GOLD, True)
    tx(s, "자유 커서 = 클릭", 3.55, 4.15, 2.0, 0.25, 10.5, TEXT, True)
    tx(s, "점 조준선이 선택 지점이 되고,\nM으로 자유 커서와 언제든 전환한다.",
       0.75, 5.1, 4.9, 0.7, 10.5, MUTED, line=1.4)
    code_box(s, 0.75, 5.95, 4.9, 0.95,
             ["gYaw   += dx * 0.005f;",
              "gPitch  = clampf(gPitch, -1.15f, 1.15f);",
              "SetCursorPos(center.x, center.y);"], 9)
    image_cover(s, ASSETS / "12_mouse_focus.jpg", 6.35, 0.7, 6.3, 5.9)
    box(s, 6.35, 0.7, 6.3, 5.9, fill=None, line=rgb("3A3325"))
    notes(s, "두 번째 추가 기능은 게임형 마우스 시점입니다. 커서를 중앙에 고정하고, "
             "중앙에서 벗어난 거리만큼 yaw와 pitch를 갱신합니다. "
             "SetCursorPos가 실패하는 경우를 대비해 마지막 좌표를 비교해 같은 오프셋이 누적되지 않게 했습니다. "
             "M 키로 자유 커서로 전환하면 기존 드래그 방식과 카드 클릭을 그대로 쓸 수 있습니다.")

    # ---------------------------------------------------------------- 9 challenges
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "08  ·  ENGINEERING", 0.75, 0.42)
    tx(s, "기술적 도전", 0.72, 0.82, 8.0, 0.65, 32, TEXT, True)
    tx(s, "기능 하나가 아니라, 서로 다른 네 개의 문제를 풀어야 했다.", 0.75, 1.5, 11.0, 0.35, 12.5, MUTED)
    challenges = [
        ("01", "GDI → OpenGL", "GDI DIB는 top-down·BGRA,\nOpenGL은 bottom-up·RGB.\nV좌표와 채널을 직접 뒤집었다."),
        ("02", "레이 피킹", "클릭 좌표 → NDC → 카메라 기저\n→ 월드 레이. 6개 구와 교차해\n가장 가까운 전시품을 고른다."),
        ("03", "카메라 · 조명 보간", "0.85초 smoothstep 이동.\nyaw는 180° 이상이면\n짧은 방향으로 정규화."),
        ("04", "커서 고정", "SetCursorPos 실패 시\n같은 오프셋이 누적되는 문제.\n마지막 좌표 비교로 차단."),
    ]
    for i, (n, t, b) in enumerate(challenges):
        x = 0.75 + (i % 2) * 6.0
        y = 1.95 + (i // 2) * 2.35
        box(s, x, y, 5.65, 2.05, fill=PANEL, line=LINE)
        tx(s, n, x + 0.25, y + 0.2, 0.4, 0.22, 8.5, GOLD, True)
        tx(s, t, x + 0.7, y + 0.17, 4.5, 0.32, 14.5, TEXT, True)
        tx(s, b, x + 0.25, y + 0.68, 5.1, 1.1, 9.8, MUTED, line=1.4)
    tx(s, "각 기능은 독립적으로 테스트할 수 있게 함수와 상태를 분리했다.", 0.75, 6.7, 10.5, 0.25, 9, GOLD2)
    notes(s, "이 프로젝트에서 어려웠던 것은 기능 자체보다 경계였습니다. "
             "GDI 카드와 OpenGL의 좌표계가 다르고, 클릭 좌표를 월드 레이로 바꿔야 하고, "
             "카메라와 조명을 같은 시간축으로 보간해야 하고, 커서 고정이 실패할 때의 예외까지 처리해야 했습니다. "
             "네 문제를 각각 분리해 구현한 것이 이 프로젝트의 기술적 핵심입니다.")

    # ---------------------------------------------------------------- 10 verification
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "09  ·  VERIFICATION", 0.75, 0.42)
    tx(s, "검증", 0.72, 0.82, 4.0, 0.65, 32, TEXT, True)
    tx(s, "빌드·데모·클릭·포커스 복귀까지 같은 소스에서 확인했다.", 0.75, 1.5, 10.5, 0.35, 12, MUTED)
    rows = [("x64 / x86 빌드", "통과", "MSVC v143 · /MT"),
            ("10종 데모", "10 PNG + 10 BMP", "stderr 없음"),
            ("클릭 → 카드 → 포커스", "통과", "카메라·조명·링 동시"),
            ("빈 곳 클릭 → 복귀", "통과", "원래 시점 복원"),
            ("마우스 시점", "전면 창에서 동작", "백그라운드 자동화 제한")]
    # table
    tbl_shape = s.shapes.add_table(len(rows) + 1, 3, Inches(0.75), Inches(2.0),
                                   Inches(7.5), Inches(3.55))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.9)
    tbl.columns[1].width = Inches(2.35)
    tbl.columns[2].width = Inches(2.25)
    headers = ["항목", "결과", "비고"]
    for j, h in enumerate(headers):
        c = tbl.cell(0, j)
        c.text = h
        c.fill.solid(); c.fill.fore_color.rgb = rgb("1B222C")
        p = c.text_frame.paragraphs[0]
        p.font.name = FONT; p.font.size = Pt(9.5); p.font.bold = True
        p.font.color.rgb = GOLD2
        c.margin_left = Inches(0.08); c.margin_right = Inches(0.06)
        c.margin_top = Inches(0.04); c.margin_bottom = Inches(0.04)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.text = val
            c.fill.solid(); c.fill.fore_color.rgb = PANEL if i % 2 else rgb("121821")
            p = c.text_frame.paragraphs[0]
            p.font.name = FONT; p.font.size = Pt(8.8)
            p.font.color.rgb = TEXT if j == 0 else (GREEN if j == 1 and "통과" in val else MUTED)
            p.font.bold = (j == 0)
            c.margin_left = Inches(0.08); c.margin_right = Inches(0.05)
            c.margin_top = Inches(0.04); c.margin_bottom = Inches(0.04)
    # thumbnails 2x2
    thumbs = [("09_clock_focus.jpg", "포커스"), ("10_camera_focus.jpg", "다른 전시품"),
              ("12_mouse_focus.jpg", "마우스 시점"), ("01_hall.jpg", "전체 홀")]
    for i, (fn, lab) in enumerate(thumbs):
        x = 8.65 + (i % 2) * 2.15
        y = 1.95 + (i // 2) * 2.15
        image_cover(s, ASSETS / fn, x, y, 1.95, 1.55)
        box(s, x, y, 1.95, 1.55, fill=None, line=rgb("3A3325"))
        tx(s, lab, x, y + 1.6, 1.9, 0.22, 7.5, MUTED, align=PP_ALIGN.CENTER)
    tx(s, "자동화 한계: 백그라운드 프로세스에서는 SetCursorPos가 거부되어\n"
          "마우스 회전은 전면 창에서만 검증했다. 이 한계도 문서에 기록했다.",
       0.75, 6.0, 7.5, 0.6, 8.8, MUTED, line=1.35)
    notes(s, "검증은 네 가지로 나눴습니다. x64와 x86 빌드, 10종 데모 렌더링, 클릭 후 카드와 포커스, "
             "빈 곳 클릭으로 복귀. 모두 같은 소스에서 통과했습니다. "
             "마우스 시점은 전면 창에서는 동작하지만, 백그라운드 자동화에서는 SetCursorPos가 거부되어 "
             "그 부분만 수동 확인으로 남겼습니다. 이 한계도 문서에 솔직하게 적었습니다.")

    # ---------------------------------------------------------------- 11 lessons
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    kicker(s, "10  ·  REFLECTION", 0.75, 0.42)
    tx(s, "배운 점과 아쉬운 점", 0.72, 0.82, 8.0, 0.65, 32, TEXT, True)
    tx(s, "완성도는 기능의 개수가 아니라, 기능 사이의 연결에서 나온다.", 0.75, 1.5, 11.0, 0.35, 12.5, MUTED)
    # learned
    tx(s, "배운 점", 0.75, 2.05, 2.0, 0.3, 12, GOLD, True)
    rule(s, 0.75, 2.4, 5.5, LINE, 0.012)
    learned = ["고정 파이프라인에서도 행렬을 직접 제어하면 원하는 카메라를 만들 수 있다.",
               "GDI와 OpenGL의 좌표계·픽셀 순서 차이를 몸으로 이해했다.",
               "‘언제 그릴 것인가’를 분리하면 카드와 3D를 같은 화면에 안정적으로 얹을 수 있다.",
               "입력은 항상 예외가 있다. 포커스, 드래그, 클릭 경계를 먼저 설계해야 한다."]
    for i, t in enumerate(learned):
        y = 2.55 + i * 0.85
        tx(s, "—", 0.75, y, 0.3, 0.25, 10, GOLD, True)
        tx(s, t, 1.1, y - 0.02, 5.0, 0.7, 10.2, MUTED, line=1.35)
    # limits
    tx(s, "아쉬운 점", 6.75, 2.05, 2.0, 0.3, 12, GOLD, True)
    rule(s, 6.75, 2.4, 5.5, LINE, 0.012)
    limits = ["모델이 단순해 첫 화면에서 ‘프로토타입’처럼 보일 수 있다.",
              "빈 벽과 검은 액자가 많아 공간의 밀도가 낮다.",
              "마우스 시점의 실제 회전을 자동 테스트하지 못했다.",
              "사운드·관람 가이드·전시 순서가 없어 ‘전시 연출’은 아직 약하다."]
    for i, t in enumerate(limits):
        y = 2.55 + i * 0.85
        tx(s, "—", 6.75, y, 0.3, 0.25, 10, GOLD, True)
        tx(s, t, 7.1, y - 0.02, 5.0, 0.7, 10.2, MUTED, line=1.35)
    # next
    box(s, 0.75, 6.05, 11.8, 0.62, fill=PANEL, line=LINE)
    tx(s, "다음 단계  ·  3개 히어로 전시품 디테일 → 벽 라벨/카펫/식물 → 10초 인트로/자동 투어 → OpenGL 2.0 셰이더",
       0.95, 6.18, 11.3, 0.3, 9.2, GOLD2)
    notes(s, "배운 점은 네 가지입니다. 행렬을 직접 다루는 힘, GDI와 OpenGL의 경계, 그리기 순서의 중요성, "
             "입력 예외 처리입니다. 아쉬운 점은 모델의 디테일과 공간의 밀도, 그리고 마우스 회전의 자동 검증입니다. "
             "다음 단계는 기능을 더 넣는 것이 아니라, 히어로 전시품과 공간 연출을 보강하는 것입니다.")

    # ---------------------------------------------------------------- 12 closing
    s = prs.slides.add_slide(blank)
    set_bg(s, BG)
    image_cover(s, darken(ASSETS / "01_hall.jpg", ASSETS / "pptx_closing.jpg", 0.38, 1.08), 0, 0, SW, SH)
    box(s, 0, 4.55, SW, 2.95, fill=rgb("0C1016"))
    kicker(s, "11  ·  CLOSING", 0.75, 5.0)
    tx(s, "기억은 설명이 아니라,\n경험으로 남는다.", 0.72, 5.25, 8.0, 1.15, 30, TEXT, True, line=1.2)
    tx(s, "3D 기억 박물관  ·  museum.cpp 2,274 lines  ·  외부 라이브러리 0", 0.75, 6.55, 7.6, 0.3, 9, MUTED)
    tx(s, "github.com/zrenhua101-gif/3d-memory-museum", 8.35, 6.55, 4.2, 0.3, 9, GOLD2, align=PP_ALIGN.RIGHT)
    tx(s, "감사합니다", 0.75, 6.95, 3.0, 0.3, 11, GOLD, True)
    notes(s, "마지막으로, 이 프로젝트가 말하고 싶은 것은 하나입니다. "
             "기억은 설명보다 경험에 가깝다는 것. 여섯 개의 물건을 클릭하고, 가까이 가고, 다시 돌아오는 "
             "짧은 경험이 전시를 기억하게 만든다고 믿었습니다. 감사합니다.")

    prs.save(OUT)
    print("saved", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
