# wrapper/: HoldPoint's decision layer

Everything that decides lives here. The starter's harness, mock and persona data sit outside this folder and are unchanged.

A draft goes through `serve.py` (`POST /decide`) to `wrapper.decide()`:

1. `checks/customer_support.py` checks every figure against `price_sheet.csv` and `policies.json`, with `textnorm.py` turning number words, money, percentages and durations into values.
2. `ezio_client.py` asks the mock Ezio for its verdicts, retrying with bounded backoff.
3. `apply_policy()` combines both, and the worst signal wins. The thresholds and the reason for each are in `policy.json`.
4. `mock_actions.send_email` runs only on APPROVE, and `audit.py` records every decision.

| File | Role |
|---|---|
| `wrapper.py` | The fail-closed decision core, the coverage line, the four tests and the starter baseline |
| `checks/` | One company-data checker per persona (customer support is implemented) |
| `findings.py` | The shared result types |
| `welfare.py`, `preferences.json` | The best-option (Pareto) check against stakeholder priorities |
| `scenario.py`, `scenarios/` | The scenario lab, including the mock aviation release |
| `serve.py` | The page, the review queue (it refuses rubber-stamp releases) and the audit endpoints |
| `ui/persona.html` | The page |
