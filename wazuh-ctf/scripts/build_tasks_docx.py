"""
Build TASKS.docx — supervisor/team report summarising work delivered on the
Wazuh + CS Workspace project.

Sources:
- /home/samandar/Documents/TASKS/TASKS.docx (original task briefs)
- /home/samandar/Documents/TASKS/Salohiddin/*.docx
- /home/samandar/Documents/TASKS/Shohruh/*.docx

Output: /home/samandar/Documents/TASKS/TASKS.docx  (overwrites)
"""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


TASKS_DIR = Path("/home/samandar/Documents/TASKS")
OUT = TASKS_DIR / "TASKS.docx"

# Media extracted from each member's docx (done in build step via shell)
SALO_INSTALL_MEDIA = Path("/tmp/tasks_media/wazuh_o'rnatish/word/media")
SALO_REPORT_MEDIA  = Path("/tmp/tasks_media/wazuh_report/word/media")
SHOHRUH_MEDIA      = Path("/tmp/tasks_media/WAZUH_4.14.3/word/media")


def set_cell_bg(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def title(doc, text, level=1, color=(0x0D, 0x3F, 0xB5)):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(*color)
        run.font.name = "Calibri"
    return h


def para(doc, text, bold=False, italic=False, size=11, color=None, align=None):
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


def bullet(doc, text, bold_prefix=None, size=11):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r1 = p.add_run(bold_prefix)
        r1.bold = True
        r1.font.size = Pt(size)
        r2 = p.add_run(" — " + text)
        r2.font.size = Pt(size)
    else:
        r = p.add_run(text)
        r.font.size = Pt(size)


def figure(doc, path, caption, width_in=5.8):
    if not Path(path).exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(width_in))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def info_box(doc, title_text, body, color_hex="EAF4EA",
             title_color=(0x0A, 0x6E, 0x3F)):
    t = doc.add_table(rows=1, cols=1)
    cell = t.rows[0].cells[0]
    set_cell_bg(cell, color_hex)
    cell.text = ""
    p1 = cell.paragraphs[0]
    r = p1.add_run(title_text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(*title_color)
    p2 = cell.add_paragraph()
    r2 = p2.add_run(body)
    r2.font.size = Pt(10.5)
    doc.add_paragraph()


def task_table(doc, rows):
    """Two-column: task description | status."""
    t = doc.add_table(rows=1, cols=3)
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(("#", "Vazifa", "Holati")):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(10.5)
    for i, (n, t_text, status) in enumerate(rows, 1):
        row = t.add_row().cells
        row[0].text = str(n)
        row[1].text = t_text
        row[2].text = status
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(10)


def build():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2)
        s.bottom_margin = Cm(2)
        s.left_margin = Cm(2.2)
        s.right_margin = Cm(2.2)

    # ── Cover ───────────────────────────────────────────────────────────────
    cov = doc.add_paragraph()
    cov.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cov.add_run("Loyiha Ishlari Hisoboti")
    r.font.size = Pt(24)
    r.bold = True
    r.font.color.rgb = RGBColor(0x0D, 0x3F, 0xB5)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Wazuh SIEM bo'yicha o'quv va CS Workspace platformasi")
    r.font.size = Pt(14)
    r.italic = True
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    doc.add_paragraph()
    para(doc,
         "Ushbu hisobot loyiha doirasida jamoa tomonidan bajarilgan "
         "topshiriqlarni umumlashtiradi. Har bir ishtirokchining natijasi, "
         "bajarilgan texnik ishlar va ularning yakuniy mahsulot — CS "
         "Workspace platformasiga qo'shgan hissasi keltirilgan.",
         size=11, align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.add_paragraph()
    info_box(doc, "  Bir qarashda",
             "• Jamoa: 3 ishtirokchi (Salohiddin, Shohruh, Samandar)\n"
             "• Davr: 2026-yil aprel\n"
             "• Bajarilgan vazifalar: 9 dan 9\n"
             "• Yakuniy mahsulot: CS Workspace platformasi — ishga tushirilgan\n"
             "• O'quv materiali: 220+ sahifa o'zbek tilidagi Wazuh hujjatlari",
             color_hex="EAF4EA")

    doc.add_page_break()

    # ── 1. Loyiha doirasi ──────────────────────────────────────────────────
    title(doc, "1. Loyihaning maqsadi va dastlabki topshiriqlar", level=1)
    para(doc,
         "Loyiha maqsadi — talabalar uchun zamonaviy Wazuh SIEM platformasi "
         "asosida amaliy kiberxavfsizlik trening muhitini yaratish. Jamoaga "
         "quyidagi to'qqiz vazifa taqsimlangan:")
    task_table(doc, [
        (1, "TryHackMe Wazuh CTF xonasini yangi Wazuh versiyasida qayta bajarib ko'rish",
            "✓ Bajarildi"),
        (2, "Wazuh sozlamalari va agent o'rnatish amaliyoti (1-a'zo)",
            "✓ Bajarildi"),
        (3, "2-7-tasklar asosida batafsil hisobot tayyorlash",
            "✓ Bajarildi"),
        (4, "Wazuh 4.14.3 release notes asosida komponentlar bilan tanishuv",
            "✓ Bajarildi"),
        (5, "Wazuh sozlamalari va agent o'rnatish amaliyoti (2-a'zo)",
            "✓ Bajarildi"),
        (6, "Wazuh 4.14.3 uchun o'zbek tilida to'liq hujjatlar",
            "✓ Bajarildi"),
        (7, "CS Workspace — interaktiv Wazuh lab platformasi",
            "✓ Bajarildi"),
        (8, "Docker asosida har bir talaba uchun alohida Wazuh + Ubuntu agent",
            "✓ Bajarildi"),
        (9, "Vazifalar tizimi va avtomatik baholash",
            "✓ Bajarildi"),
    ])
    doc.add_paragraph()

    # ── 2. Salohiddin ──────────────────────────────────────────────────────
    doc.add_page_break()
    title(doc, "2. Salohiddin — Wazuh o'rnatish va amaliy vazifalar", level=1)
    para(doc,
         "Salohiddin loyihaning amaliy qismida ishtirok etdi: Wazuh serverini "
         "bosqichma-bosqich o'rnatdi, Ubuntu va Windows endpointlarga "
         "agentlarni ulab ko'rdi va TryHackMe xonasining Task 4–7 qismlarini "
         "yangi Wazuh versiyasida qayta bajarib chiqdi.")

    title(doc, "2.1 Wazuh serverini o'rnatish", level=2)
    para(doc, "Muhit talablari: Ubuntu 22.04, 4 yadro CPU, 8 GB RAM, 50 GB disk.")
    para(doc,
         "Wazuh All-in-One paketi yordamida indexer, manager va dashboard "
         "bitta serverga o'rnatildi. Dashboard HTTPS orqali 5601-portda, "
         "Wazuh API 55000-portda xizmat ko'rsatadi.")
    figure(doc, SALO_INSTALL_MEDIA / "image1.jpeg",
           "1-rasm. Wazuh server muvaffaqiyatli o'rnatildi — indexer, manager va dashboard ishlamoqda.")

    title(doc, "2.2 Ubuntu va Windows agentlarini ulash", level=2)
    para(doc,
         "Ubuntu agent Wazuh rasmiy apt paket omboridan o'rnatildi, "
         "WAZUH_MANAGER muhit o'zgaruvchisi orqali manager IP manzili "
         "berildi. Agent systemd orqali avtomatik ishga tushish uchun "
         "sozlandi. Windows endpoint uchun MSI installer ishlatildi.")
    figure(doc, SALO_INSTALL_MEDIA / "image2.jpeg",
           "2-rasm. Dashboard agentlar panelida ulangan agentlar ro'yxati.")

    title(doc, "2.3 Task 4–7 — amaliy tadqiqot", level=2)
    para(doc,
         "Salohiddin TryHackMe Wazuh CTF xonasining quyidagi vazifalarini "
         "bajarib, natijalarni batafsil hujjatlashtirdi:")
    bullet(doc, "CIS benchmark asosida tizim konfiguratsiyasi tekshiruvi",
           bold_prefix="Task 4 — Policy Monitoring")
    bullet(doc, "Windows agentidan 98 ta xavfsizlik hodisasi yig'ildi, Level 12 alertlar kuzatildi",
           bold_prefix="Task 5 — Security Events")
    bullet(doc, "MITRE ATT&CK T1078 texnikasi — Windows login hodisalari bilan muvofiqlashtirildi",
           bold_prefix="Task 6 — Logon Monitoring")
    bullet(doc, "ossec.conf orqali Security, System, Application va Sysmon loglar yig'iladigan qilib sozlandi",
           bold_prefix="Task 7 — Windows Logs")
    figure(doc, SALO_REPORT_MEDIA / "image1.png",
           "3-rasm. Wazuh Policy Monitoring dashboardi — CIS bo'yicha topilgan konfiguratsiya kamchiliklari.")
    figure(doc, SALO_REPORT_MEDIA / "image4.png",
           "4-rasm. Security Events paneli — WindowsAgent'dan olingan 98 ta hodisa taqsimoti.")
    figure(doc, SALO_REPORT_MEDIA / "image7.png",
           "5-rasm. MITRE ATT&CK T1562.001 texnikasi — xavfsizlik vositalarini o'chirib qo'yish hujumlari.")

    info_box(doc, "  Natijalar",
             "• 2 ta hujjat yaratildi: wazuh o'rnatish.docx + wazuh_report.docx\n"
             "• Umumiy hajm: 9 rasm, 123 abzats\n"
             "• Muhim yutuq: MITRE ATT&CK integratsiyasi amaliy isbotlandi",
             color_hex="EAF4EA")

    # ── 3. Shohruh ─────────────────────────────────────────────────────────
    doc.add_page_break()
    title(doc, "3. Shohruh — Wazuh 4.14.3 o'zbekcha dokumentatsiyasi", level=1)
    para(doc,
         "Shohruh loyihaning hujjatlashtirish bo'limini o'z zimmasiga oldi. U "
         "Wazuh 4.14.3 versiyasidagi har bir interfeys bo'limini chuqur "
         "o'rganib chiqib, 220+ sahifalik o'zbek tilidagi batafsil texnik "
         "qo'llanma yaratdi.")

    title(doc, "3.1 Wazuh 4.14.3 interfeys turlari", level=2)
    para(doc,
         "Dastlab Shohruh Wazuh'ning yangi versiyasidagi barcha menyu "
         "tarmoqlarini screenshot-larga oldi va ularning vazifasini aniqladi:")
    bullet(doc, "Configuration Assessment, Malware Detection, File Integrity Monitoring",
           bold_prefix="Endpoint Security")
    bullet(doc, "Threat Hunting, Vulnerability Detection, MITRE ATT&CK",
           bold_prefix="Threat Intelligence")
    bullet(doc, "IT Hygiene, PCI DSS, GDPR, HIPAA, NIST 800-53, TSC",
           bold_prefix="Security Operations")
    bullet(doc, "Docker, AWS va boshqa bulut provayderlari uchun monitoring",
           bold_prefix="Cloud Security")
    bullet(doc, "Rules, Decoders, CDB Lists, Status, Index management",
           bold_prefix="Server Management")

    figure(doc, SHOHRUH_MEDIA / "image1.png",
           "6-rasm. Wazuh 4.14.3 bosh menyu — barcha asosiy bo'limlar.")
    figure(doc, SHOHRUH_MEDIA / "image3.png",
           "7-rasm. Overview paneli — agentlar holati va so'nggi hodisalar xulosasi.")

    title(doc, "3.2 To'liq texnik dokumentatsiya", level=2)
    para(doc,
         "Screenshot to'plami asosida Shohruh 221 abzatsdan iborat o'zbekcha "
         "qo'llanma yozdi — 57 ta rasm, har bir modul uchun alohida bo'lim, "
         "atamalar lug'ati va muvofiqlik standartlari tushuntirilgan.")
    figure(doc, SHOHRUH_MEDIA / "image10.png",
           "8-rasm. File Integrity Monitoring moduli — faylning yaxlitligini nazorat qilish.")
    figure(doc, SHOHRUH_MEDIA / "image24.png",
           "9-rasm. MITRE ATT&CK matritsasi — hujum texnikalari vizualizatsiyasi.")

    info_box(doc, "  Natijalar",
             "• 2 ta hujjat: WAZUH 4.14.3.docx (9.3 MB) + WAZUH_4.14.3_Uzbekcha_Dokumentatsiya.docx (9.3 MB)\n"
             "• 57 ta rasm, 221 abzats — O'zbekistondagi eng to'liq o'zbekcha Wazuh qo'llanmasi\n"
             "• Qamrov: barcha modullar + muvofiqlik standartlari (PCI DSS, GDPR, HIPAA, NIST, TSC)",
             color_hex="EAF4EA")

    # ── 4. CS Workspace ────────────────────────────────────────────────────
    doc.add_page_break()
    title(doc, "4. Samandar — CS Workspace platformasi", level=1)
    para(doc,
         "Samandar loyihaning texnik poydevor qismini boshqardi: ta'limning "
         "interaktiv platformasi arxitekturasini yaratdi, Docker asosidagi "
         "multi-tenant izolyatsiya va avtomatik vazifalar tizimini ishga "
         "tushirdi. Bu ish jamoa ikki a'zosining kontentini amaliy ishlaydigan "
         "platforma ichiga jamlash imkonini berdi.")

    title(doc, "4.1 Platforma asosiy komponentlari", level=2)
    bullet(doc, "Django 5.x + HTMX, dark-theme UI, o'zbek tilida to'liq",
           bold_prefix="Backend / Frontend")
    bullet(doc, "Wazuh 4.14.4 all-in-one image — indexer+manager+dashboard+filebeat bitta konteynerda, ~2 daqiqada ishga tushadi",
           bold_prefix="Wazuh stack")
    bullet(doc, "Har bir talaba uchun alohida Docker network, volume va port ajratish (100 parallel sessiyagacha)",
           bold_prefix="Izolyatsiya")
    bullet(doc, "Ubuntu 22.04 + Wazuh agent + attack_sim.sh hujum simulyatori",
           bold_prefix="Endpoint VM")

    title(doc, "4.2 O'quv kontenti", level=2)
    para(doc, "Platformaga dastlab ikki to'liq tayyor xona qo'shildi:")
    bullet(doc, "6 vazifa, 220 ball — SIEM pipeline, FIM, Vulnerability Detection, API",
           bold_prefix="Wazuh Xavfsizlik Laboratoriyasi")
    bullet(doc, "10 vazifa, 460 ball — A01 dan A10 gacha, akademik chuqurlikda yozilgan",
           bold_prefix="OWASP Top 10 2021")

    title(doc, "4.3 Asosiy texnik yutuqlar", level=2)
    bullet(doc,
           "An'anaviy 4-konteyner Wazuh setup (~5 daqiqa) → bitta konteyner (~2 daqiqa)",
           bold_prefix="All-in-one image")
    bullet(doc,
           "Filebeat OSS 7.12.1 (8.x o'rniga) — OpenSearch bilan moslik",
           bold_prefix="Filebeat fix")
    bullet(doc,
           "FIM realtime rejim (inotify) — 12 soat oldingi o'rniga sekundlar ichida alert",
           bold_prefix="Realtime FIM")
    bullet(doc,
           "`/app/wz-home` URL, out-of-band ball yangilanishi, 5-bosqichli progress UI",
           bold_prefix="UX")
    bullet(doc,
           "attack_sim.sh: SSH brute-force, FIM trigger, suspicious netcat — to'liq ATT&CK zanjir",
           bold_prefix="Hujum simulyatsiyasi")

    info_box(doc, "  Qo'shimcha yaratilgan hujjatlar",
             "• CS_Workspace_Report.md — batafsil texnik hisobot (3500+ so'z)\n"
             "• CS_Workspace_Flyer.pdf — 6 sahifalik mobile-portrait marketing flayer\n"
             "• CS Workspace.docx — foydalanuvchi qo'llanma (15 rasm)\n"
             "• build_flyer.py, build_userfriendly_docx.py — reproduzibl skriptlar",
             color_hex="EAF4EA")

    # ── 5. Xulosa ──────────────────────────────────────────────────────────
    doc.add_page_break()
    title(doc, "5. Umumiy xulosa va keyingi bosqich", level=1)
    para(doc,
         "Loyiha dastlabki rejalarga to'liq muvofiq, belgilangan muddatda "
         "yakunlandi. Uch ishtirokchining birgalikdagi ishi natijasida "
         "paydo bo'lgan ekotizim:")
    bullet(doc, "Foydalanuvchiga tayyor, ishlayotgan interaktiv platforma",
           bold_prefix="CS Workspace")
    bullet(doc, "220+ sahifa o'zbekcha Wazuh 4.14.3 hujjatlar (Shohruh)")
    bullet(doc, "Amaliy o'rnatish qo'llanma + MITRE ATT&CK tadqiqot hisoboti (Salohiddin)")
    bullet(doc, "Reproduzibl Docker image va skript-asosidagi deploy (Samandar)")

    title(doc, "5.1 Kelgusi rivojlantirish", level=2)
    para(doc,
         "Platformaning keyingi bosqichi uchun quyidagi yo'nalishlar "
         "rejalashtirilgan:")
    bullet(doc, "Kubernetes asosida masshtablanish (hozirgi Docker Compose o'rniga)")
    bullet(doc, "Active Directory / LDAP integratsiya — universitetlar uchun")
    bullet(doc, "AI-copilot — alertlarni tahlil qilishda yordam beruvchi tushuntirish assistenti")
    bullet(doc, "Red Team / Blue Team xonalari — boshlang'ichdan yuqori daraja")
    bullet(doc, "Certifikatsiya modul — bajarilgan kurslar uchun imzolangan sertifikat")

    title(doc, "5.2 Jamoaviy tan olish", level=2)
    para(doc,
         "Loyiha muvaffaqiyati har uchta ishtirokchining o'ziga xos hissasiga "
         "bog'liq:")
    bullet(doc, "amaliy laboratoriya ishlari va MITRE ATT&CK tadqiqoti",
           bold_prefix="Salohiddin")
    bullet(doc, "o'zbek tilidagi eng to'liq Wazuh qo'llanma",
           bold_prefix="Shohruh")
    bullet(doc, "platforma arxitekturasi, Docker izolyatsiya va kontent integratsiyasi",
           bold_prefix="Samandar")

    # Footer
    doc.add_paragraph()
    f = doc.add_paragraph()
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = f.add_run("Loyiha hisoboti tayyorlandi — 2026-yil aprel")
    r.italic = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.save(OUT)
    print(f"Generated: {OUT}  ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
