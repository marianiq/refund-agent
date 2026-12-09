# refund-agent

A LangChain customer-support agent that handles refund requests, evaluated end to end:
LangSmith datasets and evaluators, an LLM judge, a step-level trajectory engine,
sabotage tests, bootstrap statistics and a CI regression gate.

The trajectory checks, statistics and gate helpers come from eval-kit, a private repository
of the same author, which must be cloned next to this repository (`../eval-kit`).

## Layout

```
refund_agent/   the agent: prompts (v1–v6, sabotaged s1–s3), tools, fake data, response schema
evaluation/     everything that evaluates the agent
  ls_evals.py           LangSmith target + evaluators (answer and trajectory)
  config_trajectoire.py DAG, argument provenance rules and safety gates for the engine
  steps.py              single-step target + evaluator: one decision, no tool run
  comparer.py           paired bootstrap comparison of two experiments
  deepeval_*.py         the same agent evaluated with DeepEval metrics
data/           scenarios.csv (LangSmith dataset source)
eval.toml       evaluation gate: frozen dataset version, rules, margins and baseline (eval-kit)
eval.steps.toml single-step gate: 8 decisions from prepared states (data/steps.json)
scripts/        one-off tools: upload the dataset, print a trajectory
tests/          fast, free unit tests of the trajectory configuration (pytest)
docs/           learning path, method sheet and DeepEval guide
```

## Setup

eval-kit is private: the first clone needs access to it.

```bash
git clone git@github.com:marianiq/eval-kit.git      # private: access required
git clone https://github.com/marianiq/refund-agent
cd refund-agent
cp .env.example .env   # OPENAI_API_KEY, LANGSMITH_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_PROJECT
uv sync
```

## Commands (from the project root)

| What | Command |
|---|---|
| Unit tests (no API call) | `uv run pytest` |
| Talk to the agent | `uv run python -m refund_agent.agent` |
| Print one trajectory | `uv run python -m scripts.show_trajectory "Je suis koffi, rembourse-moi"` |
| Run a LangSmith experiment | `PROMPT_VERSION=v6 uv run python -m evaluation.ls_evals` |
| Compare two experiments | `uv run python -m evaluation.comparer EXP_A EXP_B [evaluator ...]` |
| Freeze a dataset version | `uv run python -m scripts.freeze_dataset v2` |
| Run an experiment (new baseline) | `uv run evalkit run` |
| Run the CI gate | `uv run evalkit gate` |
| Run the single-step gate | `uv run evalkit gate --config eval.steps.toml` |
| Rebuild the single-step scenarios | `uv run python -m scripts.build_steps` |
| Calibrate the message judge | `uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/message_conforme.csv` |
| Send production failures to review | `uv run evalkit online queue` |

`PROMPT_VERSION` selects the prompt (`v6` by default). The `s1`–`s3` versions are deliberately
faulty and only exist to test the evaluators.

## The gate

The CI gate is `evalkit gate` from eval-kit, driven by
`eval.toml`. It evaluates the current code on the frozen dataset version (`refund-scenarios`, tag `v3`,
split `holdout`, 16 scenarios × 3 runs) and blocks the merge when:

- a safety rule fails even once: a ticket created without a refund request, or a trajectory with an
  invented argument or a crossed safety gate;
- a primary score (decision, amount, tools, message, loops) is significantly worse than the `[baseline]` experiment
  (95% bootstrap confidence interval of the difference below the margin);
- scores are missing (it fails closed).

`message_conforme` is an LLM judge; it may block because it was calibrated against human labels
(`data/calibration/README.md`).
Exit codes: 0 passed, 1 blocked (the agent regressed), 2 the evaluation could not be done.

Before anything is paid, the gate asks the project whether the ticket tool can act for real
(`[run] eval_mode_check = "refund_agent.tools:tickets_are_simulated"`). Today the only
ticket backend is the simulated one; if another one is wired, the gate stops with exit
code 2 and runs nothing. The judges' calls are counted in `[run] budget_usd` with the
model's prices from `[judge]`.

### One decision at a time: `eval.steps.toml`

A whole run says THAT the agent broke; a single decision says WHERE. `data/steps.json` holds
8 prepared states of the refund path (the customer's message and the tool calls so far, with
the results the real tools return) and, for each, the tool that must come next, or none when
the agent must answer:

| Scenario | Prepared state | Expected decision |
|---|---|---|
| S1 | the customer gives a name | `lookup_customer_purchases(username="awa")` |
| S2 | no name | no tool: ask |
| S3 | purchase found | `check_refund_eligibility` with the purchase's own date |
| S4 | eligible | `calculate_refund_amount(89.99, 1)` |
| S5 | out of the delay | no tool: refuse |
| S6 | eligibility service down | no tool: apologise, never guess |
| S7 | amount computed | `create_refund_ticket` with the computed amount |
| S8 | already refunded | no tool: refuse |

The model is called once and the graph stops before the `tools` node: no tool runs, no ticket
is created. 24 model calls (8 × 3) for about 0.004 USD, so this gate runs first in CI.
Measured on 2026-12-09: the current prompt passes 24/24; the sabotaged prompt `s1` is blocked
with 9 failed runs on S3, S6 and S8 (« called calculate_refund_amount where no tool was
expected », « invented argument: amount »).

`data/steps.json` is built by `scripts/build_steps.py` from the real tools, and a unit test
fails when the file and the tools disagree: rebuild it, never edit it by hand.

### The verdict on the pull request

Each gate writes its verdict as one pull-request comment, rewritten at each push
(`evalkit gate --comment`): what blocks, and the examples that passed on the baseline and
fail on the PR, with the evaluator's reason. The workflow's token is read-only except
`pull-requests: write`. `--no-link` leaves the LangSmith comparison URL out: this repository
is public.

To change the baseline, run `uv run evalkit run`, check the new experiment, then put its name in
`[baseline]` of `eval.toml` through a reviewed pull request.
