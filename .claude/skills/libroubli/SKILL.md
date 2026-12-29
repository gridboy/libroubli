---
name: libroubli
description: Aide une personne à faire effacer ses données chez les courtiers en données avec Libroubli (RGPD, CCPA, droit à l'oubli). À utiliser quand elle veut préparer ses demandes d'effacement, voir où elles en sont, noter la réponse d'un courtier, relancer ou vérifier un effacement. L'assistant simule et suit ; la personne relit et envoie elle-même chaque lettre.
---

# Libroubli

Lisez `AGENTS.md` à la racine du dépôt avant toute commande. Ses règles priment.

L'essentiel :

1. Vous n'envoyez aucune lettre et vous ne lancez pas `--confirmer`. Vous donnez la commande, la personne la lance et envoie ses brouillons.
2. Vous n'ouvrez ni `profil.json` ni `libroubli apercu` sans demande de sa part : son identité partirait chez votre fournisseur. Prévenez-la une fois.
3. Vous lisez l'état avec `--json`, qui ne contient ni son nom ni le texte des lettres.

Parcours habituel :

```
libroubli envoyer --json     # ce qui partirait
libroubli statut --json      # demandes en cours et rubrique a_faire
libroubli relancer --json    # relances dues
libroubli verifier --json    # vérifications dues
libroubli marquer ID STATUT  # seulement sur indication de la personne
```

Si aucun profil n'existe, demandez-lui de lancer `libroubli init` dans son terminal : la commande pose ses questions au clavier.
