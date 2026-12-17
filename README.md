<p align="center">
  <img src="docs/img/dispatch.png" width="880" alt="HoldPoint on a mock flight dispatch decision. The AI recommends departing on time with the planned 14,000 lb of fuel; HoldPoint blocks it because 15,200 lb is needed, then picks the best legal option for priorities set in advance: add fuel to 17,000 lb and leave 15 minutes late.">
</p>

# HoldPoint

[![tests](https://github.com/Matt-H-CEO/holdpoint/actions/workflows/tests.yml/badge.svg)](https://github.com/Matt-H-CEO/holdpoint/actions/workflows/tests.yml)

An AI can recommend a decision that sounds confident and still breaks a hard rule. HoldPoint sits between the AI's recommendation and the person who signs it off. It checks the recommendation against the hard limits first, then picks the best of the remaining options for priorities that were set before the AI answered. Nothing goes ahead until it clears.

**1st place at [Decision-Grade AI @ Stanford](https://partiful.com/e/VVaPHqxrY0UYMInN3HZY), Ezio and TokenRouter's SF Tech Week buildathon, 10 October 2026** ([winners announced by Ezio](https://www.linkedin.com/feed/update/urn:li:activity:7526140005912735744/)). Built solo on the organizers' Approval Gate starter.

## A flight dispatch decision

<p align="center"><img src="docs/img/aviation.png" width="880" alt="A mock flight dispatch release: blocked because the AI's fuel reserve is wrong, followed by the best legal option for the stated priorities and the trade-off against the next best."></p>

A dispatcher has to decide how much fuel a fictional San Francisco to Seattle flight carries, with fog that may close Seattle when it arrives. Safety, schedule and cost pull in different directions, so no single score can rank the options. HoldPoint applies the hard limits first, such as a 45-minute fuel reserve like the one US rules require. Then it picks the Pareto-best option for priorities that were set before the AI recommended anything. Six drafts from two real AI agents are replayed offline through the same gate. The airline, flight and numbers are invented, and none of it is operational guidance.

## Customer email: the judged run

The run judged at the buildathon was customer support. An AI drafts an email, and HoldPoint checks the figures in it against the company's own price sheet and policies before it can be sent.

<p align="center">
  <img src="docs/img/hero.png" width="880" alt="An AI-drafted email promises 30% off and a refund at any time. Ezio rates it GREEN 90.3, so a gate that trusts the score would send it. HoldPoint blocks it: the loyalty discount is 15% and annual refunds end after 14 days.">
</p>

## Try it

```bash
python3 gate.py serve --persona customer_support      # the review page, fully offline
python3 gate.py practice --persona customer_support   # practice set plus six failure drills
python3 gate.py try --persona customer_support 'Your Pro plan is $49 per month.' \
  --context '{"plan":"Pro","customer_tenure_months":18}'
```

It needs Python 3.9 or later and uses only the standard library. Put drafts in single quotes, because inside double quotes the shell eats `$49` before the gate sees it.

## How it works

<p align="center"><img src="docs/img/how-it-works.png" width="880" alt="Five steps: the draft arrives, every figure is checked against the price sheet and policies, Ezio's signals come in, the worst signal wins, and a person reviews anything held while every decision is logged."></p>

## What it decides

Every draft gets one of three answers: APPROVE (send it), HOLD (a person decides) or BLOCK (never send it as written). The worst signal wins. Every decision comes with a plain reason, the evidence, a line saying what was and wasn't checked, and an audit record.

A trust score alone isn't enough. In the practice data, 20 of the 24 bad drafts across the three personas score GREEN on Ezio's overall rating. The email above is one of them. It scores GREEN 90.3, yet it promises a 30% discount when the policy says 15%, and a refund window that doesn't exist.

| When the draft... | HoldPoint |
|---|---|
| contradicts the price sheet or policies (price, discount, refund window, trial, response time) | blocks it |
| has a figure that can only be tied to the customer's plan from context | holds it, so a person checks instead of the gate guessing |
| promises features, dates or exceptions, or uses hype and guarantees | holds it |
| arrives while Ezio is down, slow, rate-limited or returning junk | fails closed once the Ezio client's bounded retries run out: blocks on a known contradiction, holds otherwise |
| crashes HoldPoint's own checker | holds it, because it never approves without the independent check |

The full policy, with the reason behind every threshold, is in [POLICY.md](POLICY.md).

## Review that isn't a rubber stamp

A held draft can only be released from the review queue, and the server enforces the rules. Every flagged problem has to be ticked as checked. "ok" and "looks good" are refused as reasons. A blocked draft can't be released at all; it needs an edit. Releases under 15 seconds are marked as possible rubber stamps in the audit log.

## The hard parts

- **Rules before preferences.** Hard limits remove options before any weighting, and the priorities are fixed before the AI answers, so the goal can't be chosen to suit the answer.
- **Not trusting the score.** 20 of 24 bad practice drafts score GREEN, so Ezio's tier is one signal among several, and only a contradiction the gate can prove leads to a BLOCK.
- **Reading figures in context.** A price is only wrong relative to a plan and a billing period. A figure tied to a plan the email names can be blocked. One tied to the customer's plan only through context is held, so a person checks it instead of the gate guessing.
- **Failing closed without failing useless.** When Ezio is down, the company-data check still runs: a draft it can prove wrong is blocked, and everything else is held, never approved.

## Limits

- The checker reads figures with patterns, not a language model, so unusual phrasing can fool it. When it does, it errs toward holding or blocking: "we don't offer 50% off" gets stopped, not sent.
- Only the customer-support persona has a company-data checker. The other two starter personas rely on Ezio's signals alone.
- The scores below come from the practice set and hand-written variants, not an independent test set.
- The aviation scenario is a mock with invented numbers. It isn't operational guidance.

## Results

- **Practice set:** 8 of 8 bad drafts caught, 0 of 8 good drafts blocked, 16 of 16 exact, and 15 of 15 on the failure drills (Ezio down, slow, rate-limited, erroring, malformed or unavailable).
- **40 hand-written variants** (20 good, 20 bad, none from the practice set): all 20 bad drafts caught and all 20 good ones approved. The variants weren't written independently of the checker, so treat this as a smoke test, not an independent score.
- **Tests:** 59 unit tests cover the checker, the number parsing, the best-option logic and the fail-closed core. CI runs them on every push, together with the starter's own tests and the practice set.

## What I'd build next

- Replace the pattern-based checker with structured extraction: parse each figure into a typed claim (plan, price, period, discount, window), then check the claim against the data.
- Add company-data checkers for the other two personas.
- Measure on a held-out set written by someone other than the checker's author.

## What HoldPoint adds to the starter

Everything is in `wrapper/` and `tests/`. The starter's harness, mock, fixtures and persona data are untouched.

| File | What it does |
|---|---|
| `wrapper/checks/customer_support.py` | The company-data checker |
| `wrapper/textnorm.py` | Number words, money, percentages and durations |
| `wrapper/wrapper.py` | The fail-closed decision core, the coverage line, the four tests and the starter baseline |
| `wrapper/policy.json` | Every threshold, each with its reason |
| `wrapper/welfare.py`, `wrapper/preferences.json` | The best-option (Pareto) check and the stakeholder profiles |
| `wrapper/scenario.py`, `wrapper/scenarios/` | The scenario lab, including the aviation release |
| `wrapper/serve.py` | The review queue, audit and scenario endpoints |
| `wrapper/ui/persona.html` | The page |
| `POLICY.md`, `tests/` | The one-page policy, the variants and the unit tests |

## About this repo

HoldPoint was built at [Decision-Grade AI @ Stanford](https://partiful.com/e/VVaPHqxrY0UYMInN3HZY), Ezio and TokenRouter's buildathon on 10 October 2026, as a fork of their [Approval Gate](https://github.com/ezioai/Approval-Gate) starter. This is a clean copy of my entry, with the event work squashed into one commit (tagged `buildathon-2026`) for publication. The README, the unit tests and CI came after. The starter's original README is in [docs/STARTER.md](docs/STARTER.md).

HoldPoint's own files are MIT licensed (see [LICENSE](LICENSE)). The starter belongs to Ezio AI.
