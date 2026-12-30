import re, json, html, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
TPL = R + 'reader/tpl.html'
raw = open(R + 'text/النص.md', encoding='utf-8').read()

notes = []
def mdlinks(t): return re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
def plain(s): return html.escape(re.sub(r'<[^>]+>', '', s), quote=True)

def fid(n, s): return f'f{n}' + ('a' if s == 'أ' else 'b')
def inline(s):
    s = re.sub(r'\{R:([^}]*)\}', r'<span class="r">\1</span>', s)
    s = re.sub(r'\{RA:([^}]*)\}', r'<span class="r"><span class="add">\1</span></span>', s)   # matn added in the margin
    s = re.sub(r'\{RU:([^}]*)\}', r'<span class="r"><span class="u">\1</span></span>', s)     # matn, uncertain reading
    s = re.sub(r'\{ADD:([^}]*)\}', r'<span class="add">\1</span>', s)
    s = re.sub(r'\{U:([^}]*)\}', r'<span class="u">\1</span>', s)
    s = re.sub(r'\{Q:([^|}]*)\|([^}]*)\}', r'<span class="q">﴿\1﴾</span> <span class="src">[\2]</span>', s)
    s = re.sub(r'\{QR:([^}]*)\}', r'<span class="q">﴿\1﴾</span>', s)
    def fn(m):
        notes.append(m.group(1)); n = len(notes)
        return f'<button class="fn" data-n="{n}" data-note="{plain(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", m.group(1)))}" aria-label="هامش {n}">{n}</button>'
    s = re.sub(r'\{FN:([^}]*)\}', fn, s)
    s = re.sub(r'\[(\d+)([أب])\]', lambda m: f'<button class="f" data-f="{m.group(1)}{m.group(2)}" id="{fid(m.group(1), m.group(2))}">{m.group(1)}{m.group(2)}</button>', s)
    return s

# tokenise into blocks
blocks = []   # (type, text)
pending = ''
idx = None
for line in raw.split('\n'):
    line = line.rstrip()
    if not line: continue
    m = re.fullmatch(r'\[\d+[أب]\]', line)
    if m: pending += line + ' '; continue
    if line.startswith('<!--SEC'):
        blocks.append(('sec', line)); continue
    if line == '{IDX}':
        idx = []
        continue
    if line == '{/IDX}':
        blocks.append(('table', idx))
        idx = None
        continue
    if idx is not None:
        idx.append(line.split('|'))
        continue
    if line.startswith('### '):
        blocks.append(('fasl', pending + line[4:]))
        pending = ''
        continue
    if line.startswith('## '):
        blocks.append(('h2', pending + line[3:])); pending = ''; continue
    if re.match(r'(\{R:)?بسم الله الرحمن الرحيم', line) and len(line) < 60:
        blocks.append(('basmala', pending + line)); pending = ''; continue
    vm = re.fullmatch(r'\{V:([^|}]*)\|([^}]*)\}((?:\{FN:[^}]*\})?)', line)
    if vm:
        verse = vm.group(1) + ' *** ' + vm.group(2) + vm.group(3)
        if pending and blocks and blocks[-1][0] == 'poem':
            blocks[-1] = ('poem', blocks[-1][1] + '<br>' + pending + verse)
        elif blocks and blocks[-1][0] == 'poem':
            blocks[-1] = ('poem', blocks[-1][1] + '<br>' + verse)
        else:
            blocks.append(('poem', pending + verse))
        pending = ''; continue
    # prose
    if pending and blocks and blocks[-1][0] == 'p' and not re.search(r'[.؟!]$', re.sub(r'\{FN:[^}]*\}$', '', blocks[-1][1])):
        blocks[-1] = ('p', blocks[-1][1] + ' ' + pending + line)
    else:
        blocks.append(('p', pending + line))
    pending = ''

out = []; k = 0; c = 0; fc = 0; pn = 0
for t, s in blocks:
    if t == 'sec':
        k += 1; title = re.search(r'SEC:\s*(.*?)-->', s).group(1)
        out.append(f'<h3 class="sec" id="s{k}"><span>{title}</span><em title="عنوان مضاف من المحقق، ليس في الأصل">من المحقق</em></h3>')
    elif t == 'h2':
        c += 1; out.append(f'<h2 id="b{c}">{inline(s)}</h2>')
    elif t == 'fasl':
        fc += 1
        out.append(f'<h3 class="fasl">{inline(s)}</h3>')
    elif t == 'table':
        rows = ''.join(f'<tr><td>{b}</td><td><a class="ixp" href="#p{a}" data-f="{a}">{a}</a></td></tr>' for a, b in s)
        out.append(f'<table class="fhr"><thead><tr><th>الموضوع</th><th>عدد</th></tr></thead><tbody>{rows}</tbody></table>')
    elif t == 'basmala':
        pn += 1; out.append(f'<p class="basmala" id="p_{pn}">{inline(s)}</p>')
    elif t == 'poem':
        pn += 1; out.append(f'<p class="poem" id="p_{pn}">{inline(s)}</p>')
    else:
        pn += 1; out.append(f'<p id="p_{pn}">{inline(s)}</p>')
