"""
Generate a user-friendly CS Workspace.docx with embedded screenshots.
Targeted at non-technical readers (teachers, students, decision-makers).
Short, clear Uzbek, focused on "what do I see? / what do I do?".

Output: /home/samandar/Documents/CS Workspace.docx  (overwrites existing)
"""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


MEDIA = Path("/tmp/docx_extract/word/media")
OUT = Path("/home/samandar/Documents/CS Workspace.docx")


def set_cell_bg(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def title(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    # Heading colour
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x0D, 0x1B, 0x5B)
        run.font.name = "Calibri"
    return h


def para(doc, text, bold=False, italic=False, size=11, color=None,
         align=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color:
        r.font.color.rgb = RGBColor(*color)
    if align:
        p.alignment = align
    return p


def figure(doc, img_name, caption, width_in=5.9):
    if not (MEDIA / img_name).exists():
        para(doc, f"[rasm topilmadi: {img_name}]", italic=True,
             color=(0xAA, 0x33, 0x33))
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(MEDIA / img_name), width=Inches(width_in))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r1 = p.add_run(bold_prefix)
        r1.bold = True
        r1.font.size = Pt(11)
        r2 = p.add_run(" — " + text)
        r2.font.size = Pt(11)
    else:
        r = p.add_run(text)
        r.font.size = Pt(11)


def info_box(doc, title_text, body, color_hex="E8F1FF"):
    """Coloured info box via single-cell table."""
    t = doc.add_table(rows=1, cols=1)
    t.autofit = True
    cell = t.rows[0].cells[0]
    set_cell_bg(cell, color_hex)
    # Clear default paragraph
    cell.text = ""
    p1 = cell.paragraphs[0]
    r = p1.add_run(title_text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x0D, 0x3F, 0xB5)
    p2 = cell.add_paragraph()
    r2 = p2.add_run(body)
    r2.font.size = Pt(10.5)
    doc.add_paragraph()  # spacer


def build():
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    # ── Cover ───────────────────────────────────────────────────────────────
    cov = doc.add_paragraph()
    cov.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cov.add_run("CS Workspace")
    r.font.size = Pt(32)
    r.bold = True
    r.font.color.rgb = RGBColor(0x0D, 0x3F, 0xB5)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Amaliy kiberxavfsizlik trening platformasi")
    r.font.size = Pt(13)
    r.italic = True
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    doc.add_paragraph()
    para(doc,
         "Ushbu qo'llanma CS Workspace platformasi bilan bosqichma-bosqich "
         "tanishtiradi. Har bir ekran uchun qisqa izoh va nima qilish kerakligi "
         "ko'rsatilgan. Maxsus texnik bilim talab qilinmaydi.",
         size=11, align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.add_paragraph()

    # Quick facts box
    info_box(doc, "  Bir qarashda",
             "• Brauzer orqali ishlaydi — hech narsa o'rnatish kerak emas\n"
             "• Har bir foydalanuvchi o'z alohida lab-muhitiga ega bo'ladi\n"
             "• Lab 2 daqiqada tayyor bo'ladi\n"
             "• Barcha kontent o'zbek tilida\n"
             "• Ikki o'quv xonasi: Wazuh SIEM va OWASP Top 10",
             color_hex="EAF4EA")

    doc.add_page_break()

    # ── 1. Kirish ───────────────────────────────────────────────────────────
    title(doc, "1. CS Workspace nima?", level=1)
    para(doc,
         "CS Workspace — kiberxavfsizlikni nazariy darslik bilan emas, "
         "haqiqiy lab muhitida o'rganish platformasidir. Siz brauzeringizdan "
         "kirib, bitta bosishda o'zingizga mos laboratoriya olasiz, u yerda "
         "haqiqiy hujumlarni kuzatasiz va ularga qarshi himoya qilishni "
         "o'rganasiz.")
    figure(doc, "image1.png",
           "Bosh sahifa. Sloganning markaziy g'oyasi: \"Xavfsizlikni amalda "
           "o'rganing\". O'ngda platformaga qanday hodisalar tushishini "
           "ko'rsatuvchi jonli misol.")

    # ── 2. Ro'yxatdan o'tish ────────────────────────────────────────────────
    title(doc, "2. Ro'yxatdan o'tish", level=1)
    para(doc,
         "Platformadan foydalanish uchun oddiy forma to'ldiriladi: "
         "foydalanuvchi nomi, email va parol. Bepul.")
    figure(doc, "image2.png",
           "Ro'yxatdan o'tish sahifasi.")
    info_box(doc, "  Maslahat",
             "Parolni eslab qoladigan, lekin boshqalar topa olmaydigan qilib "
             "tanlang. Kamida 8 belgi tavsiya etiladi.")

    # ── 3. Xonani tanlash ──────────────────────────────────────────────────
    title(doc, "3. O'qish uchun xona tanlash", level=1)
    para(doc,
         "Kirganingizdan so'ng xonalar ro'yxati ochiladi. Har bir xona — bu "
         "alohida mavzu bo'yicha kurs. Hoziroq ikki asosiy xona mavjud:")
    bullet(doc, "to'liq Wazuh SIEM laboratoriyasi, 6 vazifa, 220 ball",
           bold_prefix="Wazuh Xavfsizlik Laboratoriyasi")
    bullet(doc, "veb-ilovalar xavfsizligi, 10 vazifa, 460 ball",
           bold_prefix="OWASP Top 10")
    para(doc,
         "Kartochka tugmasini (\"Boshlash\") bosing — xona ichiga kirasiz.")
    figure(doc, "image3.png", "Xonalar katalogi. Progressingiz har kartochkada ko'rinadi.")

    # ── 4. Vazifa interfeysi ───────────────────────────────────────────────
    title(doc, "4. Vazifa qanday ko'rinadi?", level=1)
    para(doc,
         "Har bir xona bir nechta vazifadan iborat. Vazifa ichida qisqa "
         "nazariya, diagramma, kod misollari va oxirida savollar bor. "
         "Savollarga to'g'ri javob bersangiz — ball olasiz.")
    figure(doc, "image4.png",
           "Vazifa ekrani. Chap panelda — barcha vazifalar va umumiy "
           "progress. O'ngda — ochilgan vazifa tarkibi.")
    para(doc,
         "Javobni kiritish va \"Yuborish\" tugmasini bosish — hammasi shu. "
         "Sahifa qayta yuklanmaydi; ball darhol qo'shiladi.")
    figure(doc, "image6.png",
           "Savol va javob interfeysi. Maslahat tugmasi (💡) yordam beradi.")

    # ── 5. Lab ishga tushirish ─────────────────────────────────────────────
    title(doc, "5. Labni ishga tushirish", level=1)
    para(doc,
         "Agar xona \"Lab\" belgisiga ega bo'lsa — unda haqiqiy Wazuh SIEM "
         "tizimini brauzeringizdan ishlatasiz. \"Labni ishga tushirish\" "
         "tugmasini bosing va kutib turing.")
    figure(doc, "image5.png",
           "Ishga tushish bosqichlari. Odatda 1.5-2 daqiqada tayyor bo'ladi.")
    para(doc,
         "Lab tayyor bo'lgach, sizga ulanish uchun ikki havola beriladi:")
    bullet(doc, "Wazuh Dashboard (grafikli analitik interfeys) — brauzerda ochiladi",
           bold_prefix="Dashboard")
    bullet(doc, "Ubuntu mashinasiga terminaldan ulanish uchun buyruq",
           bold_prefix="Agent SSH")
    figure(doc, "image7.png",
           "Ishlayotgan lab sessiyasi. Yuqori o'ngda qolgan vaqt ko'rsatiladi.")

    # ── 6. Dashboard ──────────────────────────────────────────────────────
    title(doc, "6. Wazuh Dashboard", level=1)
    para(doc,
         "Dashboard — bu xavfsizlik analitiki ish joyi. \"Wazuhni ochish\" "
         "tugmasini bosganingizda yangi oynada kirish ekrani ochiladi.")
    figure(doc, "image8.png",
           "Wazuh kirish oynasi. Login: admin / admin.")
    para(doc,
         "Tizimga kirgach, Overview sahifasi barcha muhim ma'lumotlarni "
         "jamlaydi: faol agentlar soni, oxirgi 24 soatdagi ogohlantirishlar "
         "darajalar bo'yicha, xavfsizlik modullari.")
    figure(doc, "image9.png",
           "Overview paneli — platformaning \"miya markazi\".")
    figure(doc, "image10.png",
           "Chap menyu — barcha modullarga kirish nuqtasi: Discover, "
           "FIM, Threat Hunting, Vulnerability Detection.")

    # ── 7. Hujumlarni topish ──────────────────────────────────────────────
    title(doc, "7. Hujumlarni qanday topish?", level=1)
    para(doc,
         "Lab ishga tushishi bilanoq sizning \"Ubuntu mashinangiz\"da "
         "simulyatsiyalangan hujumlar boshlanadi: SSH brute-force urinishlari, "
         "shubhali fayl yaratish, tarmoq skanerlash. Sizning vazifangiz — "
         "bu izlarni Wazuh orqali topishdir.")
    figure(doc, "image11.png",
           "Discover — maxsus qidiruv. Bu yerda biz `/etc/ctf_flag.txt` "
           "faylini yaratilishini aniqladik.")
    figure(doc, "image12.png",
           "File Integrity Monitoring moduliga o'tish.")
    figure(doc, "image13.png",
           "FIM paneli — fayl o'zgarishlar vaqt bo'yicha, eng faol "
           "agentlar, qoidalar taqsimoti.")
    figure(doc, "image14.png",
           "FIM Events jadvalida aniq 3 ta hodisa: /etc/ctf_flag.txt "
           "qo'shildi va o'zgartirildi, /etc/hosts o'zgartirildi.")

    info_box(doc, "  Bu aynan nimani anglatadi?",
             "Hujumchi tizimga fayl joylashtirdi — Wazuh buni bir necha "
             "soniyada aniqladi. Real dunyoda SOC analitik aynan shu "
             "jadvalda o'tirib, har bir qatorni tekshiradi.",
             color_hex="FFF3D6")

    # ── 8. Terminal orqali ishlash ────────────────────────────────────────
    title(doc, "8. Terminalda ishlash (qo'shimcha)", level=1)
    para(doc,
         "Kimki Linux buyruqlari bilan tajriba o'tkazmoqchi bo'lsa — "
         "o'zining Ubuntu mashinasiga to'g'ridan-to'g'ri ulana oladi. "
         "Lab panelida berilgan SSH buyrug'ini terminalga ko'chirib "
         "joylashtiring.")
    figure(doc, "image15.png",
           "SSH ulanishi. `service wazuh-agent status` — agent faol "
           "ekanligini ko'rsatadi.")
    para(doc,
         "Bu mashinada `ping`, `ip a`, `tcpdump`, `nmap` va boshqa tarmoq "
         "vositalari o'rnatilgan. Istagancha tajriba o'tkazing — har bir "
         "amal Wazuh tomonidan yoziladi va sizning ogohlantirishlaringiz "
         "paneliga tushadi.")

    # ── 9. Xulosa ─────────────────────────────────────────────────────────
    title(doc, "9. Xulosa", level=1)
    para(doc,
         "CS Workspace bilan kiberxavfsizlikni o'rganish — kutubxonada "
         "kitob o'qish emas, balki haqiqiy SOC-markazda smena o'tkazish "
         "bilan o'xshash tajriba. Har bir foydalanuvchi:")
    bullet(doc, "o'z shaxsiy laboratoriyasiga ega")
    bullet(doc, "real hujumlarni kuzatadi")
    bullet(doc, "professional SIEM vositasini o'z qo'li bilan sozlaydi")
    bullet(doc, "o'zbek tilida tayyorlangan akademik darajadagi kontent oladi")

    doc.add_paragraph()
    info_box(doc, "  Keyingi qadam",
             "Ro'yxatdan o'ting va birinchi labingizni 2 daqiqada oching. "
             "Keyingi 30 daqiqa ichida siz birinchi haqiqiy SIEM "
             "ogohlantirishingizni aniqlashni o'rganasiz.",
             color_hex="EAF4EA")

    # Footer
    doc.add_paragraph()
    f = doc.add_paragraph()
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = f.add_run("CS Workspace © 2026")
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.save(OUT)
    print(f"Generated: {OUT}  ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
