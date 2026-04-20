"""
Generate a 6-page mobile-portrait flyer PDF for CS Workspace, matching the
SafeTalk flyer's layout/aesthetic (dark navy background, monospace headers,
colored accents, cards).

Run:  .venv/bin/python scripts/build_flyer.py
Output: /home/samandar/Documents/CS_Workspace_Flyer.pdf
"""
from reportlab.lib.pagesizes import portrait
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Mobile portrait dimensions matching SafeTalk flyer (~390x820 css px ≈ 103x217mm)
PAGE_W, PAGE_H = 103 * mm, 217 * mm

# Colour palette
BG        = HexColor("#0b1220")       # deep navy, page background
BG_CARD   = HexColor("#121a2c")       # slightly lighter card
BG_SOFT   = HexColor("#0f172a")
ACCENT_B  = HexColor("#2e7fff")       # primary blue
ACCENT_G  = HexColor("#28c76f")       # accent green
ACCENT_R  = HexColor("#ef5a5a")       # accent red
ACCENT_Y  = HexColor("#f5c542")       # yellow
ACCENT_C  = HexColor("#18d0c3")       # cyan / teal
TEXT_W    = HexColor("#e6edf6")
TEXT_M    = HexColor("#9aa5b8")
BORDER    = HexColor("#1e2a44")

# Fonts — fall back to Helvetica if custom not available
F_MONO = "Courier-Bold"     # pseudo pixel/mono for headers
F_BOLD = "Helvetica-Bold"
F_REG  = "Helvetica"


def rect(c, x, y, w, h, fill, stroke=None, r=3):
    c.setFillColor(fill)
    c.setStrokeColor(stroke or fill)
    c.setLineWidth(0.6)
    c.roundRect(x, y, w, h, r * mm, stroke=1 if stroke else 0, fill=1)


def header_mono(c, x, y, text, size=9, color=ACCENT_B):
    c.setFillColor(color)
    c.setFont(F_MONO, size)
    # letter-spaced to mimic pixel-font kerning
    spaced = " ".join(list(text.upper()))
    c.drawString(x, y, spaced)


def text_block(c, x, y, text, size=9, color=TEXT_W, font=F_REG, max_w=95 * mm, line_h=4.4 * mm):
    """Simple word-wrap text renderer. Returns y after block."""
    c.setFillColor(color)
    c.setFont(font, size)
    words = text.split()
    line = ""
    for w in words:
        test = (line + " " + w).strip()
        if c.stringWidth(test, font, size) > max_w and line:
            c.drawString(x, y, line)
            y -= line_h
            line = w
        else:
            line = test
    if line:
        c.drawString(x, y, line)
        y -= line_h
    return y


def draw_bg(c):
    c.setFillColor(BG)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)


def draw_logo(c, cx, cy, r=11 * mm):
    """Shield with check mark."""
    # outer shield
    c.setFillColor(HexColor("#0b3fb5"))
    c.setStrokeColor(HexColor("#1e55d4"))
    path = c.beginPath()
    path.moveTo(cx - r, cy + r * 0.9)
    path.lineTo(cx - r, cy - r * 0.3)
    path.curveTo(cx - r, cy - r * 1.2, cx, cy - r * 1.4, cx, cy - r * 1.4)
    path.curveTo(cx, cy - r * 1.4, cx + r, cy - r * 1.2, cx + r, cy - r * 0.3)
    path.lineTo(cx + r, cy + r * 0.9)
    path.close()
    c.drawPath(path, stroke=1, fill=1)
    # check mark
    c.setStrokeColor(HexColor("#ffffff"))
    c.setLineWidth(2.2)
    c.line(cx - r * 0.45, cy + r * 0.05, cx - r * 0.08, cy - r * 0.35)
    c.line(cx - r * 0.08, cy - r * 0.35, cx + r * 0.5, cy + r * 0.45)