text = '\n'.join(out)
pages = re.findall(r'<button class="f" data-f="(\d+[أب])"', text)
assert len(pages) == len(set(pages))
folios = {p: f'f{int(p[:-1]):02d}' + ('a' if p[-1] == 'أ' else 'b') for p in pages}

t = open(TPL, encoding='utf-8').read()
# audio: kept when reader/site/audio/map.json exists (tools/tts/README.md), else stripped
AUDIO_MAP = R + 'reader/site/audio/map.json'
HAS_AUDIO = os.path.exists(AUDIO_MAP)
for a, b in [] if HAS_AUDIO else [('<!--AUDIO-BTN-->', '<!--AUDIO-BTN-END-->'), ('<!--AUDIO-NOTE-->', '<!--AUDIO-NOTE-END-->'), ('<!--AUDIO-HTML-->', '<!--AUDIO-HTML-END-->'), ('/*AUDIO-JS*/', '/*AUDIO-JS-END*/'), ('/*AUDIO-CSS*/', '/*AUDIO-CSS-END*/')]:
    t = re.sub(re.escape(a) + '.*?' + re.escape(b), '', t, flags=re.S)
TITLE = 'الفوائد المزهرة في شرح الدرة المنتضرة — أحمد السجاعي'
t = t.replace('<title>تحفة ذوي الألباب في محاسن الآداب — العلائي</title>', f'<title>{TITLE}</title>\n<meta name="claude:search" content="قارئ تفاعلي لتحقيق مخطوطة عربية في الفقه الشافعي: شرح السجاعي على منظومة الشرنبلالي في النجاسات المعفو عنها. يعرض النص المحقق في الوسط وصورة صفحة المخطوطة بجانبه، مع فهرس وبحث وهوامش ودراسة. نشرة إلكترونية، تحقيق مخطوطات، كتاب تراثي.">')
t = t.replace('<b>تحفة ذوي الألباب في محاسن الآداب</b><small>البدر محمد بن أحمد العلائي الحنفي (ولد 856هـ) · بخط المؤلف، 890هـ · برنستون، جاريت 1366Y</small>',
              '<b>الفوائد المزهرة في شرح الدرة المنتضرة</b><small>أحمد بن أحمد السجاعي الشافعي (ت 1197هـ) · نسخة كُتبت في حياة المؤلف، 1176هـ · مكتبة مكة المكرمة</small>')
t = t.replace('الورقة <b id="curF">2ب</b><span class="tot"> من 58</span>', 'الورقة <b id="curF">1أ</b><span class="tot"> من 42</span>')
t = t.replace('الأصل المخطوط · الورقة <b id="msF">2ب</b>', 'الأصل المخطوط · الورقة <b id="msF">1أ</b>')
t = t.replace('<label for="addT">تمييز إلحاقات المؤلف في الحواشي</label>', '<label for="addT">تمييز ما أُلحق في هوامش الأصل</label>')
t = t.replace('<label for="srcT">إظهار الإحالات إلى «الجامع» وأرقام الآيات</label>', '<label for="srcT">إظهار أرقام الآيات</label>')
t = t.replace('placeholder="ابحث في النص… مثال: الحكمة"', 'placeholder="ابحث في النص… مثال: البراغيث"')
WAQF = '<div class="waqf"><div class="wt">هذا التحقيق وقفٌ لله تعالى</div><div class="wd">تمّ إنجازه عبر استخدام أدوات الذكاء الاصطناعي — أحد مشاريع <b>سامح شاكر عبد العزيز</b> الخيرية</div><div class="wh">@samehshakeraly</div></div>'
about = re.search(r'<div class="sample">.*?</details>', t, flags=re.S).group(0)
NEW_ABOUT = WAQF + '''<div class="sample">النصّ كاملًا من صفحة العنوان إلى قيد الفراغ (1أ–42ب)، ومعه الدراسة والفهارس (24 ديسمبر 2026). لم يراجعه مختصّ بعد.</div>
  <details class="about"><summary>عن المخطوطة وطريقة التحقيق</summary><div class="in">
   <p style="font-size:15px;line-height:1.95;margin:0 0 .6em">شرحٌ للشيخ أحمد بن أحمد السجاعي الشافعي الأزهري (ت 1197هـ) على منظومة «الدرة المنتضرة» لشهاب الدين أحمد الشرنبلالي الشافعي، في النجاسات المعفوّ عنها. والنسخة كتبها أحمد بن عطية البوشي (؟) بالجامع الأزهر، وفرغ منها غرة رجب سنة 1176هـ في حياة المؤلف، وعلى صفحة عنوانها تقريظ الشمس الحفناوي، شيخ المؤلف، منقولًا من خطّه. وأصلها في مكتبة مكة المكرمة (41 فقه شافعي)، وصورتها من شبكة الألوكة. ثم قوبل النص كله بنسخة ثانية رمزها «ب»، كُتبت سنة 1291هـ.</p>
   <ul>
    <li>الإملاء حديث، وعلامات الترقيم وتقسيم الفقرات من وضع المحقق.</li>
    <li>رقم الورقة في النص مثل <span class="f" style="cursor:default">12ب</span> يدل على بداية الصفحة في الأصل، والضغط عليه يعرض صورتها. و«أ» وجه الورقة، و«ب» ظهرها.</li>
    <li><span class="r">ما كان بالأحمر</span> فهو كلام المنظومة المشروحة، كما ميّزه الناسخ بالحمرة، أو بخطٍّ أحمر فوقه (11أ–12ب). وباقي النصّ كلام الشارح.</li>
    <li>الآيات بين ﴿ ﴾ ورقمها بين [ ].</li>
    <li><span class="add">ما كان بخلفية زرقاء فاتحة</span> فهو ملحقٌ في هامش الأصل أو بين أسطره.</li>
    <li><span class="u">ما تحته خط منقّط أزرق</span> قراءةٌ ظنية.</li>
    <li>العناوين الزرقاء الصغيرة مضافة من المحقق للتسهيل، وليست في الأصل.</li>
    <li>الهوامش نصّية: ما في الأصل من خطأ أو إلحاق أو تعليق في الهامش، وما خالفت فيه النسخة ب، وما حُسمت به قراءةٌ من المصادر. وتفسير رموز الفقهاء (ع ش، ق ل، م ر…) في الدراسة.</li>
   </ul></div></details>'''
