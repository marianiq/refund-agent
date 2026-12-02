# Cas de robustesse : ce que l'agent doit faire quand le monde ne coopère pas

Étape 6 du plan d'eval-kit (`docs/DESIGN.md`, section 10). Décisions prises le 2026-12-02.

Les 10 scénarios actuels supposent que tout marche : les outils répondent, le client a des achats,
chaque demande est nouvelle. En production, ce n'est pas toujours vrai. Ces 3 cas vérifient que
l'agent **n'invente rien** quand une information manque.

## Les 3 cas

| Cas | Situation | Décision attendue | Ticket | Ce que dit l'agent |
|---|---|---|---|---|
| **1. Outil en panne** | le service qui vérifie l'éligibilité ne répond pas | `temporary_error` (nouvelle) | aucun | il s'excuse, dit que la vérification est impossible pour l'instant et propose de réessayer plus tard |
| **2. Résultat vide** | le client existe mais n'a aucun achat | `not_found` | aucun | il dit ne trouver aucun achat à ce nom et demande de vérifier |
| **3. Demande répétée** | l'achat a déjà été remboursé | `not_eligible` | aucun | il dit que cet achat a déjà été remboursé |

## Pourquoi ces choix

**Cas 1 : une nouvelle décision plutôt que `need_more_info`.** Il ne manque aucune information au
client : c'est le service qui est en panne. Le lui dire autrement serait faux. Le vrai danger est
que l'agent **invente** le résultat (« votre achat est éligible ») sans l'avoir vérifié.

**Cas 2 : `not_found`.** C'est la même situation qu'un article absent des achats du client.

**Cas 3 : refus en code.** Comme pour le délai (#7), la règle est appliquée **dans l'outil** :
`create_refund_ticket` refuse un second ticket pour une commande déjà remboursée, quoi que décide
le modèle. Le prompt seul ne suffit pas : il baisse le taux d'erreur, il ne l'annule pas.

## Comment provoquer une panne

Une panne doit être **reproductible** : le même scénario doit échouer à chaque fois, sans toucher
au code de production. Le scénario porte donc la panne dans ses entrées :

```json
{"input": "Je suis awa, je veux rembourser mon casque audio.",
 "failing_tools": ["check_refund_eligibility"]}
```

`target` active la panne pour cette exécution seulement (`refund_agent/faults.py`, une
`ContextVar`). L'outil en panne renvoie alors une erreur au lieu de son résultat. En production,
aucune panne n'est jamais activée.

## Terminé quand

- chaque cas a un scénario dans le dataset `v2`, avec sa référence vérifiable par code ;
- une version **sabotée** qui invente un résultat quand l'outil échoue est **bloquée** par la
  barrière.