# ── PAGE 1 — TITLE ────────────────────────────────────────────────────────────
def page_title(c):
    draw_bg(c)
    draw_logo(c, PAGE_W / 2, PAGE_H - 55 * mm, r=13 * mm)

    # Brand
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 28)
    txt = "CS"
    w1 = c.stringWidth(txt, F_BOLD, 28)
    c.setFillColor(ACCENT_G)
    w2 = c.stringWidth("WORKSPACE", F_BOLD, 28)
    total = w1 + 3 * mm + w2
    x0 = (PAGE_W - total) / 2
    c.setFillColor(TEXT_W)
    c.drawString(x0, PAGE_H - 88 * mm, "CS")
    c.setFillColor(ACCENT_G)
    c.drawString(x0 + w1 + 3 * mm, PAGE_H - 88 * mm, "WORKSPACE")

    # Tagline
    c.setFillColor(TEXT_M)
    c.setFont(F_MONO, 7)
    tag = "A M A L I Y   K I B E R X A V F S I Z L I K"
    tw = c.stringWidth(tag, F_MONO, 7)
    c.drawString((PAGE_W - tw) / 2, PAGE_H - 97 * mm, tag)

    # Main statement
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 15)
    line1 = "Kiberxavfsizlikni..."
    w = c.stringWidth(line1, F_BOLD, 15)
    c.drawString((PAGE_W - w) / 2, PAGE_H - 125 * mm, line1)

    c.setFont(F_BOLD, 15)
    l2a = "o'qimang — "
    l2b = "amalda o'rganing"
    wa = c.stringWidth(l2a, F_BOLD, 15)
    wb = c.stringWidth(l2b, F_BOLD, 15)
    x0 = (PAGE_W - wa - wb) / 2
    c.setFillColor(TEXT_W)
    c.drawString(x0, PAGE_H - 138 * mm, l2a)
    c.setFillColor(ACCENT_G)
    c.drawString(x0 + wa, PAGE_H - 138 * mm, l2b)

    # Body
    y = PAGE_H - 160 * mm
    body = (
        "CS Workspace har bir foydalanuvchiga alohida, "
        "izolyatsiyalangan Wazuh SIEM laboratoriyasini "
        "brauzer orqali taqdim etadi."
    )
    y = text_block(c, 6 * mm, y, body, size=9, color=TEXT_M, max_w=91 * mm)

    y -= 4 * mm
    c.setFillColor(ACCENT_B)
    c.setFont(F_BOLD, 10)
    tail = "Real hujumlar — haqiqiy detektsiya — amaliy tajriba."
    tw = c.stringWidth(tail, F_BOLD, 10)
    c.drawString((PAGE_W - tw) / 2, y, tail)


# ── PAGE 2 — PROBLEM ─────────────────────────────────────────────────────────
def page_problem(c):
    draw_bg(c)
    # Top header
    c.setFillColor(ACCENT_R)
    c.setFont(F_BOLD, 11)
    c.drawString(6 * mm, PAGE_H - 14 * mm, "⚠  BUGUNGI HOLAT")
    header_mono(c, 6 * mm, PAGE_H - 22 * mm, "AMALIY TAJRIBA", 10, ACCENT_R)
    c.setFillColor(TEXT_M)
    c.setFont(F_MONO, 7)
    c.drawString(6 * mm, PAGE_H - 28 * mm,
                 "N A Z A R I Y D A N   U Z I L G A N")

    bullets = [
        ("📚", "Universitetlarda ",
         "nazariya ko'p, ",
         "amaliy SIEM labi yo'q.", ACCENT_Y),
        ("💻", "Wazuh/Splunk ",
         "o'rnatish qimmat va murakkab ",
         "— har talaba uchun alohida server.", ACCENT_B),
        ("🎯", "Haqiqiy hujum simulyatsiyasi ",
         "yaratish ",
         "ko'p vaqt va resurs talab qiladi.", ACCENT_R),
        ("🎓", "Natija: bitiruvchilar ",
         "SOC analitik ",
         "rolini tayyor bo'lmagan holatda boshlaydilar.", ACCENT_G),
    ]
    y = PAGE_H - 42 * mm
    for icon, a, b, ccol, col in bullets:
        rect(c, 5 * mm, y - 18 * mm, 93 * mm, 18 * mm, BG_CARD, BORDER, r=2)
        c.setFillColor(col)
        c.setFont(F_BOLD, 12)
        c.drawString(9 * mm, y - 9 * mm, icon)
        # First line of text
        c.setFillColor(TEXT_W)
        c.setFont(F_REG, 9)
        c.drawString(18 * mm, y - 8 * mm, a)
        w = c.stringWidth(a, F_REG, 9)
        c.setFillColor(col)
        c.setFont(F_BOLD, 9)
        c.drawString(18 * mm + w, y - 8 * mm, b)
        w2 = c.stringWidth(b, F_BOLD, 9)
        c.setFillColor(TEXT_W)
        c.setFont(F_REG, 9)
        c.drawString(18 * mm + w + w2, y - 8 * mm, ccol[:40])
        # overflow handling — second line
        c.drawString(18 * mm, y - 14 * mm, ccol[40:])
        y -= 22 * mm

    # Natija
    header_mono(c, 6 * mm, y - 6 * mm, "NATIJASI", 9, TEXT_W)
    y -= 14 * mm
    # Three consequence cards
    cards = [
        ("💰", "Bozor tanqisligi", "SOC analitik yetishmaydi", ACCENT_Y),
        ("🛡", "Past himoya", "kompaniyalar zaif qolmoqda", ACCENT_B),
        ("🦠", "Ko'p buzilish", "har yili rekord CVElar", ACCENT_R),
    ]
    cw = 28 * mm
    gap = 2.5 * mm
    start_x = (PAGE_W - (3 * cw + 2 * gap)) / 2
    for i, (ic, t, s, col) in enumerate(cards):
        x = start_x + i * (cw + gap)
        rect(c, x, y - 22 * mm, cw, 22 * mm, BG_CARD, BORDER, r=2)
        c.setFillColor(col)
        c.setFont(F_BOLD, 14)
        c.drawCentredString(x + cw / 2, y - 9 * mm, ic)
        c.setFillColor(TEXT_W)
        c.setFont(F_BOLD, 7)
        c.drawCentredString(x + cw / 2, y - 15 * mm, t)
        c.setFillColor(TEXT_M)
        c.setFont(F_REG, 6)
        c.drawCentredString(x + cw / 2, y - 19 * mm, s)

    # Bottom bar
    y -= 30 * mm
    rect(c, 5 * mm, y - 15 * mm, 93 * mm, 15 * mm, HexColor("#2a0b0b"), ACCENT_R, r=2)
    c.setFillColor(ACCENT_R)
    c.setFont(F_BOLD, 10)
    c.drawString(8 * mm, y - 6 * mm, "❗ Asosiy muammo:")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 8)
    c.drawString(8 * mm, y - 11 * mm, "Nazariya bor, ammo amaliy tajribaga")
    c.drawString(8 * mm, y - 14 * mm, "ishlatib ko'rish muhiti yetishmaydi.")


