#!/usr/bin/env python3
"""Render index.html from data.json. data.json is the single source of truth.
Edit data.json, run: python3 generate.py"""
import json, pathlib, html
d = json.loads(pathlib.Path("data.json").read_text())
s, qs = d["site"], d["questions"]
def esc(x): return html.escape(str(x))
def cls(n): return "s9" if n >= 6 else "s5" if n >= 3 else "s1"
def bar(n): return "b9" if n >= 6 else "b5" if n >= 3 else "b1"
rows = ""
for m in d["models"]:
    n = sum(m["answers"]); assert len(m["answers"]) == len(qs), m["name"]
    dots = "".join('<i class="on"></i>' if a else "<i></i>" for a in m["answers"])
    ev = m["evidence"]
    ev_html = (f'evidence: <a href="{esc(ev["url"])}">{esc(ev["label"])}</a>' if ev.get("primary")
               else f'evidence: <span class="flag">LACKS PRIMARY EVIDENCE</span> ({esc(ev["note"])})')
    rows += f'''<div class="row"><div class="name">{esc(m["name"])}<span class="co">{esc(m["company"])}</span></div><div class="score {cls(n)}">{n}<small>/{len(qs)}</small></div>
<div class="meter"><i class="{bar(n)}" style="width:{round(n/len(qs)*100)}%"></i></div><div class="dots" aria-label="{n} of {len(qs)}">{dots}</div><div class="fact"><span class="lic">{esc(m["class"])}</span><span class="lic">{esc(m["license"])}</span><span>{esc(m["fact"])}</span></div>
<div class="ev">{ev_html}</div></div>

'''
rubric = ", ".join(qs)
defs = d["definitions"]
legend = "".join(
  f'<div class="def"><b>{esc(v["term"])}</b><span>{esc(v["definition"])}'
  + (f' <a href="{esc(v["source"]["url"])}">{esc(v["source"]["label"])}</a>' if "source" in v else "")
  + "</span></div>" for v in defs.values())
legend += '<div class="def"><b>On this page</b><span>No row above is open source. The seventh dot is the difference.</span></div>'
tpl = pathlib.Path("template.html").read_text()
out = (tpl.replace("{{ROWS}}", rows).replace("{{RUBRIC}}", esc(rubric))
       .replace("{{UPDATED}}", esc(s["updated"])).replace("{{N}}", str(len(qs))).replace("{{LEGEND}}", legend))
pathlib.Path("index.html").write_text(out)
print("index.html rendered from data.json:", len(d["models"]), "models")
