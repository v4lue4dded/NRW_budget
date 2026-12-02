#!/usr/bin/env python3
"""Inline data/explorer_data.json into the explorer templates and write docs/v02.html, v03.html, v04.html.

The built pages are single files: no fetch, no server, no external script; v04 also gets the vendored
crossfilter library (scripts/vendor/) in place of /*__CROSSFILTER__*/. They open from a
double-click, an e-mail attachment or a file sent through a messenger. Usage: python3 scripts/build_pages.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
data = open(os.path.join(ROOT, "data", "explorer_data.json"), encoding="utf-8").read().replace("</", "<\\/")
cf = open(os.path.join(HERE, "vendor", "crossfilter2-1.5.4.min.js"), encoding="utf-8").read()
assert "</script" not in cf and "<!--" not in cf   # must be safe inside a <script> element unchanged
for name in sorted(os.listdir(os.path.join(HERE, "templates"))):
    if not name.endswith(".html"): continue
    tpl = open(os.path.join(HERE, "templates", name), encoding="utf-8").read()
    assert "/*__DATA__*/" in tpl, name
    out = os.path.join(ROOT, "docs", name)
    open(out, "w", encoding="utf-8").write(tpl.replace("/*__DATA__*/", data).replace("/*__CROSSFILTER__*/", cf))
    print(f"wrote docs/{name}: {os.path.getsize(out)/1e6:.1f} MB", file=sys.stderr)
