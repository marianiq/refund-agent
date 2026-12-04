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
uv run evalkit calibrate --evaluator message_conforme --labels data/calibration/robustness_messages.csv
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
