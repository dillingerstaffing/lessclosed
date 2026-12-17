# less closed.

**Protect the right to create, use, and distribute open source AI.**

[lessclosed.com](https://lessclosed.com/) is one page of decisions.
Every opportunity routes to exactly one:

| Decision | Meaning |
|---|---|
| **Exploit** | Take it now. |
| **Ensure** | Make it certain enough to take. |
| **Share** | Send it to the person who should decide. |
| **Ignore** | Leave it, with the reason visible. |

Under each decision: what you gain, how likely you are to gain it,
where the claim came from, and where you act.

---

## The whole system

```text
data.json ──► generate.py ──► index.html
     │              ├────────► evidence/index.html
     │              ├────────► opportunity/<slug>/index.html
     │              ├────────► hashed social previews
     │              └────────► version.json
     └────────► served raw, so anyone can audit every line
```

One source of truth. One generator. No database, no build service,
no runtime dependency. `template.html` holds layout and nothing else.
Generated files are never edited by hand.

## Publish

```sh
# 1. Edit data.json or template.html
# 2. Generate. Assertions fail the build on any broken rule.
python3 generate.py
# 3. Commit, push, wait for Pages, verify the live page.
```

A push is not published. Published means the live build id in
`version.json` matches the local build and the page renders it.

## Freshness

Every page carries a build id hashed from the data, template, and
generator. `version.json` names the current build. A reader holding a
cached page checks it without cache on open, on return, and on
back-forward restore, then reloads once, keeping scroll position.
Frequent readers always land on the latest build. Do not remove this.

## Evidence

Every claim carries primary evidence or a visible
**LACKS PRIMARY EVIDENCE** flag. There is no third state.

Models are scored on seven yes or no questions. A conditional yes
counts as no. Scores are computed, never typed.

| Score | Meaning |
|---|---|
| **7/7** | Fully open source. You can rebuild it from published data and code. |
| **6/7** | Open weights, a subset of open source. No rebuild. |
| **Below** | Conditional, then closed. The row says which questions failed. |

The scoreboard lives at [lessclosed.com/evidence](https://lessclosed.com/evidence/).
The main page stays decisions only, with definitions at the foot.

## The card

Every opportunity carries, in this order:

1. **Decision and openness tag.** Open source, open weights, or both.
2. **Why**, in plain sentences. One actor, one verb.
3. **One overall likelihood**, calibrated label plus percentage:
   almost certain over 95%, very likely about 90%, likely about 70%,
   even chance about 50%, unlikely about 30%, very unlikely about 10%,
   remote under 5%.
4. **Confidence**, separate from likelihood, naming its source.
5. **Four capital lines**, always visible, never behind disclosure:
   Financial, Social (bonding or bridging, named), Health, Moral.
6. **Source, evidence, act location.** Act means where a person
   actually does the thing. An article is evidence, never the act.
7. **Deep link last**, to the card's own page, with a social preview
   that fits decision, likelihood, capitals, source, and act location
   with nothing cut off.

Government cards route reading, discussion, tracking, and action
through [osaidefense.org](https://osaidefense.org/). This site
supplements it with evidence and routing. It never diverts a reader
away from it, and it never duplicates its work.

Unreviewed government cards carry a **Not yet reviewed** tape and sit
in one compact scrolling row until a human clears them. Their deep
pages keep the full analysis.

## Rules the generator enforces

The build fails, it does not warn, when any of these break:

- One decision per card. Newest first inside each decision.
- Exactly one calibrated likelihood. Never per capital.
- Confidence states one level and names its source.
- Every labeled claim (fact, judgment, assumption) has exactly one
  grade, source reliability and information credibility separate,
  in the same order, in data only.
- Two competing hypotheses, diagnostic evidence, indicators, and a
  reroute trigger naming the destination decision.
- Four capital lines, plain full sentences, named actor, gains first.
  A zero line needs a very strong case.
- No duplicate titles, no duplicate act links. Same action plus same
  capital is one card.
- Renamed or removed cards keep a redirect. Every opportunity
  directory is a live slug or a listed redirect.
- Preview text fits by measured pixel width. The main preview
  filename carries the opportunity count and fails on mismatch.
- Each share page carries its own evidence link, asserted against
  the rendered page.
- Openness tag on every card. Build id and cache check on every page.
- No em dashes.

## Docs

- [Design](docs/design.md): the visual and reading rules.
- [Data](docs/data.md): the schema, field by field.
- [Publishing](docs/publishing.md): the release checklist.
- [Invariants](docs/cf/_index.md): knowledge that lives outside the code.

## Audit it

The data is the audit trail:
[lessclosed.com/data.json](https://lessclosed.com/data.json)

Corrections are welcome. A claim without primary evidence is flagged
until someone supplies it.