# ── PAGE 3 — SOLUTION ────────────────────────────────────────────────────────
def page_solution(c):
    draw_bg(c)
    header_mono(c, 6 * mm, PAGE_H - 14 * mm, "YECHIM", 10, ACCENT_B)
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 14)
    c.drawString(6 * mm, PAGE_H - 22 * mm, "CS WORKSPACE —")
    c.setFillColor(TEXT_M)
    c.setFont(F_MONO, 7)
    c.drawString(6 * mm, PAGE_H - 28 * mm,
                 "S I Z N I N G   S I E M   L A B O R A T O R I Y A N G I Z")

    features = [
        ("📦", ACCENT_B, "Brauzer orqali kirish",
         "— hech qanday o'rnatish yo'q. Bitta bosishda to'liq tayyor lab."),
        ("🔐", ACCENT_G, "Har talaba uchun alohida lab",
         "— Docker izolyatsiya, o'z portlari, o'z ma'lumotlari."),
        ("⚡", ACCENT_Y, "2 daqiqada ishga tushadi",
         "— all-in-one Wazuh image (indexer+manager+dashboard+filebeat)."),
        ("🎯", ACCENT_C, "Real hujum simulyatsiyasi",
         "— attack_sim.sh: SSH brute-force, FIM trigger, suspicious netcat."),
    ]
    y = PAGE_H - 40 * mm
    for ic, col, title, body in features:
        rect(c, 5 * mm, y - 19 * mm, 93 * mm, 19 * mm, BG_CARD, BORDER, r=2)
        c.setFillColor(col)
        c.setFont(F_BOLD, 13)
        c.drawString(9 * mm, y - 9 * mm, ic)
        c.setFont(F_BOLD, 9)
        c.drawString(18 * mm, y - 8 * mm, title)
        c.setFillColor(TEXT_M)
        c.setFont(F_REG, 8)
        text_block(c, 18 * mm, y - 12.5 * mm, body, size=8, color=TEXT_M,
                   max_w=78 * mm, line_h=3.5 * mm)
        y -= 22 * mm

    # Three tiers
    y -= 2 * mm
    header_mono(c, 6 * mm, y, "XONA TURLARI", 8, TEXT_W)
    y -= 7 * mm
    tiers = [
        ("EASY", "Nazariy", "Kirish bilimlar", HexColor("#0d3b2e"), ACCENT_G),
        ("MEDIUM", "Amaliy", "Wazuh + lab", HexColor("#3b3a0d"), ACCENT_Y),
        ("HARD", "Murakkab", "Red/Blue team", HexColor("#3b0d0d"), ACCENT_R),
    ]
    cw = 28 * mm
    gap = 2.5 * mm
    start_x = (PAGE_W - (3 * cw + 2 * gap)) / 2
    for i, (lvl, t, s, bg, col) in enumerate(tiers):
        x = start_x + i * (cw + gap)
        rect(c, x, y - 22 * mm, cw, 22 * mm, bg, col, r=2)
        c.setFillColor(col)
        c.setFont(F_BOLD, 9)
        c.drawCentredString(x + cw / 2, y - 7 * mm, lvl)
        c.setFillColor(TEXT_W)
        c.setFont(F_BOLD, 8)
        c.drawCentredString(x + cw / 2, y - 13 * mm, t)
        c.setFillColor(TEXT_M)
        c.setFont(F_REG, 7)
        c.drawCentredString(x + cw / 2, y - 18 * mm, s)

    y -= 30 * mm
    rect(c, 5 * mm, y - 15 * mm, 93 * mm, 15 * mm, HexColor("#0a2b44"), ACCENT_B, r=2)
    c.setFillColor(ACCENT_B)
    c.setFont(F_BOLD, 10)
    c.drawString(8 * mm, y - 6 * mm, "💡 Asosiy g'oya:")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 8)
    c.drawString(8 * mm, y - 11 * mm, "Xavfsizlikni kitobdan emas,")
    c.drawString(8 * mm, y - 14 * mm, "klaviatura ostida o'rganing.")


