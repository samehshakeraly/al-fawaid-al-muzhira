# -*- coding: utf-8 -*-
"""Build the automatic indexes (آيات، حديث، أعلام، كتب، أماكن) from text/النص.md.

Ayat come straight from their tags. Persons, books and places come from the
pattern lists below; every page number is computed from the text, never typed.
Editor's material is excluded: footnotes {FN:}, section titles <!--SEC-->, and
the Qur'an text {Q:} (from the persons/books scan).
Run: python3 tools/indexes.py   -> writes reader/idx.html, prints a hit report.
"""
import re, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
raw = open(R + 'text/النص.md', encoding='utf-8').read()

AR_DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')
pages_at = [(m.start(), (int(m.group(1)), m.group(2))) for m in re.finditer(r'\[(\d+)([أب])\]', raw)]
def page_of(i):
    p = (1, 'أ')
    for s, n in pages_at:
        if s <= i: p = n
        else: break
    return p

# ---------- normalised scan text with a map back to raw positions ----------
def blank(s, pat):
    return re.sub(pat, lambda m: ' ' * len(m.group(0)), s, flags=re.S)
scan = raw
scan = blank(scan, r'\{FN:[^}]*\}')          # editor's footnotes
scan = blank(scan, r'<!--.*?-->')            # editor's section titles
scan = blank(scan, r'\{QR?:[^}]*\}')           # Qur'an text
scan = blank(scan, r'\[\d+[أب]\]')               # page marks
norm, pos = [], []
i = 0
while i < len(scan):
    m = re.match(r'\{(?:ADD|RA|RU|R|U|V):', scan[i:])
    if m: i += len(m.group(0)); continue
    ch = scan[i]
    if ch in '{}|': ch = ' '
    if AR_DIAC.match(ch): i += 1; continue
    if ch == '\n': ch = ' '
    norm.append(ch); pos.append(i); i += 1
# collapse runs of spaces while keeping the map
N, P = [], []
for ch, p in zip(norm, pos):
    if ch == ' ' and N and N[-1] == ' ': continue
    N.append(ch); P.append(p)
norm = ''.join(N)

def hits(pats):
    out = {}
    for pat in pats:
        for m in re.finditer(pat, norm):
            pg = page_of(P[m.start()])
            out.setdefault(pg, []).append(norm[max(0, m.start()-25):m.end()+15])
    return out

import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gazetteer import PERSONS, BOOKS, PLACES, HADITH

# ---------- sorting ----------
def skey(s):
    s = AR_DIAC.sub('', s)
    s = re.sub('[أإآ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي')
    s = re.sub(r'(^| )ال', r'\1', s)
    s = re.sub(r'[^\u0621-\u064A ]', '', s)
    return s

def plinks(pgs):
    return '، '.join(f'<a class="ixp" href="#f{n}{"a" if s == "أ" else "b"}" data-f="{n}{s}">{n}{s}</a>' for n, s in sorted(pgs))

report = []
def entries(lst, kind):
    rows = []
    for name, desc, pats in lst:
        h = hits(pats)
        if not h:
            sys.exit(f'NO HIT: {kind} {name}')
        report.append((kind, name, {k: v for k, v in sorted(h.items())}))
        rows.append((skey(name), name, desc, sorted(h)))
    rows.sort(key=lambda r: (r[0], r[2]))
    return rows

persons = entries(PERSONS, 'علم')
books = entries(BOOKS, 'كتاب')
places = entries(PLACES, 'موضع')

def ul(rows):
    out = ['<ul class="ixa">']
    for _, name, desc, pgs in rows:
        d = f' <span class="rd">({desc})</span>' if desc else ''
        out.append(f'<li><b>{name}</b>{d}: {plinks(pgs)}</li>')
    out.append('</ul>')
    return '\n'.join(out)

# ---------- ayat ----------
SURA = {'الفاتحة':1,'البقرة':2,'آل عمران':3,'النساء':4,'المائدة':5,'الأنعام':6,'الأعراف':7,'الأنفال':8,'التوبة':9,'يونس':10,'هود':11,'يوسف':12,
        'الرعد':13,'إبراهيم':14,'الحجر':15,'النحل':16,'الإسراء':17,'الكهف':18,'مريم':19,'طه':20,'الأنبياء':21,'الحج':22,'المؤمنون':23,'النور':24,
        'الفرقان':25,'الشعراء':26,'النمل':27,'القصص':28,'العنكبوت':29,'الروم':30,'لقمان':31,'السجدة':32,'الأحزاب':33,'سبأ':34,'فاطر':35,'يس':36,
        'الصافات':37,'ص':38,'الزمر':39,'غافر':40,'فصلت':41,'الشورى':42,'الزخرف':43,'الدخان':44,'الجاثية':45,'الأحقاف':46,'محمد':47,'الفتح':48,
        'الحجرات':49,'ق':50,'الذاريات':51,'الطور':52,'النجم':53,'القمر':54,'الرحمن':55,'الواقعة':56,'الحديد':57,'المجادلة':58,'الحشر':59,'القيامة':75,'المدثر':74,'التكوير':81,'الأعلى':87,'الضحى':93,'الغاشية':88}
