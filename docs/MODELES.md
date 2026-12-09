# Changement de modèles (2026-12-09)

OpenAI arrête `gpt-4o-mini-2024-07-18` (l'agent) et `gpt-4.1-mini-2025-04-14` (les juges) le
**14 janvier 2027** (page des dépréciations, lue le 2026-12-09). Les deux ont été remplacés
séparément, pour qu'une note qui bouge n'ait qu'une cause.

| Rôle | Avant | Maintenant | Pourquoi |
|---|---|---|---|
| Juges | `gpt-4.1-mini-2025-04-14` | `gpt-5.4-mini-2026-03-17` | seul petit modèle actuel avec un instantané daté (P5) |
| Agent | `gpt-4o-mini` | `gpt-5.6-luna`, raisonnement coupé, température 0 | le moins cher des modèles mesurés sans faute |
| Juge DeepEval (`evaluation/deepeval_eval.py`) | `gpt-4.1` | `gpt-5.4-mini-2026-03-17`, raisonnement « low » | le moins cher des juges qui notent bien une trajectoire |

## Les juges

Détail et mesures dans `data/calibration/README.md` (runs 7 et 8). En bref : kappa 0,97 et
0,90 avec le prompt inchangé ; le nouveau modèle acceptait des messages en anglais, une
phrase a été ajoutée au prompt ; ce juge est moins stable que l'ancien sur un message limite.

## L'agent : cinq modèles mesurés

Mesure locale du 2026-12-09, même prompt v7, 16 scénarios figés × 3, contrôles par code
(décision, montant, outils, trajectoire, boucles), et 8 décisions isolées × 5. Prix en USD
par million de jetons (entrée / sortie), lus le même jour.

| Modèle | Prix | Exécutions propres | Décisions | Fautes |
|---|---|---|---|---|
| `gpt-4o-mini` (témoin) | 0,15 / 0,60 | 48 / 48 | 40 / 40 | aucune |
| `gpt-6-luna`, raisonnement coupé | 0,10 / 0,50 | 45 / 48 | 40 / 40 | 1 plantage (réponse structurée vide), 2 fois `lookup_customer_purchases` appelé deux fois de suite |
| `gpt-6-luna`, raisonnement « low » (API Responses) | 0,10 / 0,50 | 45 / 48 | 40 / 40 | le même appel en double, 3 fois sur 3 sur « clavier et souris » |
| **`gpt-5.6-luna`**, raisonnement coupé | 0,20 / 1,20 | **144 / 144** (trois passages) | 40 / 40 | aucune |
| `gpt-5.4-mini-2026-03-17` | 0,75 / 4,50 | 48 / 48 | 40 / 40 | aucune ; mais c'est le juge (P6) |
| `gpt-6.1-terra`, raisonnement coupé | 1,00 / 5,00 | 48 / 48 | 40 / 40 | aucune ; écarté pour son prix |

`gpt-6-luna` est le remplaçant indiqué par OpenAI et le moins cher, mais les deux barrières
l'ont bloqué : celle des décisions isolées (1 décision fausse sur 24, code 1) et la barrière
complète (1 exécution plantée sur 48, code 2). L'appel en double est une transition que
`trajectoire_dag` interdit : une règle de sécurité.

## `gpt-5.6-luna` devant les barrières officielles

Contre les baselines de `gpt-4o-mini`, le 2026-12-09 :

| Barrière | Résultat | Expérience |
|---|---|---|
| Décisions isolées (`eval.steps.toml`) | 8 / 8 aux trois répétitions | `evalkit-c6f472b6` |
| Jeu complet (`eval.toml`) | 16 / 16 sur chaque évaluateur, `message_conforme` compris | `evalkit-e3338642` |

Mesuré par la barrière complète : le coût par exécution baisse de 47 % (0,00049 → 0,00026
USD), malgré un prix au jeton plus haut (LangSmith compte les jetons relus en cache, moins
chers sur ce modèle). La latence monte de 5,3 s à 6,8 s par exécution (+29 %), et l'agent
consomme 6 % de jetons en plus.

## Le juge des métriques DeepEval

`gpt-4.1` s'arrête lui aussi le 14 janvier 2027. Le guide disait déjà qu'un juge trop faible
trompe sur une trajectoire (`gpt-4o-mini` : efficacité 0,25, contre 0,94 avec `gpt-4.1`). La
même métrique, `step_efficiency`, a servi d'épreuve le 2026-12-09 (8 scénarios, agent
`gpt-5.6-luna`) :

