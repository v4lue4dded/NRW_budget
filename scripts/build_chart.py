#!/usr/bin/env python3
"""Build charts/einzelplan_ausgaben.html from the combined CSV: stacked bars, one per year,
one colored segment per Einzelplan (expenditure, Gruppe >= 400, final edition of each year).
Inputs next to this script: chart_data.json (values, names, families) and palette_final.json
(validated colors, stack order). Both are produced in the scratch workflow documented in the README.
"""
import json, os, sys, html
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(sys.argv[1], encoding="utf-8"))
pal = json.load(open(sys.argv[2], encoding="utf-8"))
out = sys.argv[3]
data["order"] = pal["order"]
payload = json.dumps({"data": data, "palette": pal}, ensure_ascii=False).replace("</", "<\\/")
template = open(os.path.join(HERE, "chart_template.html"), encoding="utf-8").read()
open(out, "w", encoding="utf-8").write(template.replace("/*__PAYLOAD__*/", payload))
print("wrote", out, os.path.getsize(out)//1024, "KB")
