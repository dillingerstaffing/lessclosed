# Less Closed

`data.json` is the single source of truth. It is served at https://lessclosed.com/data.json
so anyone can audit a score line by line.

To change anything: edit `data.json`, run `python3 generate.py`, commit.
`index.html` is generated; never edit it by hand. `template.html` holds layout only.

Every model row must carry primary-source evidence, or it renders a visible
LACKS PRIMARY EVIDENCE flag. Scores are computed from the seven yes/no
answers; a conditional yes counts as no.