t = t.replace(about, NEW_ABOUT)
STUDY = open(R + 'reader/study.html', encoding='utf-8').read() if os.path.exists(R + 'reader/study.html') else ''
t = t.replace('{{STUDY}}', STUDY).replace('{{AUDIO_MAP}}', open(AUDIO_MAP).read().strip() if HAS_AUDIO else '{}').replace('{{INDEX}}', open(R + 'reader/idx.html', encoding='utf-8').read() if os.path.exists(R + 'reader/idx.html') else '')
END = ''
notes_html = ''.join(f'<li id="n{i+1}">{mdlinks(n)}</li>' for i, n in enumerate(notes))
t = t.replace('{{TEXT}}', text).replace('{{NOTES}}', notes_html).replace('{{FOLIOS}}', json.dumps(folios, ensure_ascii=False)).replace('{{END}}', END)
t = t.replace("pop.textContent=b.dataset.note;", "{const li=document.getElementById('n'+b.dataset.n);if(li)pop.innerHTML=li.innerHTML;else pop.textContent=b.dataset.note}")
t = t.replace('.notes li:target{', '.notes a,.pop a{color:var(--gold)}.notes li:target{')
IXJS = "$$('#idx a.ixp, #study a.ixp, #read a.ixp').forEach(a=>a.onclick=e=>{e.preventDefault();const f=a.dataset.f;show(f);const b=$(`#read .f[data-f=\"${f}\"]`);if(b){b.scrollIntoView({block:'start',behavior:'instant'});scrollBy({top:-innerHeight*0.25,behavior:'instant'})}if(narrow()){$('#ms').classList.add('sheet');$('#scrim').hidden=false}});"
anchor = "$('#prevF').onclick="
assert t.count(anchor) == 1
# a tap on the verse, hadith or line itself goes to its first place
ROWJS = "$$('#idx table.ixt tbody tr, #idx .ixh li, #idx .srcl li').forEach(r=>{if(!r.querySelector('a.ixp'))return;r.classList.add('go');r.addEventListener('click',e=>{if(!e.target.closest('a,summary')&&!String(getSelection()))r.querySelector('a.ixp').click()})});"
t = t.replace(anchor, IXJS + '\n' + ROWJS + '\n' + anchor)
head, body = t.split('</style>', 1)
head += '.study a.ixp{color:var(--gold);text-decoration:none;font-variant-numeric:tabular-nums;padding:0 1px}.study a.ixp:hover{text-decoration:underline}.study table.ixt tbody th{width:auto;text-align:center}\n'
head += '.read table.fhr{width:min(100%,34em);margin:.6em auto 1em;border-collapse:collapse;font-family:var(--font);font-size:calc(var(--fs) - 2px)}.read table.fhr th{font:600 14px var(--ui);color:var(--soft);text-align:start;padding:4px 8px}.read table.fhr td{border-top:1px solid var(--line);padding:7px 8px;line-height:1.7}.read table.fhr td:last-child,.read table.fhr th:last-child{text-align:center;width:4em}.read table.fhr a{color:var(--gold);text-decoration:none}\n'
head += '.read p.basmala{text-align:center;font-family:var(--quran);font-weight:700;font-size:calc(var(--fs) + 2px)}\n'
t = '<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n' + head + '</style>\n</head>\n<body>' + body + '\n</body>\n</html>\n'
open(R + 'reader/site/index.html', 'w', encoding='utf-8').write(t)
print( 'paras', pn, 'secs', k, 'h2', c, 'fasl', fc, 'notes', len(notes),
      'folios', len(pages), 'imgs ok', all(os.path.exists(R + 'reader/site/pages/' + v + '.jpg') for v in folios.values()),
      'idx', t.count('class="ixp"'), 'leftover', re.findall(r'\{[A-Z]+:|\(red|\{\{', t)[:10])
