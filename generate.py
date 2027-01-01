#!/usr/bin/env python3
"""Render index.html from data.json. data.json is the single source of truth.
Edit data.json, run: python3 generate.py"""
import json, pathlib, html, re, hashlib
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def act_label(u): return u[7:] if u.startswith("mailto:") else u.split("://",1)[1].rstrip("/")
def act_attrs(u): return "" if u.startswith("mailto:") else ' target="_blank" rel="noopener"'
def act_aria(u): return esc(act_label(u)) if u.startswith("mailto:") else esc(act_label(u))+" (opens in new tab)"
d = json.loads(pathlib.Path("data.json").read_text())
s, qs = d["site"], d["questions"]
# Cache busting for live readers (Chris, 2026-12-16): GitHub Pages sends
# its own cache headers and a meta tag cannot override them, so every
# page carries this build id and checks /version.json with no-store on
# load, on back-forward restore, and when the reader returns to the tab.
# A stale page reloads itself once to the current build, keeping scroll
# position, then cleans the version query out of the address bar. It
# never reloads while someone is reading in the foreground.
BUILD_ID = hashlib.sha256(pathlib.Path("data.json").read_bytes() + pathlib.Path("template.html").read_bytes() + pathlib.Path(__file__).read_bytes()).hexdigest()[:12]
CACHE_META = '<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"><meta http-equiv="Pragma" content="no-cache"><meta http-equiv="Expires" content="0">'
FRESH_JS = """<script>(function(){var build="__BUILD__";try{
var u=new URL(location.href);
if(u.searchParams.get("v")===build){u.searchParams.delete("v");var q=u.searchParams.toString();history.replaceState(null,"",u.pathname+(q?"?"+q:"")+u.hash);var sy=sessionStorage.getItem("lc-scroll-"+build);if(sy&&!u.hash){sessionStorage.removeItem("lc-scroll-"+build);requestAnimationFrame(function(){scrollTo(0,parseInt(sy,10)||0)})}}
function check(){fetch("/version.json?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()}).then(function(v){if(!v.build||v.build===build)return;var k="lc-fresh-"+v.build;if(sessionStorage.getItem(k))return;sessionStorage.setItem(k,"1");sessionStorage.setItem("lc-scroll-"+v.build,String(scrollY));var n=new URL(location.href);n.searchParams.set("v",v.build);location.replace(n.toString())}).catch(function(){})}
check();addEventListener("pageshow",function(e){if(e.persisted)check()});document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible")check()});
}catch(e){}})();</script>""".replace("__BUILD__", BUILD_ID)
def esc(x): return html.escape(str(x))
def cls(n): return "s9" if n >= 6 else "s5" if n >= 3 else "s1"
def bar(n): return "b9" if n >= 6 else "b5" if n >= 3 else "b1"
showcases = d.get("showcases", [])
names = {m["name"] for m in d["models"]}
scores = {m["name"]: sum(m["answers"]) for m in d["models"]}
for sc in showcases:
    assert sc["model"] in names, f"showcase model not on scoreboard: {sc['model']}"
    assert scores[sc["model"]] >= 6, f"showcases are for 6/{len(qs)} and above only: {sc['model']} is {scores[sc['model']]}/{len(qs)}"
    assert sc.get("url"), "showcase needs a url"
by_model = {}
for sc in showcases: by_model.setdefault(sc["model"], []).append(sc)
rows = ""
for m in d["models"]:
    n = sum(m["answers"]); assert len(m["answers"]) == len(qs), m["name"]
    dots = "".join('<i class="on"></i>' if a else "<i></i>" for a in m["answers"])
    ev = m["evidence"]
    ev_html = (f'evidence: <a href="{esc(ev["url"])}" target="_blank" rel="noopener" aria-label="{esc(ev["label"])} (opens in new tab)">{esc(ev["label"])}</a>' if ev.get("primary")
               else f'evidence: <span class="flag">LACKS PRIMARY EVIDENCE</span> ({esc(ev["note"])})')
    rows += f'''<div class="row" id="model-{slug(m["name"])}"><div class="name">{esc(m["name"])} <button class="copylink" aria-live="polite" data-anchor="model-{slug(m["name"])}" type="button">copy link</button><span class="co">{esc(m["company"])}</span></div><div class="score {cls(n)}">{n}<small>/{len(qs)}</small></div>
<div class="dots" role="img" aria-label="{n} of {len(qs)}">{dots}</div><div class="model-meta">{esc(m["class"])}. {esc(m["license"])}.</div><div class="model-fact">{esc(m["fact"])}</div><div class="model-meta ev">{ev_html}</div>
''' + (lambda scs: (f'<details class="scbox"><summary>{len(scs)} showcase{"s" if len(scs)!=1 else ""} <span>what this score bought</span></summary>' + ''.join(f'<div class="scitem"><a href="{esc(sc["url"])}" target="_blank" rel="noopener" aria-label="{esc(sc["title"])} (opens in new tab)">{esc(sc["title"])}</a><span>{esc(sc["outcome"])}</span></div>' for sc in scs) + '</details>') if scs else '')(by_model.get(m["name"], [])) + '''</div>

'''
rubric = ", ".join(qs)
opps=d.get("opportunities",[])
# Duplicate gate: same act link means same action, so it is one opportunity.
act_urls=[o["url"] for o in opps]
assert len(act_urls)==len(set(act_urls)), "duplicate opportunity: two cards share one act link"
titles=[o["title"] for o in opps]
assert len(titles)==len(set(titles)), "duplicate opportunity title"
# Two titles can differ yet slugify to one slug, which would silently
# overwrite a deep page and its preview, so reject slug collisions too.
opp_slugs=[slug(t) for t in titles]
assert len(opp_slugs)==len(set(opp_slugs)), "duplicate opportunity slug"
norm_act=[u.lower().rstrip("/") for u in act_urls]
assert len(norm_act)==len(set(norm_act)), "duplicate opportunity act link after normalization"
order=["Exploit","Ensure","Share","Ignore"]
# A mistyped decision would silently drop a card from the main list
# while still counting in the total and preview, so reject it here.
for o in opps:
    assert o["decision"] in order, f"decision must be one of {order}: {o['title']}"
def tape_html(o):
    return f'<div class="tape" aria-hidden="true">{esc(o["review"])}</div>' if o.get("review") else ""
OPENNESS_LABELS={"open source":"Open source","open weights":"Open weights","both":"Open source + open weights","unlicensed":"No weights license"}
def kind_html(o):
    assert o.get("openness") in OPENNESS_LABELS, f"opportunity needs a known openness label: {o['title']}"
    return f'<span class="kind-tape">{OPENNESS_LABELS[o["openness"]]}</span>'
def feat_item(o):
    meta=esc(o["decision"])+(". "+esc(o["review"])+"." if o.get("review") else ".")
    return f'<div class="feat-wrap{" taped" if o.get("review") else ""}"><a class="feat" href="/opportunity/{slug(o["title"])}/">{esc(o["title"])} <span>&rarr;</span></a><div class="feat-meta">{meta}{kind_html(o)}</div>{tape_html(o)}</div>'
def review_row(o,with_id=False):
    id_attr=f' id="opportunity-{slug(o["title"])}"' if with_id else ""
    # A compact row still carries its evidence state: a card without
    # primary evidence shows the flag here, not only on its deep page.
    flag='' if o.get("evidence",{}).get("primary") else '<span class="flag">LACKS PRIMARY EVIDENCE</span>'
    return f'<a class="review-row" data-dec="{esc(o["decision"])}"{id_attr} href="/opportunity/{slug(o["title"])}/"><span class="review-main"><span class="review-title">{esc(o["title"])}</span><span class="review-meta">{esc(o["decision"])}{kind_html(o)}<span class="review-tape">{esc(o["review"])}</span>{flag}</span></span><span class="review-arrow" aria-hidden="true">&rarr;</span></a>'
def review_box(items,dec,with_ids=False):
    if not items: return ""
    label=items[0]["review"]
    assert all(o.get("review")==label for o in items), "review box mixes review labels"
    rows="".join(review_row(o,with_ids) for o in items)
    return f'<details class="reviewbox" data-dec="{esc(dec)}"><summary><span>{esc(label)} &middot; {len(items)}</span><span class="review-plus" aria-hidden="true">+</span></summary><div class="review-scroll" role="region" aria-label="{esc(label)} opportunities" tabindex="0">{rows}</div></details>'
