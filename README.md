# Less Closed

`data.json` is the single source of truth. It is served at https://lessclosed.com/data.json
so anyone can audit a score line by line.

To change anything: edit `data.json`, run `python3 generate.py`, commit.
`index.html` is generated; never edit it by hand. `template.html` holds layout only.

Every generated page carries a build id, and `version.json` names the
current build. A reader holding a cached page checks `version.json`
without cache when they open or return to the page and reloads itself
once to the current build, keeping scroll position. Do not remove
that check: the host sets its own cache headers, so a meta tag alone
cannot keep frequent readers current.

Every model row must carry primary-source evidence, or it renders a visible
LACKS PRIMARY EVIDENCE flag. Scores are computed from the seven yes/no
answers; a conditional yes counts as no.

Showcases live in `data.json` under `showcases`: model (must match a scored
row), title, problem, outcome, url, date, evidence. A showcase renders in
the Showcases section and as a link under its model's row. No showcases, no
section. Same evidence rule as models.
Showcases are for models scoring 6/7 and above only; the generator rejects
anything below. The empty state says so on the page.
