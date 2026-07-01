import sqlite3, re, os, time
D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, "stardict.db")
CMU = os.path.join(D, "cmudict.dict")
TAT = os.path.join(D, "eng_sentences.tsv")
OUT = os.path.join(D, "clover-dict.db")
if os.path.exists(OUT): os.remove(OUT)
t0 = time.time()

out = sqlite3.connect(OUT)
out.executescript("""
PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
CREATE TABLE entries (word TEXT PRIMARY KEY, display TEXT, phonetic TEXT, translation TEXT,
  definition TEXT, pos TEXT, collins INTEGER, oxford INTEGER, bnc INTEGER, frq INTEGER, tag TEXT, exchange TEXT);
CREATE TABLE cmu (word TEXT PRIMARY KEY, arpabet TEXT);
CREATE TABLE sentences (id INTEGER PRIMARY KEY, text TEXT);
CREATE TABLE examples (word TEXT, sid INTEGER, ord INTEGER);
""")

# 1) ECDICT single-word entries
src = sqlite3.connect(SRC)
rows = src.execute("SELECT word,phonetic,translation,definition,pos,collins,oxford,bnc,frq,tag,exchange FROM stardict")
words = set(); batch=[]; n=0
for w,ph,tr,df,pos,col,ox,bnc,frq,tag,exc in rows:
    if not w or ' ' in w or '\t' in w: continue      # single tokens only
    lw = w.lower()
    if lw in words: continue
    words.add(lw); batch.append((lw,w,ph,tr,df,pos,col,ox,bnc,frq,tag,exc)); n+=1
    if len(batch)>=20000: out.executemany("INSERT OR IGNORE INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", batch); batch=[]
if batch: out.executemany("INSERT OR IGNORE INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", batch)
out.commit(); print(f"[{time.time()-t0:.0f}s] entries: {n} single-word (of 3.4M)")

# 2) CMU (ARPABET); keep primary variant, strip stress digits optional -> keep as-is
cmu=[]; seen=set()
with open(CMU, encoding="utf-8", errors="ignore") as f:
    for line in f:
        line=line.strip()
        if not line or line.startswith(";;;"): continue
        parts=line.split(None,1)
        if len(parts)<2: continue
        w=parts[0]; 
        if w.endswith(")"): w=re.sub(r"\(\d+\)$","",w)   # variant marker
        lw=w.lower()
        if lw in seen: continue
        seen.add(lw); cmu.append((lw, parts[1].strip().split("#")[0].strip()))
out.executemany("INSERT OR IGNORE INTO cmu VALUES (?,?)", cmu); out.commit()
print(f"[{time.time()-t0:.0f}s] cmu: {len(cmu)}")

# 3) Tatoeba examples: <=3 short sentences per known word, prefer shorter
tok = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
K=3; LMIN=15; LMAX=110
sents=[]
with open(TAT, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p=line.rstrip("\n").split("\t")
        if len(p)<3: continue
        txt=p[2].strip()
        if LMIN<=len(txt)<=LMAX: sents.append(txt)
sents.sort(key=len)  # simplest first
print(f"[{time.time()-t0:.0f}s] tatoeba usable sentences: {len(sents)}")

count={}; kept_sent={}; ex=[]; sid_next=1
for txt in sents:
    toks={t.lower() for t in tok.findall(txt)}
    hit=[w for w in toks if w in words and count.get(w,0)<K]
    if not hit: continue
    sid=kept_sent.get(txt)
    if sid is None: sid=sid_next; kept_sent[txt]=sid; sid_next+=1
    for w in hit:
        c=count.get(w,0); ex.append((w,sid,c)); count[w]=c+1
    if len(ex)>=50000: out.executemany("INSERT INTO examples VALUES (?,?,?)", ex); ex=[]
if ex: out.executemany("INSERT INTO examples VALUES (?,?,?)", ex)
out.executemany("INSERT INTO sentences VALUES (?,?)", [(v,k) for k,v in kept_sent.items()])
out.commit()
print(f"[{time.time()-t0:.0f}s] examples: {sum(count.values())} links, {len(kept_sent)} sentences, {len(count)} words covered")

out.executescript("CREATE INDEX idx_ex_word ON examples(word); VACUUM;")
out.commit(); out.close()
print(f"[{time.time()-t0:.0f}s] DONE size={os.path.getsize(OUT)/1e6:.0f}MB -> {OUT}")