# ── PAGE 4 — HOW IT WORKS ────────────────────────────────────────────────────
def page_steps(c):
    draw_bg(c)
    header_mono(c, 6 * mm, PAGE_H - 14 * mm, "QANDAY ISHLAYDI", 9, ACCENT_C)
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 14)
    c.drawString(6 * mm, PAGE_H - 22 * mm, "CS WORKSPACE")
    c.setFillColor(TEXT_M)
    c.setFont(F_MONO, 7)
    c.drawString(6 * mm, PAGE_H - 28 * mm,
                 "4   Q A D A M   —   T O ' L I Q   A V T O M A T I K")

    steps = [
        ("01", "QADAM", "Ro'yxatdan o'ting",
         "Username + email + parol. Hisob yaratgach avtomatik login — 10 soniya."),
        ("02", "QADAM", "Xonani tanlang",
         "Wazuh SIEM, OWASP Top 10 yoki boshqa mavzu. Har xona alohida ball tizimi."),
        ("03", "QADAM", "Labni ishga tushiring",
         "Bitta bosishda — 2 daqiqada Wazuh stack + Ubuntu agent tayyor."),
        ("04", "QADAM", "Vazifalarni bajarib ball to'plang",
         "Savollar, amaliy topshiriqlar. Wazuh Dashboardda hujumlarni kuzating."),
    ]
    y = PAGE_H - 42 * mm
    for n, lbl, t, s in steps:
        # Timeline dot
        c.setFillColor(ACCENT_C)
        c.circle(8 * mm, y - 4 * mm, 2.2 * mm, stroke=0, fill=1)
        c.setFillColor(BG)
        c.circle(8 * mm, y - 4 * mm, 1.3 * mm, stroke=0, fill=1)
        # Connector line
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.6)
        c.line(8 * mm, y - 7 * mm, 8 * mm, y - 20 * mm)
        # Step number + label
        c.setFillColor(TEXT_M)
        c.setFont(F_MONO, 6)
        c.drawString(14 * mm, y - 3 * mm, f"{n} · {lbl}")
        c.setFillColor(ACCENT_C)
        c.setFont(F_BOLD, 10)
        c.drawString(14 * mm, y - 8.5 * mm, t)
        c.setFillColor(TEXT_M)
        c.setFont(F_REG, 7.5)
        text_block(c, 14 * mm, y - 13 * mm, s, size=7.5, color=TEXT_M,
                   max_w=82 * mm, line_h=3.4 * mm)
        y -= 22 * mm

    # Callout
    y -= 4 * mm
    rect(c, 5 * mm, y - 22 * mm, 93 * mm, 22 * mm,
         HexColor("#0a2a44"), ACCENT_B, r=2)
    c.setFillColor(ACCENT_B)
    c.setFont(F_BOLD, 10)
    c.drawString(8 * mm, y - 7 * mm, "Hech qanday o'rnatish yo'q.")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 8)
    c.drawString(8 * mm, y - 13 * mm,
                 "CS Workspace barcha kerakli infrastrukturani")
    c.drawString(8 * mm, y - 17 * mm,
                 "avtomatik yaratadi — talaba faqat o'rganadi.")

    y -= 28 * mm
    rect(c, 5 * mm, y - 18 * mm, 93 * mm, 18 * mm,
         HexColor("#0e3b2a"), ACCENT_G, r=2)
    c.setFillColor(ACCENT_G)
    c.setFont(F_BOLD, 11)
    c.drawString(8 * mm, y - 8 * mm, "Natija")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 8)
    c.drawString(8 * mm, y - 13.5 * mm, "Ish boshlashdan oldin haqiqiy")
    c.drawString(8 * mm, y - 17 * mm, "SOC analitik tajribasiga ega bo'ling.")


