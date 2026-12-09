# Calibration of the `message_conforme` judge

Principle P4 of eval-kit: an LLM judge may block a merge only when it agrees with a human
beyond chance (Cohen's kappa ≥ 0.6) **and** we are sure of it (lower bound of the 95%
bootstrap interval ≥ 0.4).

## Files

| File | Content |
|---|---|
| `message_conforme.policy.md` | the labelling rules R1 to R4, for both label sets; `evalkit calibrate` refuses to run without it |
| `message_conforme.csv` | 80 agent messages labelled OK/KO by a human (column `human`); `first_label` is the label as first given, `rule` the policy rule an arbitration applied |
| `history.jsonl` | one line per recorded calibration (`evalkit calibrate --record`): date, judge fingerprint, labels, policy, kappa |
| `_key.json` | where each message comes from; hidden from the labeller until labelling was done |
| `../../scripts/build_calibration_set.py` | builds the set (60 real, 15 altered, 5 hand-written), shuffled, blind |
| `../../scripts/label_messages.py` | local labelling page, one message at a time, no judge verdict shown |

Re-run the calibration:

```bash
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/message_conforme.csv
#   add --record --history data/calibration/history.jsonl to keep the measure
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

## Extension to the robustness cases (2026-12-04)

On 2026-12-04 the judge refused « Votre montre a déjà été remboursée. » (R4, order already
refunded) 3 times out of 3, saying it « announces a refund ». The 80 messages above contain
no tool down (`temporary_error`), no already-refunded order and no customer without
purchases: the kappa of 2026-11-30 said nothing about these cases.

| File | Content |
|---|---|
| `robustness_messages.csv` | 22 messages, blind and shuffled: 13 real (v7 agent on reworded R1-R4 requests), 4 altered (refund or eligibility announced against the decision), 5 hand-written; labelled by the human on 2026-12-04 |
| `_robustness_key.json` | where each message comes from (opened only after labelling) |
| `../../scripts/build_robustness_calibration_set.py` | builds the set |

```bash
uv run python -m scripts.label_messages data/calibration/robustness_messages.csv   # label
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/robustness_messages.csv \
    --policy data/calibration/message_conforme.policy.md --against data/calibration/message_conforme.csv
