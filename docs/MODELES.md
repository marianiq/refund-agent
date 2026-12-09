# Changement de modèles (2026-12-09)

OpenAI arrête `gpt-4o-mini-2024-07-18` (l'agent) et `gpt-4.1-mini-2025-04-14` (les juges) le
**14 janvier 2027** (page des dépréciations, lue le 2026-12-09). Les deux ont été remplacés
séparément, pour qu'une note qui bouge n'ait qu'une cause.

| Rôle | Avant | Maintenant | Pourquoi |
|---|---|---|---|
| Juges | `gpt-4.1-mini-2025-04-14` | `gpt-5.4-mini-2026-03-17` | seul petit modèle actuel avec un instantané daté (P5) |
| Agent | `gpt-4o-mini` | `gpt-5.6-luna`, raisonnement coupé, température 0 | le moins cher des modèles mesurés sans faute |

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
- `evaluation/deepeval_eval.py` utilise encore `gpt-4.1` par défaut, arrêté le même jour.