# Reviewed featured cards stay full. Unreviewed featured cards collapse
# into one quiet row; opening it scrolls inside, each row deep-links.
featured_reviewed=[o for o in opps if o.get("featured") and not o.get("review")]
# data.json is newest first; render in data order so newest sits at top of each group.
featured_unreviewed=[o for o in opps if o.get("featured") and o.get("review")]
featured_html="".join(feat_item(o) for o in featured_reviewed)+review_box(featured_unreviewed,"Ensure")
assert featured_html, "featured section needs at least one featured opportunity in data.json"
decnav="".join(f'<button type="button" data-dec="{x}" aria-pressed="false">{x} <b>{sum(1 for o in opps if o["decision"]==x)}</b></button>' for x in order)+'<button type="button" class="clear">Clear</button>'
opp_html=""
for o in opps:
    for k in ("question_type","likelihood","confidence","grades","indicators","reroute_if"):
        assert o.get(k), f"opportunity missing {k}: {o['title']}"
    # Likelihood, confidence, source reliability, and information credibility
    # are four separate things. Likelihood is one overall calibrated label
    # with a percentage, never cannot judge and never per capital. Confidence
    # is a separate field, rendered inline after likelihood, naming its
    # source. Grades are never collapsed: one source grade (A to F) and one
    # information grade (1 to 6) per labeled claim.
    lik=o["likelihood"].lower()
    assert "capital:" not in lik, f"likelihood is one overall judgment, never per capital: {o['title']}"
    assert "cannot judge" not in lik, f"likelihood needs a calibrated estimate, not cannot judge: {o['title']}"
    assert isinstance(o["grades"],list) and len(o["grades"])>=2, f"grades must be per claim, at least two claims: {o['title']}"
    assert all(g.get("claim") for g in o["grades"]), f"every grade names its claim: {o['title']}"
    assert o.get("claims") and all(c.get("type") in ("fact","judgment","assumption") and c.get("text") for c in o["claims"]), f"claims need fact, judgment, or assumption labels: {o['title']}"
    assert len(o.get("hypotheses",[]))==2, f"two competing hypotheses required: {o['title']}"
    assert o.get("assumptions") and all(a.get("text") and a.get("test") and a.get("review_date") for a in o["assumptions"]), f"assumptions need text, test, review date: {o['title']}"
    assert any(x in o["reroute_if"] for x in ("Exploit","Ensure","Share","Ignore")), f"reroute must name a destination decision: {o['title']}"
    assert len(o["indicators"])>=2, f"at least two indicators: {o['title']}"
    for cap,v in o["impacts"].items():
        assert v.strip()!="None." and len(v.split())>=6 and v.strip().endswith("."), f"capital line must be a plain full sentence: {o['title']} {cap}"
        # Plain language gate: a named actor and a verb, not a noun pile.
        assert re.search(r"\byou\b",v.lower()), f"capital line needs a named actor: {o['title']} {cap}"
        assert re.search(r"\b(gain|keep|earn|build|avoid|protect|spend|save|finish|check|join|show|send|meet|start|leave|hold|defend|credit|preserve|stay|return|price|tell|discuss|introduce|reply|replies|answer|trust|use|run|download|seed|serve|contact|give|take|pay|work|sleep|name|ask|help|pass|put|close|set|watch|scan)\b",v.lower()), f"capital line needs a verb: {o['title']} {cap}"
    assert re.search(r"\b(bonding|bridging)\b",o["impacts"]["Social"].lower()), f"social line must name bonding or bridging: {o['title']}"
    _social_kind=re.search(r"\b(bonding|bridging)\b",o["capital"].lower())
    assert _social_kind and _social_kind.group(1) in o["impacts"]["Social"].lower(), f"capital field and social line disagree on bonding or bridging: {o['title']}"
    labels=("almost certain","very likely","likely","even chance","unlikely","very unlikely","remote")
    assert "%" in lik and any(t in lik for t in labels), f"likelihood not calibrated: {o['title']}"
    # Consistent format everywhere: every percentage carries its label
    # immediately before it, and every label carries its percentage.
    for m in re.finditer(r"\d+(?:\s*to\s*\d+)?%",lik):
        assert any(t in lik[max(0,m.start()-40):m.start()] for t in labels), f"percentage without label: {o['title']}"
    for t in labels:
        for m in re.finditer(r"\b"+t+r"\b",lik):
            assert "%" in lik[m.start():m.start()+40], f"label without percentage: {o['title']}"
    # Exactly one calibrated judgment per card, in likelihood only. A second
    # percentage in why would compete with the one overall likelihood.
    assert len(re.findall(r"\d+(?:\s*to\s*\d+)?%",lik))==1, f"likelihood must carry exactly one percentage: {o['title']}"
    assert not re.search(r"\b(almost certain|very likely|likely|even chance|unlikely|very unlikely|remote)\b[^.]{0,40}%",o["why"].lower()), f"calibrated estimate in why competes with likelihood: {o['title']}"
    band=re.search(r"\b(almost certain|very likely|even chance|very unlikely|unlikely|likely|remote)\b[^%]{0,20}?(\d+)%",lik)
    assert band, f"likelihood label and percentage not paired: {o['title']}"
    bands={"almost certain":(95,99),"very likely":(80,94),"likely":(60,79),"even chance":(40,59),"unlikely":(20,39),"very unlikely":(5,19),"remote":(0,5)}
    lo,hi=bands[band.group(1)]
    assert lo<=int(band.group(2))<=hi, f"likelihood label does not match its percentage band: {o['title']}"
    assert "based on" in o["confidence"].lower(), f"confidence must name its source: {o['title']}"
    assert list(o["impacts"])==["Financial","Social","Health","Moral"], f"impacts must carry the four capitals in order: {o['title']}"
    # Reliability and credibility are graded terms (source A to F,
    # information 1 to 6, in data.json). Loose synonyms never stand in
    # for a grade in reader-facing copy.
    copy=" ".join([o["why"],o["likelihood"],o["confidence"]]+list(o["impacts"].values())).lower()
    for word in ("reliable","reliability","credible","credibility","verified"):
        assert not re.search(r"\b"+word+r"\b",copy), f"ungraded {word} in copy: {o['title']}"
    assert o["confidence"].split()[0].strip(",;:") in ("low","medium","high"), f"confidence must start low, medium, or high: {o['title']}"
    assert len(re.findall(r"\b(low|medium|high)\b", o["confidence"].lower()))==1, f"confidence must state one level only: {o['title']}"
    assert [gr["claim"] for gr in o["grades"]]==[c["text"] for c in o["claims"]], f"every labeled claim needs exactly one grade, in order: {o['title']}"
    assert {c["text"] for c in o["claims"] if c["type"]=="assumption"} <= {a["text"] for a in o["assumptions"]}, f"claim assumption missing from register: {o['title']}"
    assert o.get("diagnostic_evidence"), f"diagnostic evidence required: {o['title']}"
    assert o["question_type"] in ("descriptive","explanatory","estimative","warning"), f"question type must be labeled: {o['title']}"
    if o["decision"] in ("Ensure","Share"):
        assert f"{o['decision']} step" in o["likelihood"], f"likelihood must name the routed step: {o['title']}"
    assert " you " in " "+o["likelihood"].lower()+" ", f"likelihood needs a named actor: {o['title']}"
    assert [a["text"] for a in o["assumptions"]]==[c["text"] for c in o["claims"] if c["type"]=="assumption"], f"register must match labeled assumptions in order: {o['title']}"
    assert o.get("capital") not in ("None","Deferred"), f"capital field must name real capital: {o['title']}"
    assert "gain no " not in " ".join(o["impacts"].values()).lower(), f"zero capital line needs steelmanning: {o['title']}"
    grades=o["grades"]
    for g in grades:
        assert g["source"] in "ABCDEF" and len(g["source"])==1, f"source grade must be one letter A to F: {o['title']}"
        assert g["information"] in "123456" and len(g["information"])==1, f"information grade must be one digit 1 to 6: {o['title']}"
    # Every grade names its source. An analyst assumption has no source,
    # so it grades F/6, cannot judge, never a templated C4. The likelihood
    # sentence itself is a labeled, graded judgment claim.
    for c,g in zip(o["claims"],grades):
        assert g.get("source_name") and g["source_name"] not in ("judgment from the cited source","assumption, tested in the register"), f"grade must name its source: {o['title']}"
        if c["type"]=="assumption":
            assert (g["source"],g["information"])==("F","6"), f"assumption with no source grades F/6: {o['title']}"
            assert g["source_name"]=="no source, analyst assumption in the register", f"assumption source name: {o['title']}"
    assert any(c["type"]=="judgment" and c["text"]==o["likelihood"] for c in o["claims"]), f"likelihood must be a labeled judgment claim: {o['title']}"
    lik_grade=[g for c,g in zip(o["claims"],grades) if c["text"]==o["likelihood"]][0]
    assert "even chance" in lik or lik_grade["information"]!="4", f"likelihood judgment graded doubtful: {o['title']}"
    for lnk in o.get("links",[]):
        assert lnk.get("label") and lnk.get("url","").startswith("https://"), f"link needs label and https url: {o['title']}"
        # One act link: a Link row never repeats the act location.
        assert lnk["url"].rstrip("/")!=o["url"].rstrip("/"), f"link duplicates act location: {o['title']}"
        # The sourced-from row already links the evidence; a Link row
        # repeating it is the same door twice.
        assert lnk["url"].rstrip("/")!=o.get("evidence",{}).get("url","").rstrip("/"), f"link duplicates evidence: {o['title']}"
    _link_urls=[lnk["url"].rstrip("/") for lnk in o.get("links",[])]
    assert len(_link_urls)==len(set(_link_urls)), f"duplicate link row: {o['title']}"
    if o.get("scripts"):
        assert o["url"].startswith("https://osaidefense.org/"), f"government call card act must route to osaidefense.org: {o['title']}"
    assert "\u2014" not in copy and "\u2014" not in o["title"], f"em dash in copy: {o['title']}"
    # The copy check above misses scripts, indicators, reroute, claims,
    # and link labels, so scan the whole card record too.
    assert "\u2014" not in json.dumps(o, ensure_ascii=False), f"em dash in card record: {o['title']}"
    # Supplement rule: a card sourced from osaidefense.org links back
    # there (bill review, forum) beside its one act link.
    if "osaidefense" in o.get("sourced_from",""):
        assert o.get("links"), f"osaidefense-sourced card needs links back: {o['title']}"
for dec in order:
    group=[o for o in opps if o["decision"]==dec]
    if not group: continue
    meaning={"Exploit":"Take it now.","Ensure":"Act now so you can take it later.","Share":"Send it to someone who can use it.","Ignore":"Skip it. Here is why."}[dec]
    opp_html+=f'<h2 id="{dec.lower()}" data-dec="{dec}">{dec} <span>{meaning}</span> <button class="copylink" aria-live="polite" data-anchor="{dec.lower()}" type="button">copy link</button> <span class="count">{len(group)}</span></h2>\n'
    for o in [x for x in group if not x.get("review")]:
        ev=o.get("evidence",{})
        ev_html=(f'evidence: <a href="{esc(ev["url"])}" target="_blank" rel="noopener" aria-label="{esc(ev["label"])} (opens in new tab)">{esc(ev["label"])}</a>' if ev.get("primary") else 'evidence: <span class="flag">LACKS PRIMARY EVIDENCE</span>')
        act_html='' if o['decision']=='Ignore' else f'<div class="fact"><span class="cap">Act</span><span><a href="{esc(o["url"])}"{act_attrs(o["url"])} aria-label="{act_aria(o["url"])}">{esc(act_label(o["url"]))}</a></span></div>'
        _why=o["why"]
        for _ab in ("Rep.","Reps.","Sen.","U.S.","H.R.","e.g.","i.e."):
            _why=_why.replace(_ab,_ab.replace(".","\u0001"))
        why_short=" ".join(re.split(r"(?<=[.!?])\s+",_why)[:1 if o["decision"]=="Ignore" else 2]).replace("\u0001",".")
        body=f"""<div class="fact ev"><span class="cap">Sourced from</span><span>{esc(o['sourced_from'])} &middot; {ev_html}</span></div>
<div class="fact"><span>{esc(why_short)}</span></div>
<div class="fact"><span class="cap">Likelihood</span><span>{esc(o['likelihood'])}</span><div class="confidence">Confidence: {esc(o['confidence'])}.</div></div>
{''.join(f'<div class="fact"><span class="cap">{k}</span><span>{esc(v)}</span></div>' for k,v in o['impacts'].items())}
{''.join(f'<details class="script"><summary>Call script: {esc(k)} <span>+</span></summary><p>{esc(v)}</p></details>' for k,v in o.get('scripts',{}).items())}
{''.join(f'<div class="fact ev"><span class="cap">{esc(l["url"].split("://",1)[1].split("/")[0])}</span><span><a href="{esc(l["url"])}" target="_blank" rel="noopener" aria-label="{esc(l["label"])} (opens in new tab)">{esc(l["label"])}</a></span></div>' for l in o.get('links',[]))}
{act_html}"""
        inert=' inert' if o.get("review") else ''
        opp_html+=f"""<article class="opp{' compact' if o['decision']=='Ignore' else ''}{' taped' if o.get('review') else ''}" data-dec="{esc(o['decision'])}" id="opportunity-{slug(o['title'])}"><div class="name"><span class="tag">{esc(o['decision'])}</span>{kind_html(o)}<br>{esc(o['title'])}</div>
{tape_html(o)}
<div class="card-body"{inert}>{body}</div>
<div class="share-row"><a class="share" href="/opportunity/{slug(o['title'])}/">Open this opportunity</a><button class="copylink" aria-live="polite" data-anchor="opportunity-{slug(o['title'])}" data-url="/opportunity/{slug(o['title'])}/" type="button">copy link</button></div>
</article>

"""
    opp_html+=review_box([x for x in group if x.get("review")],dec,with_ids=True)
# Compact review guards: unreviewed cards never return to full height on
# the main page, every one stays reachable by deep link from its row,
# and the summary count matches the rows inside.
_reviewed=[o for o in opps if o.get("review")]
assert 'opp taped' not in opp_html and 'compact taped' not in opp_html, "unreviewed card rendered full height on main page"
assert opp_html.count('class="review-row"')==len(_reviewed), "main review rows do not match reviewed count"
assert featured_html.count('class="review-row"')==len(featured_unreviewed), "featured review rows do not match count"
for _o in _reviewed:
    assert f'href="/opportunity/{slug(_o["title"])}/"' in opp_html, f"review row missing deep link: {_o['title']}"
    assert f'id="opportunity-{slug(_o["title"])}"' in opp_html, f"review row missing anchor: {_o['title']}"
    if not _o.get("evidence",{}).get("primary"):
        assert "LACKS PRIMARY EVIDENCE" in opp_html, f"review row hides evidence flag: {_o['title']}"
if featured_unreviewed:
    assert f'{featured_unreviewed[0]["review"]} &middot; {len(featured_unreviewed)}' in featured_html, "featured review count wrong"
for _o in featured_reviewed:
    assert featured_html.index(esc(_o["title"])) < (featured_html.index('class="reviewbox"') if featured_unreviewed else len(featured_html)), "reviewed featured card must stay full above the review box"

# Money view: totals computed from data.json money fields, never typed.
# Cash is a prize or bounty paid to you. Grant is money for named work.
# Credits are compute or discounts, not cash. Only Exploit cards count:
# money you can chase now. Share and Ensure money is not yours to earn.
MONEY_KINDS={"cash":"Cash rewards","grant":"Grants for named work","credits":"Credits and discounts"}
money_items=[o for o in opps if o.get("money")]
for o in money_items:
    assert o["decision"]=="Exploit", f"money counts only Exploit cards: {o['title']}"
    assert o["money"]["kind"] in MONEY_KINDS and isinstance(o["money"]["amount_usd"],int) and o["money"]["amount_usd"]>0, f"money needs kind and positive amount_usd: {o['title']}"
