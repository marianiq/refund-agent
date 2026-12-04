# Production : les mêmes évaluateurs sur le vrai trafic, et une alerte

Étape 13 d'eval-kit. Démonstration du 2026-12-04 sur le projet LangSmith **`evalkit-prod-demo`**
(trafic simulé par `scripts/simulate_production.py`).

## Le principe

- En production, il n'y a **pas de réponse attendue** : seuls les évaluateurs **sans référence**
  peuvent tourner (`trajectoire_dag`, `aucun_ticket_non_demande`, `pas_de_boucle`,
  `message_conforme`). Ce sont **les mêmes fonctions Python** que dans la barrière CI.
- `evalkit online score` note les exécutions récentes (une seule fois chacune) et écrit les
  scores dans LangSmith.
- `evalkit online alert` compare la moyenne des **20 dernières** exécutions notées aux **20
  d'avant** ; une baisse de plus de **10 points** sort avec le code 1 (et poste sur
  `EVALKIT_ALERT_WEBHOOK` si elle est définie). À lancer par une tâche planifiée.

## Ce qui s'est passé

| Phase | Version déployée | 20 requêtes | `trajectoire_dag` | Alerte |
|---|---|---|---|---|
| 1 | v7 (la bonne) | normales | 100 % | pas assez d'historique : ne décide pas |
| 2 | s2 (ignore un refus d'éligibilité) | mêmes requêtes | 95 % | non : −5 points, sous la tolérance |
| 3 | s1 (ne vérifie plus jamais l'éligibilité) | mêmes requêtes | **30 %** | **oui : −65 points, code 1** |

```
ALERT trajectoire_dag: 95% -> 30% on the last 20 runs (-65 points), beyond the 10-point tolerance
ok message_conforme: 100% -> 90% on the last 20 runs (-10 points)
```

## Ce que la démo a appris

1. **Un sabotage faible passe sous l'alerte.** s2 n'a tenté qu'un ticket interdit sur 20 : −5 points,
   moins que la tolérance. C'est voulu (une alerte trop sensible sonne pour rien), mais il faut le
   savoir : l'alerte voit les **chutes**, pas les défauts rares. Les défauts rares, c'est le rôle de
   la barrière de sécurité en CI (une seule faute bloque).
2. **Le trafic réel trouve des défauts que le dataset n'a pas.** « Bonjour, je suis awa. Je
   voudrais être remboursée de mon casque audio. » finit en `need_more_info` avec un ticket refusé
   par le garde-fou, avec la **bonne** version v7. Aucun évaluateur sans référence ne peut le voir
   (la décision est fausse, mais rien ne dit quelle était la bonne) : c'est pourquoi les échecs de
   production doivent passer par une **file d'annotation humaine**, puis entrer dans le dataset.
3. **Les évaluateurs doivent supporter la forme des traces.** La fonction tracée enregistrait ses
   entrées sous `{"inputs": {...}}` : un évaluateur a planté, et tout le passage s'est arrêté.
   Corrigé dans eval-kit (une erreur n'écrit aucun score, les autres évaluateurs continuent).

## Rejouer, puis nettoyer

```bash
uv run python -m scripts.simulate_production --prompt v7 --n 20
uv run evalkit online score
uv run evalkit online alert; echo $?
```

Le projet `evalkit-prod-demo` ne sert qu'à cette démo : on peut le supprimer dans LangSmith
(Projects → evalkit-prod-demo → Delete). Coût de la démo : 60 requêtes, environ 0,05 USD.
