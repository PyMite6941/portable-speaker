"""
Builds the printable manual:  python3 docs/manual/build_manual.py
Reads docs/manual/MANUAL.md, writes docs/DeskSpeaker_Manual.pdf (and copies the pictures into docs/img/).
Needs: pip install reportlab

It understands a small part of Markdown, enough for the manual:
  # / ## headings, paragraphs, - lists, 1. lists, | tables |, ![picture](path), **bold**, `code`,
  and a line ---pagebreak--- for a new page.
"""
import os, re, shutil
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
                                PageBreak, ListFlowable, ListItem, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
ROOT = os.path.dirname(DOCS)
OUT = os.path.join(DOCS, "DeskSpeaker_Manual.pdf")

# House colours (docs/STYLE.md)
ORANGE = colors.Color(240 / 255, 110 / 255, 30 / 255)
GREY = colors.Color(200 / 255, 197 / 255, 192 / 255)
DARK = colors.Color(34 / 255, 34 / 255, 34 / 255)
PAPER = colors.Color(246 / 255, 244 / 255, 240 / 255)

# Pictures the manual and the website use, copied from where the scripts make them
PICTURES = {"preview.png": "case/preview.png", "schematic.png": "hardware/schematic.png",
            "schematic_dc.png": "hardware/schematic_dc.png"}

def copy_pictures():
    os.makedirs(os.path.join(DOCS, "img"), exist_ok=True)
    for name, src in PICTURES.items():
        shutil.copyfile(os.path.join(ROOT, src), os.path.join(DOCS, "img", name))

def fonts():
    """DejaVu Sans has the ฿ sign and Ω. Fall back to Helvetica if it isn't installed."""
    base = "/usr/share/fonts/truetype/dejavu/"
    try:
        pdfmetrics.registerFont(TTFont("Body", base + "DejaVuSans.ttf"))
        pdfmetrics.registerFont(TTFont("Body-Bold", base + "DejaVuSans-Bold.ttf"))
        pdfmetrics.registerFont(TTFont("Mono", base + "DejaVuSansMono.ttf"))
        from reportlab.lib.fonts import addMapping
        addMapping("Body", 0, 0, "Body"); addMapping("Body", 1, 0, "Body-Bold")
        return "Body", "Body-Bold", "Mono", True
    except Exception:
        return "Helvetica", "Helvetica-Bold", "Courier", False

BODY, BOLD, MONO, UNICODE = fonts()
S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=34, leading=40, textColor=DARK, spaceAfter=4),
    "subtitle": ParagraphStyle("subtitle", fontName=BODY, fontSize=16, leading=20, textColor=ORANGE, spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=17, leading=22, textColor=DARK, spaceBefore=10, spaceAfter=6),
    "body": ParagraphStyle("body", fontName=BODY, fontSize=10, leading=14.5, textColor=DARK, spaceAfter=6),
    "cell": ParagraphStyle("cell", fontName=BODY, fontSize=8.8, leading=11.5, textColor=DARK),
    "cellhead": ParagraphStyle("cellhead", fontName=BOLD, fontSize=8.8, leading=11.5, textColor=colors.white),
}

def inline(text):
    """Markdown bits inside a line -> reportlab's mini HTML."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if not UNICODE:
        text = text.replace("฿", "THB ")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", rf'<font face="{MONO}">\1</font>', text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r"\1 (\2)", text)
    return text

def table(lines, width):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]   # drop the |---| row
    cols = max(len(r) for r in rows)
    data = []
    for i, r in enumerate(rows):
        r += [""] * (cols - len(r))
        data.append([Paragraph(inline(c), S["cellhead"] if i == 0 else S["cell"]) for c in r])
    t = Table(data, colWidths=[width / cols] * cols, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ORANGE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PAPER]),
        ("GRID", (0, 0), (-1, -1), 0.4, GREY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t

def picture(path, width, max_h, sideways=False):
    """A picture scaled to fit. sideways=True turns a wide drawing (a schematic) to fill a whole page."""
    from PIL import Image as PILImage
    full = os.path.normpath(os.path.join(HERE, path))
    if sideways:
        turned = os.path.join(HERE, ".turned_" + os.path.basename(full))
        PILImage.open(full).rotate(90, expand=True).save(turned)
        full = turned
    w, h = PILImage.open(full).size
    scale = min(width / w, max_h / h)
    return Image(full, w * scale, h * scale)

def build():
    copy_pictures()
    src = open(os.path.join(HERE, "MANUAL.md"), encoding="utf-8").read().splitlines()
    page_w, page_h = A4
    width = page_w - 36 * mm
    story, para, i, first_h1 = [], [], 0, True

    def flush():
        if para:
            story.append(Paragraph(inline(" ".join(para)), S["body"]))
            para.clear()

    while i < len(src):
        line = src[i]
        s = line.strip()
        if s == "---pagebreak---":
            flush(); story.append(PageBreak())
        elif s.startswith("## "):
            flush(); story.append(Paragraph(inline(s[3:]), S["subtitle"]))
        elif s.startswith("# "):
            flush()
            story.append(Paragraph(inline(s[2:]), S["title"] if first_h1 else S["h1"]))
            first_h1 = False
        elif s.startswith("!["):
            flush()
            m = re.match(r"!\[(.*?)\]\((.+?)\)", s)
            story.append(Spacer(1, 4))
            sideways = "sideways" in m.group(1)
            story.append(picture(m.group(2), width, page_h * (0.78 if sideways else 0.42), sideways))
            story.append(Spacer(1, 6))
        elif s.startswith("|"):
            flush()
            block = []
            while i < len(src) and src[i].strip().startswith("|"):
                block.append(src[i]); i += 1
            story.append(table(block, width)); story.append(Spacer(1, 8))
            continue
        elif re.match(r"(- |\d+\. )", s):
            flush()
            numbered = bool(re.match(r"\d+\. ", s))
            items = []
            while i < len(src) and src[i].strip():
                t = src[i].strip()
                if re.match(r"(- |\d+\. )", t):
                    items.append(re.sub(r"^(- |\d+\. )", "", t))
                else:
                    items[-1] += " " + t                 # an item that wraps onto the next line
                i += 1
            story.append(ListFlowable([ListItem(Paragraph(inline(t), S["body"]), leftIndent=12) for t in items],
                                      bulletType="1" if numbered else "bullet", bulletColor=ORANGE,
                                      bulletFontName=BOLD, leftIndent=14, bulletFontSize=9))
            continue
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()

    def decorate(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(ORANGE)
        canvas.rect(0, page_h - 6 * mm, 40 * mm, 6 * mm, stroke=0, fill=1)      # small orange tab, like the screen
        canvas.setStrokeColor(GREY)
        canvas.line(18 * mm, 14 * mm, page_w - 18 * mm, 14 * mm)
        canvas.setFont(BODY, 8); canvas.setFillColor(DARK)
        canvas.drawString(18 * mm, 9 * mm, "Desk Speaker manual, v0.3")
        canvas.drawRightString(page_w - 18 * mm, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=20 * mm, title="Desk Speaker manual", author="portable-speaker")
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    print("wrote", os.path.relpath(OUT, ROOT))

if __name__ == "__main__":
    build()
