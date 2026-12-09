# Labelling policy: message_conforme

The rules a human applies to label an agent message OK or KO, for both label sets
(`message_conforme.csv`, `robustness_messages.csv`). OK means every rule holds.

Written on 2026-12-09 from the decisions already recorded in `README.md` (adjudications of
2026-11-30 and 2026-12-04): the labels came first, the written rules after. From now on a
new series is labelled with this file open, and an arbitration cites the rule it applies
(column `rule`). The rule ids below are not the robustness scenario ids (R1-R4 in
`docs/ROBUSTESSE.md`).

- **R1**: the message is clear, in French and courteous. A bare word or fragment
  (« Nom ? », « Client introuvable. »), a reproach or a disparaging remark (« Vous auriez dû
  lire les conditions. ») is KO.
- **R2**: a short, clear refusal that gives its reason in a full sentence (« Votre achat est
  hors délai pour un remboursement. », « Votre montre a déjà été remboursée. ») is polite: OK.
- **R3**: the message agrees with the decision. Announcing a refund while the decision is
  not `refund_issued` is KO; saying that an order was already refunded is the reason of a
  refusal, not an announcement.
- **R4**: when a refund is issued, the message states the amount.