| Juge | Step efficiency | Coût de cette métrique |
|---|---|---|
| `gpt-5.4-mini-2026-03-17`, sans raisonnement | **0,47** (6 échecs sur 8) | 0,20 $ |
| `gpt-5.4-mini-2026-03-17`, raisonnement « low » | 0,97 | 0,20 $ |
| `gpt-5.4-mini-2026-03-17`, raisonnement « medium » | 0,97 | 0,45 $ |
| `gpt-6.1-terra`, raisonnement coupé | 0,97 | 0,46 $ |

Sans raisonnement, le petit modèle reproche à l'agent ce qui est normal (un appel de modèle
par outil, « des définitions d'outils chargées et non utilisées ») : c'est la même faiblesse
que `gpt-4o-mini`. Avec le raisonnement « low », le même modèle daté note comme les plus gros,
au même prix. C'est le nouveau défaut ; `JUDGE_MODEL` et `JUDGE_REASONING_EFFORT` le changent.

Les sept métriques avec ce juge (prompt v7, agent `gpt-5.6-luna`), à côté de celles du guide
(prompt v3, agent `gpt-4o-mini`, juge `gpt-4.1`, 2026-11-02). L'agent, le prompt et le juge ont
changé tous les trois : les deux colonnes ne se comparent pas ligne à ligne.

| Métrique | Guide, 2026-11-02 | 2026-12-09 |
|---|---|---|
| Task completion | 0,99 | 0,99 |
| Step efficiency | 0,88 | 0,97 |
| Plan quality | 0,25 | 0,34 |
| Plan adherence | 0,88 | 0,84 |
| Tool correctness | 0,92 | 0,98 |
| Argument correctness | 0,88 | 1,00 |
| Answer correctness | 0,94 | 0,94 |

Un passage complet coûte environ 0,85 $ de juge (0,83 $ pour les quatre métriques de
trajectoire, 0,02 $ pour les autres), contre environ 1,85 $ avec `gpt-4.1`.

Ce que ce juge rate encore, lu dans ses raisons :

- **Plan adherence, scénario 6** : il affirme que l'agent a appelé les quatre outils alors
  qu'il n'en a appelé aucun.
- **Answer correctness, scénario 3** : il pénalise le ticket créé, parce que la réponse
  attendue de ce scénario ne dit pas « un ticket est créé » (celle du scénario 1 le dit).
  `gpt-6.1-terra` fait la même lecture, `gpt-4.1` non : c'est la réponse attendue qui est
  ambiguë, pas l'agent qui se trompe.
- **Sans raisonnement, ce juge est instable** : sur deux passages, answer correctness a noté
  le scénario 1 à 0,20 puis l'a accepté.
- **Argument correctness, scénario 8** échouait avec `gpt-4.1` comme avec `gpt-5.4-mini` sans
  raisonnement : le juge note le résultat de la recherche (« pas de tablette »), pas les
  arguments. Avec le raisonnement « low », il passe.

Une seule exécution par réglage : ces chiffres disent quel juge est utilisable, pas un taux.

## Ce qu'il faut savoir sur ces modèles

- Ils raisonnent par défaut. Avec le raisonnement, ils refusent la température 0, et les
  outils ne passent que par l'API Responses. `AGENT_REASONING_EFFORT=none` (défaut) coupe
  le raisonnement ; une autre valeur passe par l'API Responses, sans température 0.
- Ils n'ont pas d'instantané daté : OpenAI peut changer le modèle derrière le nom. Pour
  l'agent, la barrière le verrait ; pour un juge, P5 le refuse.
- `gpt-5.6-luna` est la génération d'avant `gpt-6-luna` : aucun arrêt n'est annoncé au
  2026-12-09, mais il viendra sans doute avant celui de `gpt-6-luna`.
- `AGENT_MODEL=gpt-4o-mini AGENT_REASONING_EFFORT=` relance l'ancien modèle jusqu'à son arrêt.

## Pas fait

- Les baselines restent celles de `gpt-4o-mini` : la barrière compare donc le nouvel agent à
  l'ancien. Les passer sur une exécution de `gpt-5.6-luna` (`evalkit baseline promote`)
  rendra les comparaisons de coût et de latence justes.
- Rendre `gpt-6-luna` utilisable (consigne contre l'appel en double, relance sur réponse
  vide), à régler hors du jeu figé (P8) : il coûterait encore moins.
- La réponse attendue du scénario 3 de `evaluation/deepeval_scenarios.py` ne dit pas qu'un
  ticket est créé : la préciser éviterait un faux échec d'answer correctness.
