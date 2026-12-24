import re,sys
s=open(sys.argv[1],encoding='utf-8').read(); bad=0
for i,l in enumerate(s.split('\n'),1):
    d=0
    for c in l:
        if c=='{':
            d+=1
            if d>1: print(i,'وسم داخل وسم:',l[:70]); bad+=1; break
        if c=='}': d-=1
        if d<0: print(i,'قوس زائد'); bad+=1; break
    if d>0: print(i,'قوس لم يغلق:',l[:70]); bad+=1
    for t in re.findall(r'\{([^:}]*)[:}]',l):
        if t not in('R','RU','RA','Q','QR','ADD','V','FN','U'): print(i,'وسم غير معروف',t); bad+=1
    if '{V:' in l and not re.fullmatch(r'\{V:[^|}]*\|[^|}]*\}(\{FN:[^}]*\})?',l.strip()): print(i,'سطر بيت غير سليم:',l[:70]); bad+=1
    for q in re.findall(r'\{Q:([^}]*)\}',l):
        if not re.search(r'\|[^|]+: ?\d+',q): print(i,'آية بلا رقم',q[:50]); bad+=1
    if re.search(r'\[\d+[أب]\]',l) and not re.fullmatch(r'\[\d+[أب]\]',l.strip()): print(i,'علامة الورقة ليست في سطر وحدها'); bad+=1
P=re.split(r'^\[(\d+[أب])\]$',s,flags=re.M)
for a,b in zip(P[1::2],P[2::2]): print(a,len(re.sub(r'\{FN:[^}]*\}|<!--.*?-->','',b).split()),'كلمة')
print('أخطاء',bad)