# ── PAGE 5 — WHY US ──────────────────────────────────────────────────────────
def page_why(c):
    draw_bg(c)
    header_mono(c, 6 * mm, PAGE_H - 14 * mm, "NEGA CS WORKSPACE?", 9, ACCENT_B)
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 13)
    c.drawString(6 * mm, PAGE_H - 22 * mm, "AMALIY, OCHIQ, O'ZBEK")

    features = [
        ("Akademik kontent",
         "MITRE ATT&CK, RFC, NIST, OWASP manbalariga havolali, kafedralar uchun mos.",
         ACCENT_B),
        ("Wazuh 4.14.4 SIEM",
         "Indexer (OpenSearch 2.x) + Manager + Dashboard + Filebeat — to'liq stack.",
         ACCENT_G),
        ("Izolyatsiyalangan lab",
         "Har talaba o'z Docker network + volume + portda. Xavfsiz, izsiz.",
         ACCENT_C),
        ("O'zbek tilida",
         "Barcha vazifalar, kontent va UI ona tilda — ta'lim ancha samarali.",
         ACCENT_Y),
        ("Ochiq manbali",
         "Django + HTMX + Docker. Kafedralar moslashtirib o'z kontentini qo'sha oladi.",
         ACCENT_R),
        ("Haqiqiy hujumlar",
         "attack_sim.sh: brute-force, FIM trigger, netcat, suspicious wget logs.",
         HexColor("#b46cff")),
    ]
    y = PAGE_H - 38 * mm
    cw = 45 * mm
    gap = 3 * mm
    for i, (t, s, col) in enumerate(features):
        row = i // 2
        cel = i % 2
        x = 5 * mm + cel * (cw + gap)
        yy = y - row * 30 * mm
        rect(c, x, yy - 28 * mm, cw, 28 * mm, BG_CARD, BORDER, r=2)
        # color strip on left
        c.setFillColor(col)
        c.rect(x, yy - 28 * mm, 1.2 * mm, 28 * mm, stroke=0, fill=1)
        c.setFillColor(col)
        c.setFont(F_BOLD, 9)
        c.drawString(x + 4 * mm, yy - 6 * mm, t)
        c.setFillColor(TEXT_M)
        c.setFont(F_REG, 7)
        text_block(c, x + 4 * mm, yy - 11 * mm, s, size=7, color=TEXT_M,
                   max_w=cw - 6 * mm, line_h=3 * mm)

    # bottom callout
    y_cta = 25 * mm
    rect(c, 5 * mm, y_cta - 15 * mm, 93 * mm, 17 * mm,
         HexColor("#1a0e3b"), HexColor("#b46cff"), r=2)
    c.setFillColor(HexColor("#c894ff"))
    c.setFont(F_BOLD, 9)
    c.drawString(8 * mm, y_cta - 4 * mm, "Murakkab texnologiya — oddiy interfeys")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 8)
    c.drawString(8 * mm, y_cta - 10 * mm,
                 "Hammasi fon rejimda bajariladi — sizga")
    c.drawString(8 * mm, y_cta - 14 * mm,
                 "faqat o'rganish qoldi.")


