import json, re, os, sys, time, hashlib
from urllib.request import urlopen, Request
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
mode = sys.argv[1]            # core | all
OUT = sys.argv[2]
m = json.load(open("manifest.json"))
def is_xls(u): return u.lower().endswith((".xls",".xlsx",".csv",".ods"))
def is_gesamt(u): return bool(re.search(r"gesamt", u.split("/")[-1], re.I)) and u.lower().endswith(".pdf")
def label(slug):
    y, _, n = slug.partition("_")
    if slug == "2027": return "2027_Entwurf"
    return f"{y}_Nachtrag_{n}" if n else y
jobs = []
for slug, d in m.items():
    for f in d["files"]:
        u = f["url"]
        if mode == "core" and not (is_xls(u) or is_gesamt(u)): continue
        if mode == "rest" and (is_xls(u) or is_gesamt(u)): continue
        if mode == "rest_nogesamt":
            if is_xls(u) or is_gesamt(u): continue
            if any(is_gesamt(g["url"]) for g in d["files"]): continue
        p = urlparse(u).path
        # strip /daten/hhXXXX.ges/daten/pdf/YYYY/ prefix -> keep relative structure (e.g. hh01/kap010.pdf)
        rel = re.sub(r"^/daten/hh[^/]+\.ges/daten/pdf/\d{4}/", "", p)
        rel = re.sub(r"^/daten/hh[^/]+\.ges/", "", rel)
        dest = os.path.join(OUT, label(slug), *rel.split("/"))
        jobs.append((u, dest))
def fetch(job):
    u, dest = job
    if os.path.exists(dest) and os.path.getsize(dest) > 0: return (u, dest, "skip", os.path.getsize(dest))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(3):
        try:
            req = Request(u, headers={"User-Agent":"Mozilla/5.0 (budget-archive)"})
            with urlopen(req, timeout=120) as r, open(dest + ".part", "wb") as fh:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk: break
                    fh.write(chunk)
            os.replace(dest + ".part", dest)
            return (u, dest, "ok", os.path.getsize(dest))
        except Exception as e:
            err = str(e); time.sleep(2)
    return (u, dest, "FAIL " + err, 0)
print("jobs:", len(jobs), file=sys.stderr)
ok = fail = skip = 0; total = 0
with ThreadPoolExecutor(8) as ex:
    for i,(u,dest,st,sz) in enumerate(ex.map(fetch, jobs), 1):
        total += sz
        if st == "ok": ok += 1
        elif st == "skip": skip += 1
        else: fail += 1; print("FAIL", u, st, file=sys.stderr)
        if i % 200 == 0: print(f"{i}/{len(jobs)} ok={ok} skip={skip} fail={fail} MB={total/1e6:.0f}", file=sys.stderr)
print(f"DONE ok={ok} skip={skip} fail={fail} MB={total/1e6:.1f}")
