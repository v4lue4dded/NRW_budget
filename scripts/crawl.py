import re, json, sys, html
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen, Request
from collections import deque

BASE = "https://www.haushalt.fm.nrw.de"
years = list(range(2002, 2028))
slugs = []
for y in years:
    slugs.append(str(y))
    for n in range(1, 6):
        slugs.append(f"{y}_{n}")

def get(url):
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (budget-archive-crawler)"})
        with urlopen(req, timeout=30) as r:
            if r.status != 200: return None
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return None

href_re = re.compile(r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', re.I | re.S)
tag_re = re.compile(r'<[^>]+>')
FILE_EXT = (".pdf", ".xls", ".xlsx", ".csv", ".zip", ".ods")

manifest = {}
for slug in slugs:
    root = f"{BASE}/daten/hh{slug}.ges/"
    seeds = [root + "daten/html/hp.html", root + "Start.html"]
    seen_pages, files = set(), {}
    q = deque()
    exists = False
    for s in seeds:
        q.append((s, 0))
    while q:
        url, depth = q.popleft()
        if url in seen_pages or depth > 4: continue
        seen_pages.add(url)
        body = get(url)
        if body is None: continue
        exists = True
        for href, text in href_re.findall(body):
            absu = urljoin(url, href.strip())
            absu = absu.replace("http://", "https://")
            p = urlparse(absu)
            text = html.unescape(tag_re.sub("", text)).strip()
            text = re.sub(r"\s+", " ", text)
            if p.path.lower().endswith(FILE_EXT):
                if absu not in files:
                    files[absu] = {"url": absu, "text": text, "page": url}
            elif absu.startswith(root) and p.path.lower().endswith(".html"):
                q.append((absu, depth + 1))
    if exists:
        manifest[slug] = {"root": root, "pages": sorted(seen_pages), "files": list(files.values())}
        print(slug, "pages:", len(seen_pages), "files:", len(files), file=sys.stderr)

json.dump(manifest, open("manifest.json", "w"), indent=1, ensure_ascii=False)
print("slugs found:", sorted(manifest.keys()))
