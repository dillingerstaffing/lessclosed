# Data

`data.json` is the single source of truth, served raw at
https://lessclosed.com/data.json so anyone can audit a line.

## Top level

| Key | Holds |
|---|---|
| `site` | Title, goal, canonical URLs. |
| `questions` | The seven yes or no openness questions. |
| `rule` | How answers become a score. Conditional yes counts as no. |
| `models` | Scored rows for the evidence page. |
| `definitions` | Open source, open weights, conditional, closed. |
| `showcases` | Real deployments, 6/7 and above only, generator enforced. |
| `opportunities` | The decision cards. Newest first per decision. |
| `capital_definitions` | Financial, Social, Health, Moral, in plain words. |

## An opportunity

| Field | Rule |
|---|---|
| `title` | Plain, specific. Oppose cards name the bill. Unique. |
| `decision` | Exactly one: Exploit, Ensure, Share, Ignore. |
| `openness` | `open source`, `open weights`, or `both`. Required. |
| `capital` | The top capitals only. Impacts always carry all four. |
| `why` | Plain sentences. No competing likelihood estimate. |
| `likelihood` | One overall judgment, calibrated label plus one percentage, naming the routed step and the actor. Never per capital. |
| `confidence` | One level, low, medium, or high, naming its source with "based on". Separate from likelihood. |
| `impacts` | Financial, Social, Health, Moral, in that order. Full sentences, named actor, gains first. Social names bonding or bridging. |
| `url` | The act location: where a person does the thing. Unique across cards. |
| `evidence` | Primary source, or the card renders a visible lacks-evidence flag. |
| `links` | Read, discuss, track. Never repeats the act or evidence URL. |
| `scripts` | Call scripts, each under its own titled disclosure. |
| `claims` | Every load-bearing statement labeled fact, judgment, or assumption. |
| `grades` | One grade per claim, same order. Source reliability A to F and information credibility 1 to 6, graded separately, source named. Assumptions grade F/6. |
| `hypotheses` | Two competing explanations. |
| `diagnostic_evidence` | What observation separates them, including the middle outcome. |
| `assumptions` | Register matching the labeled assumptions, each with a test and review date. |
| `indicators` | At least two signs to watch. |
| `reroute_if` | The trigger and the destination decision it moves to. |
| `featured` | Government call cards join the featured strip. |
| `review` | `Not yet reviewed` until a human clears the card. Tapes and compacts it. |
| `sourced_from` | Provenance. Government cards route through osaidefense.org. |
| `question_type` | Descriptive, explanatory, estimative, or warning. |
| `date` | When the card entered the board. Drives newest-first order. |

## A model row

Name, company, license, one plain fact, seven answers, class, and
primary evidence. The score is computed from the answers. Question
seven is yes only when published data and code prove a rebuild of
the shipped artifact, post-training included. 7/7 is fully open
source and rebuildable. 6/7 failing only rebuild is open weights,
a subset of open source, never framed as better than it.

## What never goes in

- A likelihood per capital. One judgment per card.
- A zero capital line without a steelmanned case.
- An act link to an article. Evidence is not action.
- Support for government regulation of open source. If a card could
  promote regulation or impede liberty, it does not ship.
- Derivation sources or methodology explanation. The site shows
  decisions and evidence. It does not narrate how it thinks.
- Em dashes.