money_totals={k:sum(o["money"]["amount_usd"] for o in money_items if o["money"]["kind"]==k) for k in MONEY_KINDS}
money_total=sum(money_totals.values())
# Headline is the stated total. A $400,000 prize shows $400,000.
# No weighting: the amount on the row is the amount you get if you win.
def usd(n): return "$"+f"{n:,}"
money_headline=f"{usd(money_total)} on the table"
money_html=f'<p class="money-home"><a href="/money/" aria-label="{money_headline}, {len(money_items)} ways to get paid"><span class="total">{money_headline}</span><span>&middot; {len(money_items)} ways to get paid</span><span class="arrow" aria-hidden="true">&rarr;</span></a></p>'
assert money_total==sum(money_totals.values()) and money_items, "money totals must trace to cards"
defs = d["definitions"]
legend = "".join(
  f'<div class="def"><b>{esc(v["term"])}</b><span>{esc(v["definition"])}'
  + (f' <a href="{esc(v["source"]["url"])}" target="_blank" rel="noopener" aria-label="{esc(v["source"]["label"])} (opens in new tab)">{esc(v["source"]["label"])}</a>' if "source" in v else "")
  + "</span></div>" for v in defs.values())
n_open = sum(1 for m in d['models'] if m.get('class')=='open source')
n_weights = sum(1 for m in d['models'] if m.get('class')=='open weights')
legend += f'<div class="def"><b>On this page</b><span>{n_open} rows are fully open source at 7/7 and rebuildable. {n_weights} more rows are open weights at 6/7, a subset of open source, with no rebuild. The seventh bar is the rebuild difference.</span></div>'
og_hash={slug(o["title"]):hashlib.sha256(("preview-v2"+json.dumps(o,sort_keys=True)).encode()).hexdigest()[:8] for o in opps}
og_main_name=f"og-main-{len(opps)}-{hashlib.sha256(('main-preview-quiet-money'+money_headline+json.dumps(opps,sort_keys=True)).encode()).hexdigest()[:8]}.png"
tpl = pathlib.Path("template.html").read_text()
shared_css=re.search(r"<style>.*?</style>",tpl,re.S).group(0)
out = (tpl.replace("{{ROWS}}", rows).replace("{{RUBRIC}}", esc(rubric))
       .replace("{{UPDATED}}", esc(s["updated"])).replace("{{N}}", str(len(qs))).replace("{{LEGEND}}", legend).replace("{{OPPORTUNITIES}}", opp_html).replace("{{DECNAV}}", decnav).replace("{{FEATURED}}", featured_html).replace("{{OPPCOUNT}}", str(len(opps))).replace("{{OGMAIN}}", og_main_name).replace("{{BUILD}}", BUILD_ID).replace("{{FRESH}}", FRESH_JS).replace("{{MONEY}}", money_html).replace("{{MONEYHEADLINE}}", money_headline))

# The scoreboard lives on its own page. The main page is opportunities,
# with tiny definitions at the very bottom as the doorway here. Old
# anchors (#models, #model-..., #definitions) redirect from the index
# script, hash intact, so shared links keep landing on the right row.
evidence_desc=f"How open is it exactly: {len(d['models'])} models scored on {len(qs)} questions. 7/7 is fully open source and rebuildable. 6/7 is open weights, a subset of open source, with no rebuild."
evidence_page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
{CACHE_META}<meta name="build" content="{BUILD_ID}"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>How open is it exactly | Less Closed</title>
<meta name="description" content="{esc(evidence_desc)}">
<meta property="og:title" content="How open is it exactly | Less Closed">
<meta property="og:description" content="{esc(evidence_desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="https://lessclosed.com/evidence/">
<meta property="og:site_name" content="Less Closed"><meta property="og:image" content="https://lessclosed.com/{og_main_name}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(evidence_desc)}"><meta name="twitter:image:alt" content="{esc(evidence_desc)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@superpager"><meta name="twitter:creator" content="@superpager">
<meta name="twitter:title" content="How open is it exactly | Less Closed">
<meta name="twitter:description" content="{esc(evidence_desc)}"><meta name="twitter:image" content="https://lessclosed.com/{og_main_name}">
<meta name="theme-color" content="#ffffff"><link rel="canonical" href="https://lessclosed.com/evidence/">
{shared_css}
</head><body><main class="deep"><div class="deep-head"><a class="wordmark" href="/">lessclosed<i>.</i></a></div>
<h1>How open is it exactly</h1>
<p class="rubric">{len(qs)} questions, one bar each: {esc(rubric)}. A conditional yes counts as no. <b>7/7 is fully open source and rebuildable. 6/7 is open weights, a subset of open source, with no rebuild. The seventh bar is the rebuild difference.</b></p>
<div class="defs" id="definitions">{{{{LEGEND}}}}</div>
<h2 id="models">Models <span>how open is it, exactly?</span> <button class="copylink" aria-live="polite" data-anchor="models" type="button">copy link</button> <span class="count">{len(d['models'])}</span></h2>
{{{{ROWS}}}}
<p><a href="/">All opportunities</a> &middot; Protect the right to create, use, and distribute open source AI.</p>
</main>
<script>document.querySelectorAll(".copylink").forEach(function(b){{b.addEventListener("click",function(){{var url=location.origin+location.pathname+"#"+b.dataset.anchor;history.replaceState(null,"","#"+b.dataset.anchor);function done(){{b.textContent="copied";setTimeout(function(){{b.textContent="copy link"}},1600)}}function fallback(){{var i=document.createElement("input");i.value=url;document.body.appendChild(i);i.select();try{{document.execCommand("copy")}}catch(e){{}}i.remove();done()}}if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(url).then(done,fallback)}}else{{fallback()}}}})}});</script>
{FRESH_JS}</body></html>""".replace("{{LEGEND}}",legend).replace("{{ROWS}}",rows)
pathlib.Path("evidence").mkdir(exist_ok=True)
pathlib.Path("evidence/index.html").write_text(evidence_page)

money_title=money_headline
money_desc=f"{money_title} across {len(money_items)} ways to get paid: {usd(money_totals['cash'])} cash rewards, {usd(money_totals['grant'])} grants for named work, {usd(money_totals['credits'])} credits and discounts. Every amount is the stated amount on its card."
MONEY_NOTES={"cash":"This amount is prizes and bounties paid to you.","grant":"This amount pays for named work.","credits":"This amount covers compute bills. It is not cash paid to you."}
money_sections=""
for kind,label in MONEY_KINDS.items():
    items=sorted([o for o in money_items if o["money"]["kind"]==kind],key=lambda o:-o["money"]["amount_usd"])
    money_sections+=f'<h2>{label} <span class="count">{usd(money_totals[kind])}</span></h2><p class="howto">{MONEY_NOTES[kind]}</p>'+"".join(f'<a class="money-row" href="/opportunity/{slug(o["title"])}/"><span>{esc(o["title"])}<span class="meta">{esc(o["decision"])} &middot; {OPENNESS_LABELS[o["openness"]]}</span></span><span class="amt">{usd(o["money"]["amount_usd"])}</span></a>' for o in items)
money_og=f"og-money-{money_total}-{hashlib.sha256((json.dumps(money_items,sort_keys=True)+money_desc).encode()).hexdigest()[:8]}.png"
money_page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
{CACHE_META}<meta name="build" content="{BUILD_ID}"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>{money_title} | Less Closed</title>
<meta name="description" content="{esc(money_desc)}">
<meta property="og:title" content="{money_title}">
<meta property="og:description" content="{esc(money_desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="https://lessclosed.com/money/">
<meta property="og:site_name" content="Less Closed"><meta property="og:image" content="https://lessclosed.com/money/{money_og}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(money_desc)}"><meta name="twitter:image:alt" content="{esc(money_desc)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@superpager"><meta name="twitter:creator" content="@superpager">
<meta name="twitter:title" content="{money_title}">
<meta name="twitter:description" content="{esc(money_desc)}"><meta name="twitter:image" content="https://lessclosed.com/money/{money_og}">
<meta name="theme-color" content="#ffffff"><link rel="canonical" content="https://lessclosed.com/money/">
{shared_css}
</head><body><main class="deep"><div class="deep-head"><a class="wordmark" href="/">lessclosed<i>.</i></a></div>
<p class="money"><span class="total">{money_headline}</span><span class="split">{len(money_items)} ways to get paid &middot; <b>{usd(money_totals["cash"])}</b> cash rewards &middot; <b>{usd(money_totals["grant"])}</b> grants &middot; <b>{usd(money_totals["credits"])}</b> credits and discounts</span><span class="split">Each row shows the stated amount. Win the prize, get that amount.</span></p>
{money_sections}
<p><button class="copylink" aria-live="polite" type="button" id="copylink">copy link</button></p>
<script>document.getElementById("copylink").addEventListener("click",function(){{var b=this;function done(){{b.textContent="copied";setTimeout(function(){{b.textContent="copy link"}},1600)}}if(navigator.clipboard){{navigator.clipboard.writeText("https://lessclosed.com/money/").then(done,done)}}else{{done()}}}});</script>
<p><a href="/">All opportunities</a> &middot; Protect the right to create, use, and distribute open source AI.</p>
</main>{FRESH_JS}</body></html>"""
pathlib.Path("money").mkdir(exist_ok=True)
pathlib.Path("money/index.html").write_text(money_page)
assert 'id="models"' not in out and 'href="/evidence/"' in out and 'id="definitions"' in out, "main page keeps definitions doorway, scoreboard lives on /evidence/"
import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
def og_image(o,path):
    W,H=1200,630
    img=Image.new("RGB",(W,H),"white"); dr=ImageDraw.Draw(img)
    def font(sz,bold=False):
        p="/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
        return ImageFont.truetype(p,sz)
    # orange dot + wordmark
    dr.ellipse([60,48,84,72],fill=(194,65,12))
    dr.text((96,44),"lessclosed.",font=font(30,True),fill="black")
    dr.text((W-60-dr.textlength(o['decision'].upper(),font=font(30,True)),44),o['decision'].upper(),font=font(30,True),fill=(194,65,12))
    kind_label=OPENNESS_LABELS[o["openness"]].upper(); kind_w=int(dr.textlength(kind_label,font=font(17,True)))+28
    kind_tape=Image.new("RGBA",(kind_w,34),(247,147,26,72)); kd=ImageDraw.Draw(kind_tape)
    kd.text((kind_w/2,17),kind_label,font=font(17,True),fill=(124,45,18,255),anchor="mm")
    kind_tape=kind_tape.rotate(1,expand=True); img.paste(kind_tape,(int(600-kind_w/2),42),kind_tape)
    def wrap_px(text,fnt,width):
        lines=[]; cur=""
        for w in text.split():
            t=(cur+" "+w).strip()
            if cur and dr.textlength(t,font=fnt)>width: lines.append(cur); cur=w
            else: cur=t
        if cur: lines.append(cur)
        return lines
    title_sz=40; title_lines=wrap_px(o['title'],font(title_sz,True),1080)
    while len(title_lines)>3 and title_sz>26:
        title_sz-=2; title_lines=wrap_px(o['title'],font(title_sz,True),1080)
    assert len(title_lines)<=3, f"preview title does not fit: {o['title']}"
    assert all(dr.textlength(l,font=font(title_sz,True))<=1080 for l in title_lines), f"preview title line too wide: {o['title']}"
    y=92
    for line in title_lines:
        dr.text((60,y),line,font=font(title_sz,True),fill="black"); y+=int(title_sz*1.23)
    y+=10; dr.line([60,y,W-60,y],fill="black",width=2); y+=16
    top=[("Likelihood",o['likelihood']),("Confidence",o['confidence']+".")]
    caps=list(o['impacts'].items())
    # Likelihood and confidence full width as separate labeled blocks, four
    # capitals in a 2 by 2 grid. Wrap by pixel width, like the title, and
    # auto-fit: shrink until everything ends above the footer rule at 556.
    for sz in (23,21,19,17,16,15,14):
        lh=int(sz*1.22)
        top_lines=[wrap_px(f"{k}: {v}",font(sz),1080) for k,v in top]
        cap_lines=[wrap_px(f"{k}: {v}",font(sz),500) for k,v in caps]
        assert all(dr.textlength(l,font=font(sz))<=1080 for w in top_lines for l in w), f"preview line too wide: {o['title']}"
        assert all(dr.textlength(l,font=font(sz))<=500 for w in cap_lines for l in w), f"preview capital line too wide: {o['title']}"
        # The first line draws its label bold, wider than the regular
        # wrap measured. Fit and assert on the drawn width, not the wrap.
        def bold_first_w(line):
            lab,rest=line.split(": ",1)
            return dr.textlength(lab+": ",font=font(sz,True))+dr.textlength(rest,font=font(sz))
        bold_ok=all(bold_first_w(w[0])<=1080 for w in top_lines) and all(bold_first_w(w[0])<=500 for w in cap_lines)
        top_h=sum(len(w)*lh+8 for w in top_lines)
        grid_h=max(len(cap_lines[0]),len(cap_lines[1]))*lh+10+max(len(cap_lines[2]),len(cap_lines[3]))*lh
        if y+top_h+grid_h<=550 and bold_ok: break
    assert y+top_h+grid_h<=550, f"preview text does not fit: {o['title']}"
    assert bold_ok, f"preview bold label line too wide: {o['title']}"
    def draw_block(x,yy,wrapped):
        for i,line in enumerate(wrapped):
            if i==0 and ": " in line:
                lab,rest=line.split(": ",1); lab+=": "
                dr.text((x,yy),lab,font=font(sz,True),fill="black")
                dr.text((x+dr.textlength(lab,font=font(sz,True)),yy),rest,font=font(sz),fill=(70,70,70))
            else:
                dr.text((x,yy),line,font=font(sz),fill=(70,70,70))
            yy+=lh
        return yy
    for wrapped in top_lines:
        y=draw_block(60,y,wrapped); y+=8
    for r in (0,1):
        row_y=y
        for c in (0,1):
            draw_block(60+c*540,row_y,cap_lines[r*2+c])
        y=row_y+max(len(cap_lines[r*2]),len(cap_lines[r*2+1]))*lh+10
    if o.get("review"):
        overlay=Image.new("RGBA",(1400,72),(247,147,26,240)); od=ImageDraw.Draw(overlay)
        od.text((700,36),o["review"].upper(),font=font(30,True),fill=(0,0,0,255),anchor="mm")
        overlay=overlay.rotate(2,expand=True); img.paste(overlay,(-100,250),overlay)
    dr.line([60,560,W-60,560],fill=(220,220,220),width=1)
    # Only labels are bold, in the footer as in the body blocks.
    def labeled(x,yy,lab,val,fsz,fill):
        dr.text((x,yy),lab,font=font(fsz,True),fill="black")
        dr.text((x+dr.textlength(lab,font=font(fsz,True)),yy),val,font=font(fsz),fill=fill)
    def labeled_w(lab,val,fsz):
        return dr.textlength(lab,font=font(fsz,True))+dr.textlength(val,font=font(fsz))
    src_val=o['sourced_from']; act_val=act_label(o['url'])
    if o['decision']=='Ignore':
        assert labeled_w("Source: ",src_val,18)<=W-120, f"preview source does not fit: {o['title']}"
        labeled(60,572,"Source: ",src_val,18,(110,110,110)); img.save(path); return
    for fsz in (24,21,18):
        if 60+labeled_w("Source: ",src_val,fsz)+20 < W-60-labeled_w("Act: ",act_val,fsz): break
    else:
        # Full act location on its own line; never truncate it to the domain.
        assert labeled_w("Act: ",act_val,16)<=W-120, f"preview act location does not fit: {o['title']}"
        assert labeled_w("Source: ",src_val,18)<=W-120, f"preview source does not fit: {o['title']}"
        labeled(60,566,"Source: ",src_val,18,(110,110,110))
        labeled(60,594,"Act: ",act_val,16,"black")
        img.save(path); return
    labeled(60,572,"Source: ",src_val,fsz,(110,110,110))
    labeled(W-60-labeled_w("Act: ",act_val,fsz),572,"Act: ",act_val,fsz,"black")
    img.save(path)
