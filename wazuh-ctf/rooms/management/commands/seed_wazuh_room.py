"""
python manage.py seed_wazuh_room
"""
from django.core.management.base import BaseCommand
from rooms.models import Room, Task, Question


ROOM = {
    "slug": "wazuh-ctf",
    "title": "Wazuh Xavfsizlik Laboratoriyasi",
    "description": (
        "O'z Wazuh SIEM stekingizni joylashtiring va haqiqiy xavfsizlik hodisalarini tekshiring. "
        "Amaliy mashqlar orqali log tahlili, FIM, zaifliklarni aniqlash va faol javobni o'rganing."
    ),
    "difficulty": "medium",
    "has_lab": True,
}

TASKS = [
    {
        "title": "Wazuh bilan tanishish",
        "order": 1,
        "description": """\
Wazuh — tahdidlarni aniqlash, hodisalarga javob berish va muvofiqlik uchun ishlatiladigan ochiq manbali SIEM va XDR platformasi.

Sizning labing to'rtta Docker konteynerni o'z ichiga oladi:

| Konteyner | Vazifasi |
|---|---|
| **wazuh.manager** | Agentlardan hodisalarni qabul qiladi va tahlil qiladi |
| **wazuh.indexer** | Barcha indekslangan ma'lumotlarni saqlaydi (OpenSearch) |
| **wazuh.dashboard** | Ogohlantirishlarni tekshiruvchi veb-interfeys |
| **ubuntu-agent** | Oldindan tayyorlangan hujum stsenariylari bilan monitoring qilinayotgan Linux endpoint |

Yuqoridagi **"Labni ishga tushirish"** tugmasini bosing.
Dashboard **"Wazuhni ochish ↗"** ko'rsatilgach, `admin` va ko'rsatilgan parol bilan kiring.

Quyidagi savollarga dashboard'ni o'rganib javob bering.
""",
        "questions": [
            {
                "text": "Wazuh Dashboard ishlatadigan standart HTTPS porti qaysi?",
                "answer": "443",
                "hint": "Bu standart HTTPS porti — Wazuh'ga xos emas.",
                "points": 10,
                "order": 1,
            },
            {
                "text": "Wazuh Dashboard uchun standart admin foydalanuvchi nomi nima?",
                "answer": "admin",
                "hint": "Session panelida ko'rsatilgan login ma'lumotlariga qarang.",
                "points": 10,
                "order": 2,
            },
        ],
    },
    {
        "title": "Wazuh Agentlari",
        "order": 2,
        "description": """\
Wazuh agentlari — monitoring qilinayotgan endpointlarga o'rnatiladigan yengil jarayonlar. Ular xavfsizlik hodisalarini to'playdi, tekshiruvlar o'tkazadi va ma'lumotlarni Wazuh Managerga yuboradi.

Dashboard'da chap menyudan **Agents** bo'limiga o'ting.

Siz bitta ro'yxatdan o'tgan agent ko'rishingiz kerak: sizning Ubuntu konteyneringiz. Uning tafsilotlarini o'rganing — OS, versiya, ro'yxatdan o'tish vaqti va faol guruhlar.

> **Maslahat:** Agent statusi, OS va guruhlar ma'lumotlari agent tafsilotlari sahifasida ko'rinadi.
""",
        "questions": [
            {
                "text": "Labingizdagi agentning holati qanday? (bir so'z, kichik harflar)",
                "answer": "active",
                "hint": "Agents ro'yxatiga qarang — status ustuniga e'tibor bering.",
                "points": 10,
                "order": 1,
            },
            {
                "text": "Agent qaysi operatsion tizim oilasini ko'rsatadi?",
                "answer": "ubuntu",
                "hint": "Agent OS agent tafsilotlari panelida ko'rsatiladi.",
                "points": 10,
                "order": 2,
            },
            {
                "text": "Wazuh Manager agentlardan hodisalarni qabul qilish uchun qaysi portni ishlatadi?",
                "answer": "1514",
                "hint": "Bu standart TCP/UDP agent aloqa porti.",
                "points": 15,
                "order": 3,
            },
        ],
    },
    {
        "title": "Log Tahlili va SIEM",
        "order": 3,
        "description": """\
Wazuh agentlardan kelgan loglarni real vaqtda tahlil qiladi va qoidalar to'plami (50,000+ o'rnatilgan qoidalar) asosida ogohlantirishlar yaratadi.

Sizning Ubuntu agentingiz ishga tushishda bir nechta hujumlarni avtomatik ravishda simulyatsiya qildi:

- **10 ta muvaffaqiyatsiz SSH login urinishi** tashqi IP dan
- **Imtiyozlarni oshirish urinishi** (sudo suiiste'moli)
- **Shubhali tarmoq vositasining** bajarilishi

Dashboard'da **Events** (yoki eski versiyalarda **Security Events**) bo'limiga o'ting va agentingiz bo'yicha filtrlang.

```
Tavsiya etilgan filter:
agent.name: ubuntu-agent
rule.groups: authentication
```
""",
        "questions": [
            {
                "text": "SSH autentifikatsiya muvaffaqiyatsizligi uchun Wazuh qoidasi ID si qanday?",
                "answer": "5760",
                "hint": "SSH login xatolarini filtrlashda qoida ID ustuniga qarang.",
                "points": 15,
                "order": 1,
            },
            {
                "text": "Brute force hisob ma'lumotlariga hujumlarga mos MITRE ATT&CK Technique ID si qanday?",
                "answer": "T1110",
                "hint": "Wazuh'dagi SSH brute force ogohlantirishidagi MITRE tegini tekshiring.",
                "points": 15,
                "order": 2,
            },
            {
                "text": "Wazuh'da autentifikatsiya hodisalarini boshqaruvchi qoida guruhi nomi nima?",
                "answer": "authentication",
                "hint": "SSH bilan bog'liq ogohlantirishdagi 'groups' maydoniga qarang.",
                "points": 10,
                "order": 3,
            },
            {
                "text": "Wazuh'da yuqori darajadagi xavf-xatar hodisasini ko'rsatuvchi qoida darajasi (level) qanday?",
                "answer": "12",
                "hint": "Wazuh darajalari 0–15 oralig'ida. Yuqori xavf-xatar 12 dan boshlanadi.",
                "points": 10,
                "order": 4,
            },
        ],
    },
    {
        "title": "Fayl Yaxlitligini Monitoring (FIM)",
        "order": 4,
        "description": """\
Wazuh'ning **File Integrity Monitoring (FIM)** moduli muhim kataloglardagi o'zgarishlarni — qo'shish, o'zgartirish va o'chirishlarni kuzatadi.

Ubuntu agenti standart holda `/etc`, `/usr/bin`, `/usr/sbin` va `/root` kataloglarini monitoring qiladi.

Ishga tushishda agent `/etc/ctf_flag.txt` faylini yaratdi va `/etc/hosts` faylini o'zgartirdi. Bu hodisalarni ko'rish uchun Dashboard'da **Integrity Monitoring** bo'limiga o'ting.

Har bir ogohlantirishni kengaytirib fayl xeshi, ruxsatlar, egasi va o'zgartirish vaqtini ko'rishingiz mumkin.

![FIM hodisalari Integrity Monitoring bo'limida ko'rsatiladi](https://documentation.wazuh.com/current/_images/fim-dashboard.png)
""",
        "questions": [
            {
                "text": "Monitoring qilinayotgan fayl qo'shilganda ishga tushadigan Wazuh qoidasi ID si qanday?",
                "answer": "554",
                "hint": "Integrity Monitoring'dagi 'Fayl qo'shildi' hodisasidagi qoida ID siga qarang.",
                "points": 15,
                "order": 1,
            },
            {
                "text": "Hujum simulyatsiyasi tomonidan /etc katalogida yaratilgan shubhali fayl nomi nima?",
                "answer": "ctf_flag.txt",
                "hint": "/etc bo'yicha filtrlangan Integrity Monitoring hodisalarini tekshiring.",
                "points": 20,
                "order": 2,
            },
            {
                "text": "Wazuh Dashboard'da fayl o'zgarishi hodisalarini ko'rsatuvchi modul nomi nima?",
                "answer": "Integrity Monitoring",
                "hint": "Chap paneldagi Security modules bo'limiga qarang.",
                "points": 10,
                "order": 3,
            },
        ],
    },
    {
        "title": "Zaifliklarni Aniqlash",
        "order": 5,
        "description": """\
Wazuh'ning **Vulnerability Detector** moduli o'rnatilgan paketlarni ma'lum CVE ma'lumotlar bazalari (NVD, Debian, RedHat va boshqalar) bilan solishtiradi va zaif dasturlar uchun ogohlantirishlar chiqaradi.

Dashboard'da **Vulnerability Detection** bo'limiga o'ting. Zaiflik hisobotini ko'rish uchun agentingizni tanlang.

CVE'lar og'irlik darajasi bo'yicha tartiblangan bo'ladi: **Critical**, **High**, **Medium**, **Low**.

| CVSS bali | Daraja |
|---|---|
| 9.0–10.0 | Critical |
| 7.0–8.9 | High |
| 4.0–6.9 | Medium |
| 0.1–3.9 | Low |
""",
        "questions": [
            {
                "text": "CVE nima degan ma'noni anglatadi? (inglizcha to'liq nomi)",
                "answer": "Common Vulnerabilities and Exposures",
                "hint": "Bu ommaviy oshkor etilgan zaifliklar uchun standart nomlash sxemasi.",
                "points": 10,
                "order": 1,
            },
            {
                "text": "Wazuh zaifliklar uchun ishlatiladigan eng yuqori CVSS og'irlik belgisi nima?",
                "answer": "Critical",
                "hint": "CVSS bali 9.0–10.0 bo'lgan zaifliklar ushbu belgiga ega.",
                "points": 10,
                "order": 2,
            },
            {
                "text": "Zaiflik skanerlash natijalarini dasturiy usulda olish uchun so'ralanadigan Wazuh API porti qaysi?",
                "answer": "55000",
                "hint": "Bu session panelida ko'rsatilgan Wazuh RESTful API porti.",
                "points": 15,
                "order": 3,
            },
        ],
    },
    {
        "title": "Wazuh API va Qoidalar",
        "order": 6,
        "description": """\
Wazuh **55000** portida RESTful API taqdim etadi — u orqali agentlar, qoidalar, dekoderlar va ogohlantirishlarni dasturiy ravishda so'rash mumkin.

Brauzeringizdan yoki Ubuntu agent shelidan so'rov yuboring:

```bash
curl -k -u wazuh-wui:<PAROL> https://wazuh.manager:55000/
```

Shuningdek, to'liq qoidalar to'plamini ko'rish va maxsus qoidalar yaratish uchun Dashboard'da **Management → Rules** bo'limini o'rganing.

> **Maslahat:** `wazuh-wui` foydalanuvchisi uchun API parolini session panelida ko'rishingiz mumkin.
""",
        "questions": [
            {
                "text": "Wazuh API agent ma'lumotlarini olish uchun qaysi HTTP metodidan foydalanadi? (katta harflar)",
                "answer": "GET",
                "hint": "REST API'larida faqat o'qish uchun so'rovlar bu standart metoddan foydalanadi.",
                "points": 10,
                "order": 1,
            },
            {
                "text": "Bu labda sozlangan API foydalanuvchi nomi nima?",
                "answer": "wazuh-wui",
                "hint": "Session panelida ko'rsatilgan login ma'lumotlariga qarang.",
                "points": 10,
                "order": 2,
            },
            {
                "text": "Wazuh qoidalarida qoida og'irligini (0–15) belgilovchi XML atribut nomi nima?",
                "answer": "level",
                "hint": "Management → Rules bo'limida istalgan qoidani oching va XML atributlariga qarang.",
                "points": 15,
                "order": 3,
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Wazuh xavfsizlik laboratoriyasi xonasini ma'lumotlar bilan to'ldirish."

    def handle(self, *args, **options):
        room, created = Room.objects.get_or_create(
            slug=ROOM["slug"],
            defaults={
                "title": ROOM["title"],
                "description": ROOM["description"],
                "difficulty": ROOM["difficulty"],
                "has_lab": ROOM["has_lab"],
                "is_active": True,
            },
        )
        if not created:
            # Update has_lab if already exists
            room.has_lab = ROOM["has_lab"]
            room.title = ROOM["title"]
            room.description = ROOM["description"]
            room.save(update_fields=["has_lab", "title", "description"])
            self.stdout.write(f"Xona mavjud: {room.title} (yangilandi)")
        else:
            self.stdout.write(self.style.SUCCESS(f"Xona yaratildi: {room.title}"))

        for task_data in TASKS:
            task, t_created = Task.objects.get_or_create(
                room=room,
                order=task_data["order"],
                defaults={
                    "title": task_data["title"],
                    "description": task_data["description"],
                },
            )
            if not t_created:
                task.title = task_data["title"]
                task.description = task_data["description"]
                task.save(update_fields=["title", "description"])
            else:
                self.stdout.write(f"  + Vazifa {task_data['order']}: {task_data['title']}")

            for q_data in task_data.get("questions", []):
                q, q_created = Question.objects.get_or_create(
                    task=task,
                    order=q_data["order"],
                    defaults={
                        "text": q_data["text"],
                        "answer": q_data["answer"],
                        "hint": q_data.get("hint", ""),
                        "points": q_data.get("points", 10),
                    },
                )
                if not q_created:
                    q.text = q_data["text"]
                    q.hint = q_data.get("hint", "")
                    q.save(update_fields=["text", "hint"])
                else:
                    self.stdout.write(f"      S{q_data['order']}: {q_data['text'][:60]}…")

        total = sum(q["points"] for t in TASKS for q in t.get("questions", []))
        self.stdout.write(self.style.SUCCESS(
            f"\nTayyor! '{room.title}' xonasi — {total} ball."
        ))
