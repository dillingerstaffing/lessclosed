# Publishing

## The loop

1. Pull first. Other hands publish here. Never generate from a
   stale template or stale data.
2. Edit `data.json` or `template.html`. Never generated files.
3. Run `python3 generate.py`. Assertions are the review: a failure
   names the card and the rule. Fix the data, not the assert,
   unless the rule itself changed on purpose.
4. Read the diff. Confirm only intended cards moved, counts match,
   and no redirect or preview was orphaned.
5. Commit with a neutral message naming the visible change.
6. Push. Wait for the Pages build.
7. Verify live: `version.json` build matches local, the changed
   page renders, the preview image serves, phone width holds.
8. Report with the link. Never report before live.

## Before adding a card

- Dedupe: same action plus same capital is the same card.
- Primary evidence in hand, or a visible lacks-evidence flag.
- Act location is where a person acts.
- Government card: read, discuss, track, and act all route through
  osaidefense.org, and the card ships `Not yet reviewed`.
- Open weights pick: one plain sentence saying why it beats the
  fully open option here. Otherwise recommend open source.
- Building beats banning. Prefer the card that makes something.

## Before removing or renaming

- Keep a redirect from the old slug.
- The generator asserts every opportunity directory is a live slug
  or a listed redirect. An orphan fails the build.

## Freshness contract

Build id on every page, hashed from data, template, and generator.
`version.json` names the current build. Cached pages self-refresh
once, keeping scroll. Preview filenames carry a hash, and the main
preview filename carries the opportunity count. If counts move and
the preview does not, the build fails. That is intentional.