ay = {}
qn = 0
for m in re.finditer(r'\{Q:([^|}]*)\|([^}]*)\}', raw):
    qn += 1
    sura, num = [x.strip() for x in m.group(2).split(':')]
    k = (SURA[sura], int(re.match(r'\d+', num).group(0)))
    e = ay.setdefault(k, {'text': '', 'ref': m.group(2).strip(), 'pages': set()})
    if len(m.group(1)) > len(e['text']): e['text'] = m.group(1)
    e['pages'].add(page_of(m.start()))
ay_rows = ['<table class="stt ixt"><thead><tr><th>الآية</th><th>السورة ورقمها</th><th>الورقة</th></tr></thead><tbody>']
for k in sorted(ay):
    e = ay[k]
    ay_rows.append(f'<tr><td><span class="q">﴿{e["text"]}﴾</span></td><td>{e["ref"]}</td><td>{plinks(e["pages"])}</td></tr>')
ay_rows.append('</tbody></table>')

# ---------- hadith ----------
had = []
for h in HADITH:
    ms = list(re.finditer('«' + re.escape(h), norm))
    if not ms: sys.exit(f'NO HIT: hadith {h}')
    had.append((skey(h), h, sorted({page_of(P[m.start()]) for m in ms})))
had.sort(key=lambda r: r[0])
had_ul = '<ul class="ixa ixh">\n' + '\n'.join(f'<li><b>{h}</b>: {plinks(p)}</li>' for _, h, p in had) + '\n</ul>'

out = f'''<details class="about study idx" id="idx"><summary>الفهارس: الآيات، والحديث، والأعلام، والكتب، والأماكن</summary><div class="in">
<p class="stlead">بُنيت هذه الفهارس آليًّا من النصّ المحقّق، والأرقام أرقام أوراق الأصل، والضغط على الرقم يعرض الصفحة. ولا يدخلها ما في الهوامش ولا العناوين المضافة من المحقّق. ولم يُفهرس اسم النبيّ ﷺ. وما بين ( ) بعد الاسم تعريفٌ من المحقّق، والترتيب على حروف المعجم بإسقاط «ال».</p>
<h3 class="st" id="ix1">١. فهرس الآيات ({len(ay)} آية في {qn} موضعًا)</h3>
<p class="stlead">مرتّبة على ترتيب المصحف.</p>
{''.join(ay_rows)}
<h3 class="st" id="ix2">٢. فهرس أطراف الحديث والأثر ({len(had)} طرفًا)</h3>
<p class="stlead">أوائل الأحاديث والآثار المنقولة بلفظها كما وردت في الكتاب. ولم تُخرَّج، ولا يُفهم من إيراد الحديث هنا حكمٌ على ثبوته.</p>
{had_ul}
<h3 class="st" id="ix3">٣. فهرس الأعلام ({len(persons)} علمًا)</h3>
<p class="stlead">يدخل فيه العَلَم إذا ذُكر باسمه أو كنيته أو لقبه أو بوصفٍ يعيّنه. ولم تُفهرس أسماء الكتب المشتقّة من أسماء أصحابها.</p>
{ul(persons)}
<h3 class="st" id="ix4">٤. فهرس الكتب ({len(books)} كتابًا)</h3>
<p class="stlead">الكتب التي سمّاها المؤلّف أو نقل عنها، بالاسم الذي ذكرها به. وأكثرها منقولٌ عنه بواسطة كتابٍ آخر.</p>
{ul(books)}
<h3 class="st" id="ix5">٥. فهرس الأماكن ({len(places)})</h3>
{ul(places)}
</div></details>
'''
open(R + 'reader/idx.html', 'w', encoding='utf-8').write(out)

if '-v' in sys.argv:
    for kind, name, h in report:
        print(f'== {kind}: {name}')
        for pg, ctx in h.items():
            for c in ctx: print(f'   {pg}: …{c}…')
print('hadith', len(had), 'ayat', len(ay), 'occ', qn, '| persons', len(persons), '| books', len(books), '| places', len(places))