# ── PAGE 6 — CTA ─────────────────────────────────────────────────────────────
def page_cta(c):
    draw_bg(c)
    header_mono(c, 6 * mm, PAGE_H - 14 * mm, "BUGUN BOSHLANG", 9, ACCENT_B)
    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 14)
    c.drawString(6 * mm, PAGE_H - 23 * mm, "KIBERXAVFSIZLIK")
    c.setFillColor(ACCENT_G)
    c.setFont(F_BOLD, 14)
    c.drawString(6 * mm, PAGE_H - 31 * mm, "USTASI BO'LING")

    # Brand block centered
    draw_logo(c, PAGE_W / 2, PAGE_H - 52 * mm, r=9 * mm)

    c.setFillColor(TEXT_W)
    c.setFont(F_BOLD, 20)
    wCS = c.stringWidth("CS", F_BOLD, 20)
    c.setFillColor(ACCENT_G)
    wWS = c.stringWidth("WORKSPACE", F_BOLD, 20)
    total = wCS + 2 * mm + wWS
    xx = (PAGE_W - total) / 2
    c.setFillColor(TEXT_W)
    c.drawString(xx, PAGE_H - 73 * mm, "CS")
    c.setFillColor(ACCENT_G)
    c.drawString(xx + wCS + 2 * mm, PAGE_H - 73 * mm, "WORKSPACE")

    c.setFillColor(TEXT_M)
    c.setFont(F_REG, 8)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 80 * mm,
                        "Amaliy kiberxavfsizlik trening platformasi")

    # 3 action lines
    y = PAGE_H - 92 * mm
    actions = [
        "✓  Ro'yxatdan o'ting — bepul",
        "✓  Izolyatsiyalangan lab olang",
        "✓  Haqiqiy SIEM tajribasiga ega bo'ling",
    ]
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 9)
    for a in actions:
        c.drawString(12 * mm, y, a)
        y -= 5 * mm

    # URL box (primary CTA)
    y -= 6 * mm
    rect(c, 5 * mm, y - 16 * mm, 93 * mm, 16 * mm,
         HexColor("#0e3b2a"), ACCENT_G, r=2)
    c.setFillColor(ACCENT_G)
    c.setFont(F_BOLD, 9)
    c.drawCentredString(PAGE_W / 2, y - 5 * mm, "HOZIR SINAB KO'RING")
    c.setFillColor(TEXT_W)
    c.setFont(F_MONO, 10)
    c.drawCentredString(PAGE_W / 2, y - 11 * mm, "http://cs-workspace.uz")

    # Info cards row
    y -= 20 * mm
    info = [
        ("📧  Kontakt", "cs.workspace@gmail.com"),
        ("📱  Telegram", "@cs_workspace_bot"),
    ]
    cw = 45 * mm
    gap = 3 * mm
    for i, (t, v) in enumerate(info):
        x = 5 * mm + i * (cw + gap)
        rect(c, x, y - 16 * mm, cw, 16 * mm, BG_CARD, BORDER, r=2)
        c.setFillColor(ACCENT_B)
        c.setFont(F_BOLD, 8)
        c.drawString(x + 3 * mm, y - 5 * mm, t)
        c.setFillColor(TEXT_W)
        c.setFont(F_REG, 8)
        c.drawString(x + 3 * mm, y - 12 * mm, v)

    # Investor block
    y -= 20 * mm
    rect(c, 5 * mm, y - 35 * mm, 93 * mm, 35 * mm,
         HexColor("#0e3b2a"), ACCENT_G, r=2)
    c.setFillColor(ACCENT_G)
    c.setFont(F_BOLD, 9)
    c.drawString(8 * mm, y - 5 * mm, "Investorlar va hamkorlar uchun")
    c.setFillColor(TEXT_W)
    c.setFont(F_REG, 7.5)
    bullets = [
        "•  Real muammoga yechim — SOC analitik yetishmasligi",
        "•  Bozor: kiberxavfsizlik ta'limi va sertifikatsiya",
        "•  Texnologik poydevor: Django + Wazuh + Docker (open-source)",
        "•  Keyingi bosqich: Kubernetes, AI-co-pilot, forensiks xonalari",
    ]
    yy = y - 11 * mm
    for b in bullets:
        c.drawString(8 * mm, yy, b)
        yy -= 4 * mm

    # Footer
    c.setFillColor(TEXT_M)
    c.setFont(F_MONO, 6)
    c.drawCentredString(PAGE_W / 2, 8 * mm,
                        "C S   W O R K S P A C E   ·   2 0 2 6")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    path = "/home/samandar/Documents/CS_Workspace_Flyer.pdf"
    c = canvas.Canvas(path, pagesize=(PAGE_W, PAGE_H))
    for fn in (page_title, page_problem, page_solution,
               page_steps, page_why, page_cta):
        fn(c)
        c.showPage()
    c.save()
    print(f"Generated: {path}")


if __name__ == "__main__":
    main()
