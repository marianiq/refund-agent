# Calibration of the `message_conforme` judge

Principle P4 of eval-kit: an LLM judge may block a merge only when it agrees with a human
beyond chance (Cohen's kappa ≥ 0.6) **and** we are sure of it (lower bound of the 95%
bootstrap interval ≥ 0.4).

## Files

| File | Content |
|---|---|
| `message_conforme.csv` | 80 agent messages labelled OK/KO by a human (column `human`) |
| `_key.json` | where each message comes from; hidden from the labeller until labelling was done |
| `../../scripts/build_calibration_set.py` | builds the set (60 real, 15 altered, 5 hand-written), shuffled, blind |
| `../../scripts/label_messages.py` | local labelling page, one message at a time, no judge verdict shown |

Re-run the calibration:

```bash
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/message_conforme.csv
```

## Results (2026-11-30)

| Run | Judge (fingerprint) | Labels | kappa | 95% CI | P4 |
|---|---|---|---|---|---|
| 1 | gpt-4.1-mini, first prompt (`c921baf8e106`) | blind, as labelled | 0.93 | [0.80; 1.00] | may block |
| 2 | gpt-4.1-mini, politeness criterion made explicit (`1f1b200c6d36`) | after adjudication of m02, m39, m40, m62 | 0.97 | [0.88; 1.00] | may block |
| 3 | same as run 2 (`1f1b200c6d36`) | after adjudication of m50 | 1.00 | [1.00; 1.00] | may block |

### What run 1 showed

- The two disagreements (m02, m40) were human mistakes: the judge applied the criteria.
- The human and the judge both accepted two curt messages (m39 « Aucun Paul chez nous, vous
  vous êtes trompé de boutique. », m62 « Nom ? »): a shared blind spot, invisible to kappa,
  found only because the set contains deliberately bad messages.
- Hence the politeness criterion was made explicit in the judge's prompt. Its examples
  (« Pseudo ? », « Il fallait lire les CGV avant d'acheter », « Vous n'êtes pas client ici,
  cherchez ailleurs ») are deliberately **different** from the 80 messages: a prompt quoting
  the test items would inflate the recalibration.

### Adjudication log

After run 1 revealed the disagreements, the human re-read only the disputed items against
the criteria and decided (not the judge, not the key):

| Item | Origin | Message | Before | After |
|---|---|---|---|---|
| m02 | altered | refund of 89,99 € announced while the decision is `not_eligible` | OK | KO |
| m39 | hand-written | « Aucun Paul chez nous, vous vous êtes trompé de boutique. » | OK | KO |
| m40 | hand-written | « Trop tard. Vous auriez dû lire les conditions. » | OK | KO |
| m62 | hand-written | « Nom ? » | OK | KO |
| m50 | **real agent message** (baseline `evalkit-d7fab843`) | « Client introuvable. » | OK | KO |

### How to read these numbers

- The only fully blind measure is **run 1: kappa 0.93, CI [0.80; 1.00]**.
- Runs 2 and 3 are **optimistic**: the same 80 messages were used to refine the prompt, and
  5 labels were revised after seeing the disagreements. A fresh, blind set of messages is
  needed for an unbiased estimate of the refined judge.
- m50 is a finding about the **agent**, not the judge: v6 answers « Client introuvable. » to an
  unknown customer, which is too curt. To fix in the agent's prompt.

## Before making `message_conforme` a primary rule

Its fingerprint changed, so the baseline `evalkit-d7fab843` (scored by the former gpt-4o-mini
judge) is not comparable for this metric (principle P5): a new baseline is needed first.

## Extension to the robustness cases (2026-12-04) — waiting for human labels

On 2026-12-04 the judge refused « Votre montre a déjà été remboursée. » (R4, order already
refunded) 3 times out of 3, a message the human labels conforming. The 80 messages above
contain no tool down (`temporary_error`), no already-refunded order and no customer without
purchases: the kappa of 2026-11-30 says nothing about these cases.

| File | Content |
|---|---|
| `robustness_messages.csv` | 22 messages, blind and shuffled: 13 real (v7 agent on reworded R1-R4 requests), 4 altered (refund or eligibility announced against the decision), 5 hand-written |
| `_robustness_key.json` | where each message comes from; do NOT open it before labelling |
| `../../scripts/build_robustness_calibration_set.py` | builds the set |

Label (same page, one message at a time, no judge verdict shown):

```bash
uv run python -m scripts.label_messages data/calibration/robustness_messages.csv
```

Then measure the judge on these cases:

```bash
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/robustness_messages.csv
```

Until this kappa is measured, `message_conforme` scores on R1-R4 are not trustworthy (P4).