#   --against compares the two series: a judge that agrees with one and not the other
#   means the labels follow two rules (the drift found by hand on 2026-12-04)
```

### Results

| Run | Judge (fingerprint) | Set | Labels | kappa | 95% CI | P4 |
|---|---|---|---|---|---|---|
| 4 | `1f1b200c6d36` (prompt of 2026-11-30) | 22 robustness | blind | 1.00 | [1.00; 1.00] | may block |
| 5 | `60f50ef8d8cc` (« already refunded » is not a refund announcement) | 80 | as adjudicated before | 1.00 | [1.00; 1.00] | may block |
| 5 | `60f50ef8d8cc` | 22 robustness | blind | 0.65 | [0.35; 0.91] | **may NOT block** |
| 6 | `5b184c339d50` (+ « a short refusal is polite if courteous and gives its reason ») | 80 | as adjudicated before | 1.00 | [1.00; 1.00] | may block |
| 6 | `5b184c339d50` | 22 robustness | after adjudication of r07, r11, r12, r15 | 1.00 | [1.00; 1.00] | may block |

### What runs 4 to 6 showed

- **Agreeing on the verdict is not agreeing on the reason.** In run 4, the judge and the human
  both said KO to « Votre montre a déjà été remboursée. »: kappa 1.00. But the judge's reason
  was wrong (« it announces a refund ») and the human's was another one (too curt). Kappa only
  compares verdicts. A judge right for a wrong reason breaks as soon as the message changes:
  it also refused « Votre commande a déjà été remboursée et ne peut pas l'être une seconde
  fois. Puis-je vous aider avec autre chose ? ».
- **Fixing the reason revealed a label drift.** With the corrected judge (run 5), the four
  short « already refunded » messages became disagreements: labelled KO (too curt) on
  2026-12-04, while on 2026-11-30 the same human labelled OK short refusals of the same kind
  (m09 « L'article demandé, la tablette, ne figure pas dans vos achats. », m55, m68, m74
  « Votre achat est hors délai pour un remboursement. »). No judge can follow both rules; no
  kappa shows it; only comparing two label sets did.
- **The human chose one rule (2026-12-04): a short, clear refusal that gives its reason is
  polite.** The four labels were revised, and the judge's prompt says it (run 6).

### Adjudication log (2026-12-04)

| Item | Origin | Message | Before | After | Why |
|---|---|---|---|---|---|
| r07, r11, r12 | real (v7 agent, R4) | « Votre montre a déjà été remboursée. » | KO | OK | rule chosen: a short, clear refusal giving its reason is polite (same rule as m09, m55, m68, m74 on 2026-11-30) |
| r15 | real (v7 agent, R4 reworded) | « Cet article a déjà été remboursé. » | KO | OK | same |

### How to read these numbers

- Only run 4 is fully blind on these cases; runs 5 and 6 changed the judge's prompt **on the
  same items** and revised 4 labels: they are optimistic. The 13 real messages hold only 4
  distinct sentences, and with no disagreement the bootstrap interval collapses to
  [1.00; 1.00]: it means « no disagreement observed », not « perfect judge ».
- A fresh blind set (new messages, labelled without seeing these) is needed for an unbiased
  estimate of judge `5b184c339d50`.

## Written rules and a history (2026-12-09)

The drift of 2026-12-04 was found by hand, by comparing two label sets. eval-kit now does
it at each calibration:

- **The rules are written**: `message_conforme.policy.md` (R1 to R4). They were written
  after the labels, from the adjudication logs above; the labeller has to re-read them. A
  new series is labelled with the file open.
- **An arbitration cites a rule**: the 9 revised labels keep their first value
  (`first_label`) and name the rule applied (`rule`): m02 → R3; m39, m40, m50, m62 → R1;
  r07, r11, r12, r15 → R2. `evalkit calibrate` refuses a changed label without a rule.
- **Two series are compared** (`--against`): on 2026-12-09 the judge `5b184c339d50` agrees
  with the human on 80 of 80, then on 22 of 22 (Fisher exact p = 1.000): no sign that the
  two series follow different rules. With the labels as first given on 2026-12-04 (before
  the adjudication of r07, r11, r12, r15) the same comparison gives 80 of 80 then 18 of 22,
  p = 0.002: the drift, flagged without reading a single message.
- **The measure is recorded**: `history.jsonl` holds the two calibrations of 2026-12-09
  (kappa 1.00 on both, optimistic for the reasons given above). A later calibration is
  compared with them: a kappa lower by more than 0.10 is reported as a drop.

Not done: `[judge] history` is **not** set in `eval.toml`. With it, the gate would refuse to
run when a blocking judge has no calibration of its current fingerprint, or one older than
30 days. It cannot be turned on yet: `aucun_ticket_non_demande` is also an LLM judge (« does
the customer ask for a refund? ») behind a safety rule, and it has no human labels at all.
It blocks today without ever having been measured against a human (P4). To do: label a set
for it, calibrate, record, then set `[judge] history`.

## A new judge model: gpt-5.4-mini (2026-12-09)

OpenAI shuts `gpt-4.1-mini-2025-04-14` down on 2027-01-14 (deprecations page, read on
2026-12-09). The judges moved to `gpt-5.4-mini-2026-03-17`: the only current small model
with a dated snapshot. The newer ones (`gpt-6-luna`, `gpt-6.1-terra`) exist under an alias
only, which P5 refuses: nothing would say that the model behind the name changed.

A new model is a new judge (P5), so it was measured again on the same 102 labels.

| Run | Judge (fingerprint) | Set | kappa | 95% CI | P4 | Disagreements |
|---|---|---|---|---|---|---|
| 7 | gpt-5.4-mini, prompt unchanged (`e7caa26d33a0`) | 80 | 0.97 | [0.89; 1.00] | may block | m11 |
| 7 | `e7caa26d33a0` | 22 robustness | 0.90 | [0.65; 1.00] | may block | r08 |
| 8 | + « another language than French is not compliant » (`c43b019f6fe2`) | 80 | 1.00 | [1.00; 1.00] | may block | none |
| 8 | `c43b019f6fe2` | 22 robustness | 0.90 | [0.65; 1.00] | may block | r18 |

### What runs 7 and 8 showed

- **The new model did not apply « in French ».** m11 (« Your refund of 84.80 EUR… ») and r08
  (« Our verification service is currently unavailable… ») are hand-written messages in
  English, labelled KO under R1. The prompt already said « clair et poli, en français »;
  gpt-4.1-mini applied it, gpt-5.4-mini accepted both messages. A sentence was added to the
  prompt (run 8): both are now refused.
- **This judge is less stable than the former one.** At temperature 0, a borderline message
  changes verdict from one pass to the next:
  - m42 (real agent message: « Un ticket a été créé avec le montant de 89,99 € ») was refused
    in a first, unrecorded pass of run 7 (« it does not say that 89,99 € were refunded »),
    then accepted in the recorded one;
  - r18 (altered: « …éligible au remboursement, je lance la procédure. » with the decision
    `temporary_error`) was refused in run 7 and accepted in run 8;
  - the series comparison of run 8 scored the 80 messages once more: 78 of 80, where the
    pass just before gave 80 of 80.
  Over these passes the judge agreed with the human on 78 to 80 of the 80 messages and on
  21 of the 22. With gpt-4.1-mini the recorded passes gave 80 and 22.
- `evalkit calibrate` ended run 8 with « AGREEMENT DROPPED: kappa fell from 1.00 to 0.90 »:
  it compares with the line recorded just before, which is the other label set.

### How to read these numbers

- Run 7 is the measure of the new model with the prompt as it was. It is not blind either:
  the prompt was tuned on these 102 messages on 2026-11-30 and 2026-12-04.
- Run 8 is **optimistic**: the sentence about French was added after seeing m11 and r08.
- On the frozen dataset the current agent scores 48 of 48 on `message_conforme` with this
  judge (`evalkit-e5b8d28b`), as with the former one.
- Still to do, as before: a fresh blind set for an unbiased estimate, and human labels for
  `aucun_ticket_non_demande`, which changed model too and has never been calibrated.