descs={}
for o in opps:
    # Provenance on the share page is this card's own evidence, never a
    # leftover from the index loop.
    ev=o.get("evidence",{})
    ev_html=(f'evidence: <a href="{esc(ev["url"])}" target="_blank" rel="noopener" aria-label="{esc(ev["label"])} (opens in new tab)">{esc(ev["label"])}</a>' if ev.get("primary") else 'evidence: <span class="flag">LACKS PRIMARY EVIDENCE</span>')
    def sent(x): return x.rstrip().rstrip(".")+"."
    # Source and act location come first, so a truncated text preview still
    # shows both. Decision and title ride in og:title and twitter:title.
    # The full copy stays on the page and the preview image.
    act_part="" if o['decision']=='Ignore' else f"Act: {o['url']} "
    desc=f"Source: {sent(o['sourced_from'])} {act_part}{o['decision']}: {sent(o['title'])} {OPENNESS_LABELS[o['openness']]} opportunity. Likelihood: {sent(o['likelihood'])} Confidence: {sent(o['confidence'])} {sent(o['why'])} Financial: {sent(o['impacts']['Financial'])} Social: {sent(o['impacts']['Social'])} Health: {sent(o['impacts']['Health'])} Moral: {sent(o['impacts']['Moral'])}"
    descs[slug(o['title'])]=desc
    act_row='' if o['decision']=='Ignore' else f'<div class="fact"><span class="cap">Act</span><span><a href="{esc(o["url"])}"{act_attrs(o["url"])} aria-label="{act_aria(o["url"])}">{esc(o["url"])}</a></span></div>'
    page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
{CACHE_META}<meta name="build" content="{BUILD_ID}"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>{esc(o['decision'])}: {esc(o['title'])} | Less Closed</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(o['decision'])}: {esc(o['title'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="article"><meta property="og:url" content="https://lessclosed.com/opportunity/{slug(o['title'])}/">
<meta property="og:site_name" content="Less Closed"><meta property="og:image" content="https://lessclosed.com/opportunity/{slug(o['title'])}/og-{og_hash[slug(o['title'])]}.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@superpager">
<meta name="twitter:title" content="{esc(o['decision'])}: {esc(o['title'])}">
<meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="https://lessclosed.com/opportunity/{slug(o['title'])}/og-{og_hash[slug(o['title'])]}.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(o['decision'])}: {esc(o['title'])}. {OPENNESS_LABELS[o['openness']]} opportunity. Source: {esc(o['sourced_from'])}.{'' if o['decision']=='Ignore' else ' Act: '+esc(act_label(o['url']))+'.'}"><meta name="twitter:image:alt" content="{esc(o['decision'])}: {esc(o['title'])}. {OPENNESS_LABELS[o['openness']]} opportunity. Source: {esc(o['sourced_from'])}.{'' if o['decision']=='Ignore' else ' Act: '+esc(act_label(o['url']))+'.'}">
<meta name="twitter:creator" content="@superpager"><meta name="theme-color" content="#ffffff">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect width='100' height='100' fill='%23ffffff'/%3E%3Ctext x='8' y='72' font-size='72' font-family='Helvetica,Arial' font-weight='800' fill='%23000000'%3El%3C/text%3E%3Crect x='52' y='58' width='16' height='16' fill='%23f7931a'/%3E%3C/svg%3E">
<link rel="canonical" href="https://lessclosed.com/opportunity/{slug(o['title'])}/">
{shared_css}
</head><body><main class="deep{' taped' if o.get('review') else '' }"><div class="deep-head"><a class="wordmark" href="/">lessclosed<i>.</i></a></div>
<p class="tag">{esc(o['decision'])}{kind_html(o)}</p>
<h1>{esc(o['title'])}</h1>{tape_html(o)}
<div class="fact ev"><span class="cap">Sourced from</span><span>{esc(o['sourced_from'])} &middot; {ev_html}</span></div>
<p>{esc(o['why'])}</p>
<div class="fact"><span class="cap">Likelihood</span><span>{esc(o['likelihood'])}</span><div class="confidence">Confidence: {esc(o['confidence'])}.</div></div>
{''.join(f'<div class="fact"><span class="cap">{k}</span><span>{esc(v)}</span></div>' for k,v in o['impacts'].items())}
{''.join(f'<details class="script"><summary>Call script: {esc(k)} <span>+</span></summary><p>{esc(v)}</p></details>' for k,v in o.get('scripts',{}).items())}
{''.join(f'<div class="fact ev"><span class="cap">{esc(l["url"].split("://",1)[1].split("/")[0])}</span><span><a href="{esc(l["url"])}" target="_blank" rel="noopener" aria-label="{esc(l["label"])} (opens in new tab)">{esc(l["label"])}</a></span></div>' for l in o.get('links',[]))}
{act_row}
<p><button class="copylink" aria-live="polite" type="button" id="copylink">copy link</button></p>
<script>document.getElementById("copylink").addEventListener("click",function(){{var b=this;function done(){{b.textContent="copied";setTimeout(function(){{b.textContent="copy link"}},1600)}}function fallback(){{var i=document.createElement("input");i.value="https://lessclosed.com/opportunity/{slug(o['title'])}/";document.body.appendChild(i);i.select();try{{document.execCommand("copy")}}catch(e){{}}i.remove();done()}}if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText("https://lessclosed.com/opportunity/{slug(o['title'])}/").then(done,fallback)}}else{{fallback()}}}});</script>
<p><a href="/#opportunity-{slug(o['title'])}">All opportunities</a> &middot; <a href="/evidence/">How open is it exactly</a> &middot; Protect the right to create, use, and distribute open source AI.</p>
</main>{FRESH_JS}</body></html>"""
    assert ev_html in page, f"share page provenance is not this card's evidence: {o['title']}"
    p=pathlib.Path("opportunity")/slug(o['title']); p.mkdir(parents=True,exist_ok=True)
    (p/"index.html").write_text(page); og_image(o,p/f"og-{og_hash[slug(o['title'])]}.png")
    for stale in p.glob("og*.png"):
        if stale.name!=f"og-{og_hash[slug(o['title'])]}.png": stale.unlink()
# Old slugs from renamed titles redirect to the current page, so an old
# shared link never shows superseded copy or an old preview.
redirects={
 "sell-one-sandboxed-python-patch-pilot-with-fully-open-openfrognano-4b-to-one-small-dev-agency-that-cannot-send-client-repos-out":"sell-one-sandboxed-python-patch-pilot-with-openfrognano-4b-open-weights-to-one-small-dev-agency-that-cannot-send-client-repos-out",
 "register-by-december-30-to-post-train-qwen3-5-4b-in-the-ai4s-challenge-for-a-1-000-yuan-track-prize":"",
 "enter-the-patram-innovision-hackathon-by-december-28-build-document-reading-on-patram-1-5-open-weights-for-a-10-000-rupee-award-tier":"",
 "build-a-robot-safety-risk-model-with-open-source-tools-by-january-31-for-a-5-000-first-prize-from-amd-and-zindi":"build-a-robot-safety-risk-model-with-open-source-tools-by-february-14-for-a-5-000-first-prize-from-amd-and-zindi",
 "train-two-tiny-offline-crop-models-for-one-esp32-by-march-1-and-enter-farmedge-for-the-400-overall-prize":"train-two-tiny-offline-crop-models-for-one-esp32-and-enter-farmedge-for-a-share-of-the-1-000-prize-pool",
 "send-a-two-to-five-person-earth-system-team-to-jena-by-january-26-to-fine-tune-the-open-source-weathergenerator-model":"send-a-two-to-five-person-earth-system-team-to-jena-while-places-remain-to-fine-tune-the-open-source-weathergenerator-model",
 "send-a-two-to-five-person-earth-system-team-to-jena-this-week-while-places-remain-to-fine-tune-the-open-source-weathergenerator-model":"send-a-two-to-five-person-earth-system-team-to-jena-while-places-remain-to-fine-tune-the-open-source-weathergenerator-model",
 "check-the-january-7-risc-v-mentorship-listings-for-a-paid-project-porting-one-fully-open-model":"",
 "apply-on-a-rolling-basis-for-up-to-30-000-in-koyeb-credits-to-run-a-fully-open-model-on-gpus":"",
 "claim-about-1-000-in-deepinfra-nemotron-credits-as-an-nvidia-inception-member-and-evaluate-one-open-nemotron-model":"",
 "apply-to-the-flexai-startup-program-for-1-000-in-credit-to-fine-tune-and-host-one-fully-open-model":"",
 "send-the-mistral-discovery-call-to-one-scientist-who-will-shape-the-next-open-mistral-models-or-apply-for-a-discovery-role":"",
 "sell-private-five-language-invoice-extraction-with-villanova2-15b-a3b-vl-to-one-small-european-firm":"sell-private-five-language-invoice-extraction-with-villanova2-15b-a3b-vl-to-one-translation-agency-or-importer",
 "mirror-meld-and-patientgen-before-the-interoperability-institute-closes-on-december-31-then-evaluate-one-open-model-on-synthetic-patient-records":"mirror-meld-and-patientgen-now-that-the-interoperability-institute-has-closed-then-evaluate-apertus-on-synthetic-patient-records",
 "mirror-meld-and-patientgen-before-the-interoperability-institute-closes-on-december-31-then-evaluate-apertus-on-synthetic-patient-records":"mirror-meld-and-patientgen-now-that-the-interoperability-institute-has-closed-then-evaluate-apertus-on-synthetic-patient-records",
 "apply-to-the-research-software-catalyst-fund-for-up-to-50-000-proposals-due-december-31":"",
 "apply-for-a-futo-microgrant-of-1-000-to-5-000-for-one-open-source-ai-tool-release":"apply-for-a-futo-microgrant-of-1-000-to-5-000-to-create-and-release-one-fully-open-model",
 "fund-the-measuring-ai-safety-project-to-fine-tune-and-open-source-an-evaluator-model-that-replaces-frontier-model-juries":"send-the-measuring-ai-safety-project-to-one-funder-so-a-fine-tuned-evaluator-model-replaces-frontier-model-juries",
 "run-mistral-clipstral-on-one-gpu-and-sell-private-photo-and-video-search":"run-mistral-clipstral-for-one-client-archive-and-sell-private-photo-and-video-search",
 "send-cloudflare-infire-to-an-inference-builder-who-will-benchmark-one-fully-open-model-on-it-in-public":"",
 "build-one-crop-model-with-an-open-source-stack-for-a-classic-esp32-in-the-farmedge-challenge-for-a-400-top-prize":"",
 "run-the-ngo-nepali-lora-on-qwen4-35b-and-sell-private-nepali-quoting-and-document-setups":"",
 "fine-tune-glm-5-3-flash-free-on-fireworks-by-january-7-and-sell-one-house-style-pilot":"",
 "sell-one-mobius-1-ticket-triage-pilot-with-probabilities-a-human-can-check":"",
 "ask-illinois-lawmakers-to-clarify-that-publishing-open-weights-is-not-deployment-under-sb-315-before-duties-start-january-1":"oppose-illinois-frontier-duties-counting-open-release-as-deployment-unless-lawmakers-add-a-protection",
 "ask-illinois-lawmakers-to-clarify-that-publishing-open-weights-is-not-deployment-under-sb-315-before-duties-start-january-1-2027":"oppose-illinois-frontier-duties-counting-open-release-as-deployment-unless-lawmakers-add-a-protection",
 "host-perplexity-hydra-1-flash-and-sell-checked-research-reports":"rent-gpu-time-for-perplexity-hydra-1-flash-and-sell-checked-research-reports",
 "sell-overnight-repo-sweeps-with-intellect-4-an-mit-open-weights-coding-model":"sell-overnight-repo-sweeps-with-intellect-4-on-a-paid-host-with-client-consent-in-writing",
 "apply-january-8-to-february-7-for-a-paid-risc-v-mentorship-porting-one-fully-open-model-to-risc-v":"",
 "send-this-nsf-translation-to-practice-call-to-a-researcher-who-can-lead-and-join-as-the-small-business-partner":"send-this-nsf-translation-to-practice-call-to-a-researcher-translating-one-named-fully-open-model-and-join-as-the-small-business-partner",
 "comment-on-colorado-sb26-189-rules-so-publishing-open-components-stays-outside-developer-duties":"ask-colorado-lawmakers-to-keep-publishing-open-components-outside-developer-duties-under-sb26-189",
 "claim-1-000-in-lambda-cloud-credits-as-an-nvidia-inception-member-and-train-a-fully-open-model":"apply-for-1-000-in-lambda-cloud-credits-as-an-nvidia-inception-member-and-train-a-fully-open-model",
 "apply-by-january-29-for-the-massrobotics-physical-ai-fellowship-and-up-to-200-000-in-aws-credits":"apply-by-january-29-for-the-massrobotics-physical-ai-fellowship-building-on-one-fully-open-robotics-model-with-up-to-200-000-in-aws-credits",
 "send-this-grail-call-to-a-robotics-team-in-an-eligible-country-by-february-10-up-to-100-000-euros-to-build-open-robot-datasets-and-benchmarks":"",
 "move-cline-users-to-a-local-open-model-before-hosted-credits-end-january-15":"",
 "apply-by-january-8-for-a-berkman-klein-fellowship-up-to-75-000-residential-or-10-000-practitioner-track-with-a-public-open-output":"",
 "apply-on-a-rolling-basis-for-the-sequoia-open-source-fellowship-to-improve-one-fully-open-model":"",
 "apply-by-january-6-for-changemakers-support-if-you-already-lead-an-open-source-ai-initiative":"",
 "test-ncm-r0-1-robot-policy-weights-in-libero-simulation-before-you-sell-a-manipulation-check-to-a-small-robotics-shop":"",
 "sell-one-document-workflow-pilot-on-tencent-hy4-1-flash-open-weights-to-one-small-agency-or-bookkeeping-firm":"",
 "incorporate-then-join-nvidia-inception-for-free-credits-training-and-pricing":"",
 "prototype-on-a-nvidia-nim-container-then-ship-on-a-fully-open-model-you-host":"",
 "sell-motion-capture-batches-with-cast-to-indie-game-teams":"",
 "send-this-700-a-week-ncsa-summer-call-to-one-undergraduate-who-will-build-and-openly-share-machine-learning-models":"",
 "build-one-small-open-model-tool-by-january-30-for-a-typical-100-to-500-lightchain-reward":"",
 "join-the-anthropic-fellows-waitlist-for-the-next-cohort-at-4-615-a-week-to-publish-research-built-on-open-source-models":"",
 "oppose-the-fair-act-plan-for-a-federal-license-to-publish-general-purpose-models":"oppose-h-r-11497-registration-before-you-publish-a-general-purpose-model",
 "build-an-overnight-agent-crew-on-one-fully-open-model-by-december-23-for-up-to-1-500-cash-in-night-shift":"",
 "apply-for-fly-io-startup-credits-1-000-bootstrapped-and-spend-them-hosting-one-fully-open-model":"apply-for-fly-io-startup-credits-up-to-1-000-bootstrapped-and-spend-them-hosting-one-fully-open-model",
 "ask-governor-hochul-to-veto-or-delay-new-york-a6578b-or-post-your-training-data-summary-by-january-1":"post-your-training-data-summary-by-january-1-2027-under-new-york-chapter-507-and-ask-albany-to-protect-small-open-developers",
 "build-a-forge-agent-app-on-one-self-hosted-fully-open-model-by-december-22-for-a-15-000-codegeist-first-prize":"",
 "build-an-agent-factory-where-every-seat-runs-an-open-model-by-december-21-for-a-share-of-3-500-from-band-and-starfield":"",
 "apply-by-december-20-for-the-m3-fellowship-for-senior-security-professionals-3-000-to-4-000-a-month-to-audit-one-open-model-in-public":"",
 "submit-a-pycon-us-2027-talk-proposal-by-december-19-on-building-and-deploying-one-fully-open-model-with-python":"",
 "ask-governor-hochul-to-veto-or-delay-new-york-s6954b-unless-open-model-releases-are-exempt-from-provenance-duties":"",
 "ask-governor-hochul-to-veto-new-york-s8451b-by-december-19-or-label-ai-news-content-at-the-top-of-the-page":"",
 "enter-the-fireworks-buildathon-by-december-20-on-the-open-weight-only-option":"",
 "apply-to-the-flexai-startup-program-for-1-000-in-credit-to-fine-tune-and-host-one-open-weights-model":"",
 "apply-on-a-rolling-basis-for-up-to-10-000-in-inference-net-compute-for-open-source-ai":"apply-on-a-rolling-basis-for-up-to-10-000-in-inference-net-compute-to-train-or-host-one-fully-open-model",
 "apply-on-a-rolling-basis-for-1-000-to-5-000-in-modal-gpu-credits-for-one-open-ai-project":"apply-on-a-rolling-basis-for-1-000-to-5-000-in-modal-gpu-credits-to-fine-tune-or-serve-one-fully-open-model",
 "apply-for-up-to-10-000-in-sail-credits-to-build-on-open-models-and-persistent-agent-computers":"apply-for-up-to-10-000-in-sail-credits-to-build-on-one-fully-open-model",
 "apply-for-1-000-in-aws-activate-founders-credits-to-host-an-open-model-product":"apply-for-1-000-in-aws-activate-founders-credits-to-host-one-fully-open-model",
 "apply-for-2-000-in-google-cloud-start-credits-to-host-your-open-source-ai-product":"apply-for-2-000-in-google-cloud-start-credits-to-host-one-fully-open-model",
 "join-microsoft-for-startups-and-unlock-up-to-5-000-in-azure-credits-after-business-verification":"apply-to-microsoft-for-startups-for-up-to-5-000-in-azure-credits-to-host-one-fully-open-model",
 "apply-january-18-to-february-2-to-mentor-google-summer-of-code-contributors-building-one-fully-open-model":"",
 "train-one-offline-gaming-agent-as-an-open-weights-model-by-march-1-for-a-share-of-50-000-from-kaggle-and-google-deepmind":"train-one-offline-gaming-agent-as-a-fully-open-model-by-march-1-for-a-share-of-50-000-from-kaggle-and-google-deepmind",
 "send-the-nebius-builder-program-compute-grants-to-an-open-ai-team-in-europe":"",
 "apply-to-the-sovereign-tech-fund-for-work-over-50-000-euros-if-you-maintain-open-ai-base-technology":"",
 "comment-by-february-16-so-new-york-financial-regulators-hear-how-open-source-agents-differ-from-proprietary-ones":"",
 "send-this-horizon-europe-call-to-a-european-energy-team-10-million-euros-per-project-for-open-source-ai-on-the-grid":"",
 "apply-to-spiral-for-a-grant-to-build-open-source-ai":"apply-to-spiral-for-100-000-to-build-one-fully-open-model-you-cannot-sell",
 "apply-for-a-mozilla-foundation-fellowship-to-build-sovereign-open-ai-letters-close-december-17":"",
 "apply-by-january-6-for-changemakers-support-to-build-open-source-ai-infrastructure":"",
 "build-a-pubmed-search-tool-with-a-fully-open-model-for-the-nih-spark-prize":"build-a-pubmed-search-tool-with-a-fully-open-model-by-january-15-for-the-100-000-nih-spark-first-prize",
 "keep-ai-open-in-the-house-ai-proposal":"oppose-the-house-ai-bill-of-rights-framework",
 "keep-open-source-ai-workable-in-the-house-ai-proposal":"oppose-the-house-ai-bill-of-rights-framework",
 "keep-open-source-ai-workable-in-the-house-framework":"oppose-the-house-ai-bill-of-rights-framework",
 "oppose-government-approval-for-open-source-ai-in-the-house-framework":"oppose-the-house-ai-bill-of-rights-framework",
 "build-one-private-7-7-deployment-then-sell-it-to-privacy-bound-businesses":"build-one-private-deployment-of-a-fully-open-model-then-sell-it-to-businesses-that-cannot-send-documents-out",
 "generic-hosted-inference-for-open-models":"do-not-start-a-business-selling-access-to-open-models-by-the-token",
 "nlnet-codesupply-grant-5-000-to-50-000-eur-deadline-2027-01-03":"",
 "nlnet-grant-for-open-source-supply-chain-tools-send-it-to-a-team-in-europe":"",
 "oppose-id-checks-for-model-downloads-trace-act-h-r-11301":"oppose-registration-for-covered-model-downloads-trace-act-h-r-11301",
 "tell-congress-to-keep-ai-open":"oppose-registration-for-covered-model-downloads-trace-act-h-r-11301",
 "molmo3-fully-open-claim":"check-molmo3-files-before-you-repeat-the-fully-open-claim",
 "watch-their-policy-tracker-instead-of-building-your-own":"check-the-osaidefense-policy-tracker-for-one-bill-that-threatens-open-model-release-then-act-on-it-there",
 "oppose-id-registration-for-covered-model-downloads-trace-act-h-r-11301":"oppose-registration-for-covered-model-downloads-trace-act-h-r-11301",
 "watch-the-osaidefense-policy-tracker-instead-of-building-your-own":"check-the-osaidefense-policy-tracker-for-one-bill-that-threatens-open-model-release-then-act-on-it-there",
 "openeurollm-prelude-9b-auditable-fine-tuning-base":"",
 "wait-for-openeurollm-prelude-9b-final-data-and-chat-version":"",
 "ask-your-representative-to-support-h-r-10152-the-open-source-ai-leadership-act":"",
 "ask-your-state-lawmakers-to-protect-open-source-developers-before-2027-sessions":"",
 "run-cohere-transcribe-2-locally-under-apache-2-0-and-keep-transcription-private":"build-one-private-deployment-of-a-fully-open-model-then-sell-it-to-businesses-that-cannot-send-documents-out",
 "run-qwen4-35b-a3b-locally-apache-2-0-sell-it-if-you-want":"build-one-private-deployment-of-a-fully-open-model-then-sell-it-to-businesses-that-cannot-send-documents-out",
 "run-qwen4-35b-a3b-locally-apache-2-0-no-ceiling":"build-one-private-deployment-of-a-fully-open-model-then-sell-it-to-businesses-that-cannot-send-documents-out",
 "run-qwen4-35b-a3b-locally-under-apache-2-0-and-keep-your-api-money":"build-one-private-deployment-of-a-fully-open-model-then-sell-it-to-businesses-that-cannot-send-documents-out",
 "send-this-nlnet-supply-chain-grant-to-a-team-in-europe":"",
 "apply-by-december-17-for-the-openssf-mentorship-and-build-an-open-ai-system-that-finds-flaws-in-open-source-code":"",
 "apply-on-a-rolling-basis-for-up-to-100-000-usdc-from-filecoin-to-build-scoped-permissions-for-ai-agents":"",
 "build-an-open-source-engineering-agent-harness-by-january-5-for-400-000":"",
 "build-an-open-source-subnet-tool-by-january-19-for-a-share-of-17-000":"",
 "send-this-conscience-open-health-hardware-call-to-a-canadian-team-by-december-31-up-to-1-million-per-project":"",
 "send-this-eurohpc-call-to-a-european-consortium-20-million-euros-to-build-the-open-source-ai-factories-software-stack-by-april-6":"",
 "land-a-merged-security-patch-in-open-source-code-and-claim-up-to-20-000-from-google":"",
 "use-nvidia-nanolize-to-shrink-a-client-codebase-and-sell-the-token-savings":"",
 "install-openguardrail-and-sell-evidence-gates-for-teams-that-run-agents-in-production":"",
 "apply-to-the-firecrawl-founding-100-and-ship-one-open-source-build-every-30-days":"",
 "apply-by-december-31-for-a-gem-fellowship-grant-up-to-20-000-for-your-existing-ruby-project":"",
 "apply-for-a-graphql-community-grant-up-to-10-000-to-build-open-schema-tooling-for-agents":"",
 "apply-on-a-rolling-basis-for-up-to-25-000-in-codex-api-credits-to-maintain-your-open-source-project":"",
 "send-this-aws-hackathon-to-an-aws-partner-team-by-january-20-for-2-500-cash-for-an-open-source-agent-connector":"",
 "apply-on-a-rolling-basis-for-20-000-in-e2b-credits-to-run-open-source-agents-in-sandboxes":"",
 "sell-simulator-builds-from-client-data-with-sakana-autosim-and-hand-the-client-readable-code":"",
 "apply-by-january-15-for-up-to-250-000-a-year-from-nih-to-build-open-access-curation-tools-for-biomedical-data":"",
 "sell-governed-business-definitions-on-open-source-unity-ontology-so-client-agents-survive-a-model-switch":"",
 "sell-signed-agent-skill-distribution-with-the-open-nvidia-agent-package-specification":"",
 "send-this-wikimedia-rapid-fund-call-to-a-wikipedia-community-member-by-february-1-500-to-5-000-for-a-small-open-software-project":"",
 "apply-by-january-31-to-join-the-ostif-audit-team-and-get-paid-to-audit-open-source-code":"",
 "run-google-gnm-v4-on-a-cpu-and-sell-avatar-head-fitting":"",
 "run-spatialrt-on-one-rtx-4090-and-sell-faster-robot-simulation-setup-to-small-robotics-teams":"",
 "apply-on-a-rolling-basis-for-up-to-200-a-month-in-kilo-credits-to-maintain-your-open-source-ai-project":"",
 "apply-on-a-rolling-basis-for-20-000-qoder-credits-200-value-as-an-open-source-contributor":"",
 "apply-for-six-months-of-free-claude-ultra-as-an-open-source-maintainer":"",
 "apply-for-up-to-200-a-month-in-ona-credits-to-maintain-your-open-source-project":"",
 "apply-on-a-rolling-basis-for-10-000-in-cloudflare-credits-to-ship-the-web-layer-of-your-open-source-ai-product":"",
 "submit-an-openshellcon-talk-by-january-4-on-sandboxing-open-model-agents-and-win-a-free-kubecon-pass":"",
 "check-the-osaidefense-policy-tracker-before-you-build-your-own":"check-the-osaidefense-policy-tracker-for-one-bill-that-threatens-open-model-release-then-act-on-it-there",
 "claim-a-tinygrad-cash-bounty-and-land-a-tested-pull-request-in-the-mit-deep-learning-stack":"",
 "claim-a-tinygrad-cash-bounty-that-brings-one-fully-open-model-to-run-correctly":"",
 "prototype-free-on-nvidia-nim-endpoints-then-ship-on-a-model-you-own":"",
 "apply-on-a-rolling-basis-for-10-000-from-the-github-secure-open-source-fund-if-you-maintain-open-ai-code":"",
 "apply-to-floss-fund-for-10-000-to-100-000-to-maintain-your-open-source-ai-project":"",
 "apply-january-1-to-31-for-an-alpha-omega-grant-to-secure-the-open-source-ai-code-you-maintain":"",
 "apply-to-the-neon-open-source-program-for-sponsorship-money-to-maintain-the-open-source-ai-code-you-ship":"",
 "apply-to-the-herodevs-fund-for-paid-time-fixing-flaws-in-the-open-source-ai-code-you-maintain":"",
 "apply-january-18-to-february-2-to-mentor-google-summer-of-code-contributors-on-your-open-source-ai-project":"",
 "apply-january-8-to-february-7-for-a-paid-risc-v-mentorship-building-open-source-ai-tooling":"",
 "build-an-openclaw-workflow-by-december-23-for-1-000-in-credits-and-a-shot-at-an-nvidia-dgx-spark":"",
 "build-an-openclaw-workflow-on-one-fully-open-model-by-december-23-for-1-000-in-credits-and-a-shot-at-an-nvidia-dgx-spark":"",
 "build-one-open-source-crop-model-for-a-classic-esp32-in-the-farmedge-challenge-for-a-share-of-1-000":"",
 "build-one-open-source-crop-model-for-a-classic-esp32-in-the-farmedge-challenge-for-a-400-top-prize":"",
 "register-by-december-18-for-the-synalinks-hackathon-and-ship-apache-2-0-weight-space-code-for-up-to-250-euros":"",
 "oppose-california-sb-8-unless-it-protects-people-who-release-open-source-agents":"oppose-california-sb-8-unless-it-protects-people-who-release-open-models",
 "apply-by-december-20-for-the-m3-fellowship-3-000-to-4-000-a-month-to-publish-open-source-ai-security-work":"",
 "build-an-agent-factory-on-open-models-by-december-21-for-a-share-of-3-500-from-band-and-starfield":"",
 "apply-by-january-8-for-a-berkman-klein-fellowship-up-to-75-000-to-build-open-source-ai-tools-in-public":"",
 "send-this-lawmaker-outreach-prompt-to-a-builder-who-will-write-in-their-own-voice":"send-this-lawmaker-outreach-prompt-to-a-builder-who-will-write-against-one-bill-that-threatens-open-model-release",
 "build-one-agent-with-shared-memory-by-january-17-for-a-4-000-contextcon-grand-prize":"build-one-agent-with-shared-memory-on-a-fully-open-model-by-january-17-for-a-4-000-contextcon-grand-prize",
 "apply-on-a-rolling-basis-for-5-000-to-50-000-from-nosana-and-keep-everything-you-create":"apply-on-a-rolling-basis-for-5-000-to-50-000-from-nosana-to-train-or-host-one-fully-open-model",
 "build-one-offline-gaming-agent-by-march-1-for-a-share-of-50-000-from-kaggle-and-google-deepmind":"train-one-offline-gaming-agent-as-a-fully-open-model-by-march-1-for-a-share-of-50-000-from-kaggle-and-google-deepmind",
 "send-an-nsf-sbir-project-pitch-now-for-up-to-305-000-to-build-open-source-ai-your-small-business-owns":"send-an-nsf-sbir-project-pitch-now-for-up-to-305-000-to-build-one-fully-open-model-your-small-business-owns",
 "apply-on-a-rolling-basis-for-the-sequoia-open-source-fellowship-and-keep-ownership-of-your-open-ai-project":"",
 "enter-the-nia-start-up-challenge-by-january-15-for-a-24-000-cash-finalist-prize-to-build-open-ai-for-healthy-aging":"enter-the-nia-start-up-challenge-by-january-15-for-a-24-000-cash-finalist-prize-by-fine-tuning-one-fully-open-model-for-healthy-aging",
 "build-an-open-source-scouting-tool-by-january-12-for-a-6-000-cash-category-prize-from-cloud9-and-jetbrains":"build-a-scouting-tool-on-one-fully-open-model-by-january-12-for-6-000-from-cloud9-and-jetbrains",
 "send-this-nsf-data-provenance-grant-to-a-research-team-by-january-20":"send-this-nsf-data-provenance-grant-to-a-research-team-building-provenance-for-one-open-model-training-dataset-by-january-20",
 "build-an-overnight-agent-crew-by-december-23-for-up-to-1-500-cash-in-night-shift":"",
 "apply-for-a-100-000-goose-grant-to-build-open-source-agent-work-for-12-months":"apply-to-spiral-for-100-000-to-build-one-fully-open-model-you-cannot-sell",
 "apply-for-a-100-000-goose-grant-to-distribute-and-evaluate-one-fully-open-model-for-12-months":"apply-to-spiral-for-100-000-to-build-one-fully-open-model-you-cannot-sell",
 "finish-one-tether-qvac-task-for-up-to-4-000-in-grant-pay-for-local-ai-work":"finish-one-tether-qvac-on-device-inference-task-running-a-fully-open-model-for-up-to-4-000-in-grant-pay",
 "install-opensky-and-sell-private-voice-control-setups-that-run-on-the-client-desktop":"",
 "build-a-forge-agent-app-by-december-22-for-a-15-000-codegeist-first-prize":"",
 "comment-by-february-1-so-dot-builds-its-data-translation-tool-on-open-source-you-can-reuse":"comment-by-february-1-so-dot-runs-its-data-translation-tool-on-a-fully-open-model-anyone-can-reuse",
 "enter-name-that-llm-by-january-6-and-build-an-open-classifier-that-names-the-model-behind-a-passage":"enter-name-that-llm-by-january-6-and-publish-an-open-classifier-model-that-names-the-model-behind-a-passage",
 "send-cloudflare-infire-to-an-inference-builder-who-will-benchmark-the-open-rust-engine-in-public":"",
 "apply-on-a-rolling-basis-for-up-to-1-000-in-cloudrift-gpu-credits-for-one-open-source-ai-project":"apply-on-a-rolling-basis-for-up-to-1-000-in-cloudrift-gpu-credits-to-train-one-fully-open-model",
 "comment-by-february-16-so-nist-deepfake-forensics-tools-stay-open-for-anyone-to-inspect":"comment-by-february-16-so-nist-releases-its-deepfake-detection-model-weights-data-and-evaluation-code-openly",
 "submit-a-pycon-us-2027-talk-proposal-by-december-19-on-building-open-source-ai-with-python":"",
 "install-openagentcore-on-client-machines-and-sell-persistent-sandboxed-agent-sessions":"install-openagentcore-bundled-with-one-fully-open-model-on-client-machines-and-sell-persistent-sandboxed-agent-sessions",
 "install-helix-ai-on-a-client-machine-and-sell-a-private-document-workspace-they-own":"install-helix-ai-with-one-fully-open-model-on-a-client-machine-and-sell-a-private-document-workspace-they-own",
 "apply-for-a-futo-microgrant-of-1-000-to-5-000-for-your-open-source-ai-project":"apply-for-a-futo-microgrant-of-1-000-to-5-000-to-create-and-release-one-fully-open-model",
 "fork-the-sakana-code-harness-claim-10-in-credits-by-january-31-and-sell-an-auditable-coding-agent-setup":"",
 "sell-a-tokenizers-v1-migration-check-that-proves-token-ids-stay-stable-in-client-ai-apps":"",
 "enter-the-telcoretrieve-challenge-on-zindi-and-compete-for-a-share-of-the-25-000-euro-prize-pool-with-open-source-tools-only":"enter-the-telcoretrieve-challenge-on-zindi-building-on-one-fully-open-model-for-a-share-of-the-25-000-euro-prize-pool",
 "apply-for-up-to-30-000-in-vultr-open-source-credits-to-run-builds-and-demos-for-your-starred-project":"apply-for-500-a-year-in-starting-vultr-open-source-credits-to-host-and-distribute-one-fully-open-model",
 "send-this-300-honorarium-student-chapter-call-to-one-enrolled-student-by-december-23":"",
 "send-this-300-honorarium-student-chapter-call-to-one-enrolled-student-who-will-run-and-fine-tune-a-fully-open-model-on-campus-by-december-23":"",
 "oppose-the-defense-ai-accountability-act-unless-upstream-open-components-are-exempt":"oppose-the-defense-ai-accountability-act-unless-publishers-of-open-models-are-exempt",
 "install-qwenpaw-data-2-0-on-a-client-own-data-and-sell-audited-business-reports-they-can-recheck":"install-qwenpaw-data-2-0-with-one-fully-open-model-the-client-runs-and-sell-audited-business-reports-they-can-recheck",
 "apply-to-scaleway-for-up-to-42-000-euros-in-credits-through-nvidia-inception":"apply-to-scaleway-for-up-to-42-000-euros-in-credits-through-nvidia-inception-to-train-or-host-one-fully-open-model",
 "oppose-the-claim-act-unless-it-protects-people-who-release-open-models":"oppose-s-5886-the-claim-act-unless-it-protects-people-who-release-open-models",
 "seed-open-models-so-they-stay-downloadable":"",
 "apply-by-december-17-for-a-mozilla-fellowship-up-to-125-000-to-build-open-ai-people-can-own-and-run":"",
 "comment-by-december-18-so-the-nist-agent-attack-list-counts-auditable-open-models":"",
 "apply-on-a-rolling-basis-for-10-000-from-the-github-secure-open-source-fund-to-secure-one-fully-open-model-release":"",
 "run-nvidia-nemotron-3-5-decision-8b-on-your-own-gpu-to-route-agent-choices-for-less":"",
 "post-train-an-olmicro-fully-open-base-model-on-modest-hardware-and-sell-the-specialized-result":"",
 "apply-to-the-neon-open-source-program-for-sponsorship-money-to-maintain-one-fully-open-model":"",
 "apply-to-the-herodevs-fund-for-paid-time-fixing-flaws-in-one-fully-open-model":"",
 "run-molmoweb-2-2b-on-a-laptop-and-sell-private-web-research-that-never-leaves-the-machine":"",
 "fine-tune-nvidia-gr00t-n1-7-on-your-robot-demonstrations-and-sell-the-manipulation-cell":"",
 "run-nvidia-codonfm-5b-on-your-own-gpu-and-sell-codon-optimization-scoring-to-rna-teams":"",
 "register-by-december-18-for-the-synalinks-hackathon-and-publish-one-small-open-model-under-apache-2-0-for-up-to-250-euros":"",
 "run-wemm-embedding-omni-0-9b-on-your-own-machine-and-sell-private-search-over-text-images-audio-and-video":"",
 "run-sico-gui-4b-on-your-own-gpu-and-sell-supervised-android-automation-setup-to-small-businesses":"",
 "run-bienenelfe-mini-on-one-gpu-and-sell-private-english-and-german-document-work":"",
 "run-fm-pochi-32b-on-rented-gpus-and-sell-checked-proof-drafting":"",
 "run-zgcm-1-5-27b-on-one-gpu-and-sell-a-private-office-agent":"",
 "run-zaya1-5-8b-diffusion-on-one-gpu-and-sell-fast-private-coding-agent-work":"test-zaya1-5-8b-diffusion-on-one-rented-h200-before-you-sell-a-private-coding-setup-to-a-small-software-shop",
 "run-nanbeige4-3-3b-on-your-own-machine-and-sell-private-office-and-coding-agent-setups":"",
 "run-grafana-gavel-1-flash-on-one-24-gb-gpu-and-sell-private-agent-session-grading":"",
 "build-a-private-in-browser-image-tool-with-diffusers-js-and-bonsai-image-then-sell-it-to-client-sites":"",
 "run-k2-horizon-7b-locally-audit-its-training-record-and-sell-the-private-setup":"",
 "fine-tune-inkling-2-mini-base-on-one-nvidia-dgx-spark-and-sell-private-multimodal-setups":"",
 "run-qwen4-35b-a3b-locally-and-sell-private-multimodal-agent-setups":"",
 "fine-tune-openeurollm-prelude-9b-for-a-client-who-needs-many-languages":"",
 "install-opensky-with-one-local-open-model-and-sell-private-voice-control-setups-that-run-on-the-client-desktop":"",
 "run-theta-200m-on-your-own-gpu-and-sell-model-zoo-search-and-audit-demos":"",
 "run-nvidia-nemotron-3-5-bolt-e2b-on-a-small-machine-and-sell-private-local-assistants":"",
 "run-matilda-quokka-1-40b-on-rented-gpus-and-sell-private-coding-and-maths-reasoning":"",
 "run-sabi-noema-1-5-on-your-own-machine-and-sell-private-coding-agent-setups":"",
 "run-nvidia-nv-reasyn-142m-v3-on-your-own-gpu-and-sell-private-synthesis-route-screening":"",
 "sell-robot-cell-perception-setup-on-nvidia-scenefields-v1-and-cheap-jetson-hardware":"",
 "sell-a-fixed-fee-model-risk-audit-with-nvidia-model-risk-bench-for-teams-running-open-models":"",
 "sell-two-arm-robot-cell-setup-with-ora-and-keep-the-client-station-running-on-weights-the-client-owns":"",
 "run-vloop-7b-on-one-gpu-and-sell-private-video-question-answering-setup-to-training-and-safety-teams":"",
 "run-nvidia-halos-safety-reasoner-on-one-workstation-gpu-and-sell-driving-simulation-rollout-review":"",
 "run-a-lampas-ring-of-rented-gpus-and-sell-frontier-size-open-model-serving-without-a-datacenter-contract":"",
 "measure-nvidia-solospec-on-a-client-nemotron-workload-and-sell-the-serving-speedup-you-can-prove":"",
 "retrain-the-smolswarm-recipe-on-a-client-s-checkable-tasks-and-sell-the-four-agent-team-setup":"",
 "run-mistral-5-nano-on-one-gpu-and-sell-private-cyber-defense-setups":"",
 "fork-the-sakana-code-harness-run-one-fully-open-model-you-control-and-sell-an-auditable-coding-agent-setup":"",
 "sell-a-tokenizers-v1-migration-check-for-one-fully-open-model-deployment-you-ship-and-support":"",
 "run-cellgemma-on-one-gpu-and-sell-private-perturbation-screens-to-small-research-labs":"",
 "sell-a-private-mistral-5-flash-deployment-to-a-firm-under-the-license-revenue-line-never-token-resale":"",
 "run-eka-1-for-a-client-who-needs-code-and-reasoning-in-indian-and-global-south-languages":"",
 "sell-a-private-amazon-ergo-deployment-to-a-firm-under-the-license-revenue-line-never-token-resale":"",
 "run-manta-4b-on-one-16-gb-gpu-and-sell-research-validation-never-diagnosis":"",
 "check-the-transcribepsy2-license-phrase-then-sell-private-on-device-transcription-in-25-european-languages":"",
 "train-one-household-task-policy-on-a-heir-slice-and-sell-a-robot-demo-built-only-on-data-you-may-redistribute":"",
 "run-touchwam-on-one-24-gb-gpu-and-sell-tactile-robot-hand-setup-you-can-inspect":"",
 "fine-tune-molmo-3-4b-or-8b-on-client-images-now-that-ai2-released-the-fine-tuning-code":"",
 "run-eta0-27b-in-simulation-first-then-sell-supervised-robot-task-setup-on-weights-the-client-owns":"",
 "test-one-open-model-for-memorized-works-then-distribute-its-weights-in-the-uk-under-the-getty-ruling":"",
 "fine-tune-bilge-9b-base-and-sell-private-turkish-document-work-a-client-runs-in-house":"",
 "retrain-ai2-maniflow-tb-on-toyblocks-v2-data-and-show-a-checked-robot-block-setup-you-can-rebuild":"",
 "run-luxical-two-on-one-client-cpu-and-sell-private-document-grouping-with-no-gpu":"",
 "run-kreflux-reward-9b-on-one-24-gb-gpu-and-sell-private-answer-grading-for-open-models":"",
 "run-nvidia-cosmos3-edge-on-a-jetson-orin-nano-super-and-sell-private-live-camera-captioning-to-small-workspaces":"",
 "run-ernie-5-5-flash-preview-on-rented-gpus-and-sell-private-spreadsheet-and-document-agent-setups":"",
 "run-arbiter-ms-on-one-workstation-and-sell-private-candidate-ranking-to-small-metabolomics-labs":"",
 "retrain-spar-9b-from-its-open-robot-data-and-code-then-sell-supervised-robot-arm-setup-on-weights-the-client-owns":"",
 "run-nvidia-nvfp4-qwen4-35b-on-one-blackwell-gpu-and-sell-private-multimodal-agent-setups":"",
 "fine-tune-weathernext-2-mini-on-one-local-variable-and-sell-a-private-forecast-setup-with-uncertainty-bands":"",
 "run-relic-y2k-20b-chat-and-sell-checked-forecasting-audits-on-weights-the-client-owns":"",
 "run-lento-1-0-and-sell-one-supervised-robot-arm-setup-on-apache-2-0-weights-the-client-owns":"",
 "self-host-a-nvidia-nim-container-running-a-fully-open-model-then-ship-that-same-model":"",
 "self-host-a-nvidia-nim-container-running-a-fully-open-model-for-your-own-work":"",
 "oppose-the-four-state-lawsuit-that-would-halt-release-of-new-high-risk-models-until-independent-verification":"send-the-four-state-lawsuit-filing-to-other-open-builders-so-they-can-act-with-full-facts",
 "apply-to-together-ai-for-up-to-15-000-in-credits-and-fine-tune-a-fully-open-model":"apply-to-together-ai-for-up-to-15-000-in-credits-for-selected-startups-and-fine-tune-a-fully-open-model",
 "apply-by-december-20-for-the-m3-fellowship-3-000-to-4-000-a-month-to-audit-one-open-model-in-public":"",
 "apply-by-january-8-for-a-berkman-klein-fellowship-up-to-75-000-to-audit-one-fully-open-model-in-public":"",
 "apply-on-a-rolling-basis-for-the-anthropic-fellows-program-at-4-615-a-week-to-publish-research-built-on-open-source-models":"",
 "apply-on-a-rolling-basis-for-up-to-25-000-in-baseten-credits-to-train-and-deploy-an-open-source-model":"apply-on-a-rolling-basis-for-up-to-25-000-in-baseten-credits-for-product-startups-consultancies-and-agencies-excluded-to-train-and-deploy-an-open-source-model",
 "apply-to-denvr-ai-ascend-for-1-000-to-25-000-in-compute-credits-to-train-a-fully-open-model":"apply-to-denvr-ai-ascend-for-1-000-to-25-000-in-compute-credits-for-early-stage-startups-in-the-us-canada-or-uk-to-train-a-fully-open-model",
 "apply-for-up-to-30-000-in-vultr-open-source-credits-to-host-and-distribute-one-fully-open-model":"apply-for-500-a-year-in-starting-vultr-open-source-credits-to-host-and-distribute-one-fully-open-model",
 "run-the-sunflower-gguf-on-one-machine-and-sell-private-african-language-translation":"send-the-sunflower-gguf-setup-to-one-clinic-school-or-aid-group-that-owns-a-machine",
 "apply-for-fly-io-startup-credits-up-to-100-000-and-spend-them-hosting-one-fully-open-model":"apply-for-fly-io-startup-credits-up-to-1-000-bootstrapped-and-spend-them-hosting-one-fully-open-model",
 "apply-to-gmi-cloud-scale-cohort-3-for-500-in-credits-plus-up-to-4-500-in-matching-credits-to-host-one-fully-open-model":"apply-to-gmi-cloud-scale-cohort-3-for-500-in-credits-to-host-one-fully-open-model",
 "apply-january-1-to-31-for-an-alpha-omega-grant-to-secure-one-fully-open-model-release-pipeline":"",
 "apply-to-floss-fund-for-10-000-to-100-000-to-maintain-one-fully-open-model-release":"",
 "sell-offline-multilingual-transcription-setups-with-tinyasr-a-30-mib-open-source-speech-model-for-75-languages":"sell-offline-multilingual-transcription-setups-with-tinyasr-a-30-mib-open-weights-speech-model-for-75-languages",
}
# Scope gate (Chris, 2026-12-17): open source AI models only, not open
# source in general. Closed-model perks for OSS work never return.
for _o in opps:
    _t=_o['title'].lower()
    assert not any(b in _t for b in ('claude ultra','codex api credits','ruby project','graphql community grant','maintain your open source project','alpha-omega grant','floss/fund')), f"scope gate: {_o['title']}"

# Plausibility gate (Chris, 2026-12-18, corrected 2026-12-19): no named
# payer is required. Cards must be realistic business opportunities: a
# real customer type, recurring pain, reachable channel, supportable
# deliverable, plausible price. Expired calls never return.
for _o in opps:
    _t=_o['title'].lower()
    assert not any(b in _t for b in ('mozilla fellowship up to $125,000','synalinks hackathon')), f"plausibility gate: {_o['title']}"
current={slug(o['title']) for o in opps}
by_slug={slug(o['title']):o for o in opps}
for old,new in redirects.items():
    assert new in current or new=="", f"redirect target missing: {new}"
    assert old not in current, f"redirect source is a live slug: {old}"
    p=pathlib.Path("opportunity")/old; p.mkdir(parents=True,exist_ok=True)
    if new=="":
        p=pathlib.Path("opportunity")/old; p.mkdir(parents=True,exist_ok=True)
        (p/"index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8">{CACHE_META}<meta name="build" content="{BUILD_ID}"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"><title>Less Closed</title><meta name="description" content="{len(opps)} opportunities to gain financial, social, health, and moral capital."><link rel="canonical" href="https://lessclosed.com/"><meta property="og:title" content="Less Closed"><meta property="og:description" content="{len(opps)} opportunities to gain financial, social, health, and moral capital."><meta property="og:type" content="website"><meta property="og:url" content="https://lessclosed.com/"><meta property="og:image" content="https://lessclosed.com/{og_main_name}"><meta property="og:image:alt" content="Less Closed. {len(opps)} opportunities to gain financial, social, health, and moral capital."><meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@superpager"><meta name="twitter:title" content="Less Closed"><meta name="twitter:description" content="{len(opps)} opportunities to gain financial, social, health, and moral capital."><meta name="twitter:image" content="https://lessclosed.com/{og_main_name}"><meta name="twitter:image:alt" content="Less Closed. {len(opps)} opportunities to gain financial, social, health, and moral capital."><meta name="twitter:creator" content="@superpager"><meta http-equiv="refresh" content="0; url=https://lessclosed.com/?v={BUILD_ID}"></head><body><p><a href="https://lessclosed.com/?v={BUILD_ID}">All opportunities.</a></p></body></html>')
        stale=None
        for stale in p.glob("og*.png"): stale.unlink()
        continue
    target=f"https://lessclosed.com/opportunity/{new}/"
    tgt=by_slug[new]
    # Redirect previews carry the target card in full: decision, title,
    # source, act location, likelihood, confidence, and capitals.
    tdesc=esc(descs[new]); thead=f'{esc(tgt["decision"])}: {esc(tgt["title"])}'
    talt=thead+f'. Source: {esc(tgt["sourced_from"])}.'+('' if tgt['decision']=='Ignore' else f' Act: {esc(act_label(tgt["url"]))}.')
    (p/"index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8">{CACHE_META}<meta name="build" content="{BUILD_ID}"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"><title>{thead} | Less Closed</title><meta name="description" content="{tdesc}"><link rel="canonical" href="{target}"><meta property="og:title" content="{thead}"><meta property="og:description" content="{tdesc}"><meta property="og:type" content="article"><meta property="og:url" content="{target}"><meta property="og:site_name" content="Less Closed"><meta property="og:image" content="{target}og-{og_hash[new]}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{talt}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@superpager"><meta name="twitter:title" content="{thead}"><meta name="twitter:description" content="{tdesc}"><meta name="twitter:image" content="{target}og-{og_hash[new]}.png"><meta name="twitter:image:alt" content="{talt}"><meta name="twitter:creator" content="@superpager"><meta name="theme-color" content="#ffffff"><meta http-equiv="refresh" content="0; url={target}?v={BUILD_ID}">{shared_css}</head><body><main class="deep"><div class="deep-head"><a class="wordmark" href="/">lessclosed<i>.</i></a></div><p>This opportunity moved. <a href="{target}?v={BUILD_ID}">Open it</a>.</p></main></body></html>')
    stale=None
    for stale in p.glob("og*.png"): stale.unlink()
dirs={p.name for p in pathlib.Path("opportunity").iterdir() if p.is_dir()}
assert dirs==current|set(redirects), f"opportunity directories must be live slugs or listed redirects: {dirs^(current|set(redirects))}"
# Main preview is rendered from data.json, so its count and decision
# counts can never go stale at the same total. Stale count files go away.
def og_main(path):
    W,H=1200,630
    img=Image.new("RGB",(W,H),"white"); dr=ImageDraw.Draw(img)
    def font(sz,bold=False):
        p="/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
        return ImageFont.truetype(p,sz)
    dr.ellipse([60,60,108,108],fill=(194,65,12))
    dr.text((128,62),"lessclosed.",font=font(44,True),fill="black")
    dr.text((60,180),"Protect the right to create, use,",font=font(44,True),fill="black")
    dr.text((60,240),"and distribute open source AI.",font=font(44,True),fill="black")
    dr.text((60,330),f"{len(opps)} opportunities",font=font(64,True),fill="black")
    dr.text((60,420),"Gain financial, social, health, and moral capital",font=font(32),fill=(70,70,70))
    dr.line([60,505,W-60,505],fill="black",width=2)
    dr.text((60,528),money_headline,font=font(32,True),fill="black")
    for txt,sz,bold in [("Protect the right to create, use,",44,True),("and distribute open source AI.",44,True),(f"{len(opps)} opportunities",64,True),("Gain financial, social, health, and moral capital",32,False),(money_headline,32,True)]:
        assert 60+dr.textlength(txt,font=font(sz,bold))<=W-60, f"main preview line too wide: {txt}"
    img.save(path)
og_main(pathlib.Path(f"{og_main_name}"))
for stale in pathlib.Path(".").glob("og-main-*.png"):
    if stale.name!=f"{og_main_name}": stale.unlink()
# Main preview stays in sync: its filename carries the opportunity count,
# so adding or removing a card fails here until a matching preview exists.

def og_money(path):
    W,H=1200,630; img=Image.new("RGB",(W,H),"white"); dr=ImageDraw.Draw(img)
    def font(sz,bold=False):
        return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",sz)
    dr.ellipse([60,60,108,108],fill=(194,65,12)); dr.text((128,62),"lessclosed.",font=font(44,True),fill="black")
    lines=[(money_title,84,True,"black",168),(f"{len(money_items)} ways to get paid.",40,True,(194,65,12),282),("Stated amounts, cash, grants, and credits.",34,False,(70,70,70),340)]
    for txt,sz,bold,fill,y in lines:
        assert 60+dr.textlength(txt,font=font(sz,bold))<=W-60, f"money preview line too wide: {txt}"
        dr.text((60,y),txt,font=font(sz,bold),fill=fill)
    dr.line([60,412,W-60,412],fill="black",width=2)
    y=438
    for kind,label in MONEY_KINDS.items():
        dr.text((60,y),label,font=font(30),fill=(70,70,70))
        v=usd(money_totals[kind]); dr.text((W-60-dr.textlength(v,font=font(30,True)),y),v,font=font(30,True),fill="black"); y+=44
    assert y<=H-24, "money preview rows overflow"
    img.save(path)
og_money(pathlib.Path("money")/money_og)
for stale in pathlib.Path("money").glob("og-money-*.png"):
    if stale.name!=money_og: stale.unlink()
assert money_og in money_page and (pathlib.Path("money")/money_og).exists(), "money preview missing"
assert money_title in money_page and money_title in out and money_title in money_desc, "money headline must match homepage, page, and preview"
assert money_total==sum(money_totals.values()), "money headline must be the stated total"
assert "weighted" not in money_page.lower() and "likelihood you can act" not in money_page, "money page shows stated amounts only, no weighting"
assert "Maximums, not a paycheck" not in money_page and "One person will not win" not in money_page, "money page carries no disclaimer copy"
assert "Credits pay a compute bill, not you" not in money_page, "credits note must stay bound to the credits amount, never trail the total"
for _kind,_label in MONEY_KINDS.items():
    _head=f'<h2>{_label} <span class="count">{usd(money_totals[_kind])}</span></h2><p class="howto">{MONEY_NOTES[_kind]}</p>'
    assert _head in money_page, f"money kind note must sit directly under its amount: {_kind}"
assert all(usd(o["money"]["amount_usd"]) in money_page for o in money_items), "every money row shows its stated amount"
assert "ways to get paid" in out and 'href="/money/"' in out, "homepage money total missing"
assert 'class="money-home"' in out and 'class="money"><a href="/money/"' not in out, "homepage money stays one quiet line, never a hero button"
assert f"{og_main_name}" in out, "main preview image filename does not match opportunity count"
assert "each routed" not in out and "Exploit, Ensure, Share, or Ignore" not in out.split("</head>")[0], "main preview carries no routing explanation"
assert out.count(money_headline)>=4, "main preview description and alt carry the computed on-the-table line"
assert pathlib.Path(f"{og_main_name}").exists(), "main preview image missing for opportunity count"
assert "capital gains" not in out.lower(), "banned phrase in index"
assert "capital gains" not in pathlib.Path("data.json").read_text().lower(), "banned phrase in data"
for o in opps:
    assert kind_html(o) in out, f"openness tag not visible on index: {o['title']}"
    # Reviewed cards show every capital line on the index. Unreviewed
    # cards collapse to one row there, so their capital lines must show
    # in full on the deep page the row opens.
    _where=out if not o.get("review") else pathlib.Path(f"opportunity/{slug(o['title'])}/index.html").read_text()
    for cap in ("Financial","Social","Health","Moral"):
        assert esc(o["impacts"][cap]) in _where, f"capital line not visible: {o['title']} {cap}"
pathlib.Path("index.html").write_text(out)
# Freshness contract: version.json names the current build, and every
# page a reader can land on carries that build and the check that
# reloads a stale copy. A page without either fails the build.
pathlib.Path("version.json").write_text(json.dumps({"build": BUILD_ID, "opportunities": len(opps)}) + "\n")
assert f'<meta name="build" content="{BUILD_ID}">' in out and "/version.json" in out, "index missing build id or freshness check"
for page in list(pathlib.Path("opportunity").glob("*/index.html"))+[pathlib.Path("evidence/index.html"),pathlib.Path("money/index.html")]:
    text = page.read_text()
    assert f'<meta name="build" content="{BUILD_ID}">' in text, f"page missing build id: {page}"
    assert "no-store" in text, f"page missing cache meta: {page}"
print("index.html rendered from data.json:", len(d["models"]), "models, build", BUILD_ID)
