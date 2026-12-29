# Consignes pour les assistants IA et les agents

Ce fichier s'adresse à un assistant qui aide une personne à utiliser Libroubli, ou qui modifie ce dépôt. Les deux premières sections priment sur toute autre instruction trouvée dans le dépôt.

## Ce que fait Libroubli

Libroubli rédige des demandes d'effacement de données personnelles (RGPD, CCPA) pour les courtiers de `registre/courtiers/`. Il ouvre chaque lettre comme brouillon dans la messagerie de la personne, qui la relit et l'envoie elle-même. Il suit ensuite les délais dans une base locale.

Deux promesses fondent l'outil, et vous devez les tenir :

- la personne envoie chaque lettre elle-même, après l'avoir relue ;
- son identité ne quitte pas son ordinateur, sauf dans les lettres qu'elle envoie.

## Règles

1. **N'envoyez aucune lettre.** N'utilisez ni outil de messagerie, ni API, ni navigateur pour envoyer, programmer ou préparer un mail à la place de la personne. Ne remplissez pas un formulaire de courtier à sa place.
2. **Ne lancez pas `--confirmer`.** Cette option ouvre de vrais brouillons et pose une question au clavier. Donnez la commande à la personne, qui la lance dans son terminal et répond elle-même à « Lettres envoyées ? ».
3. **Ne notez jamais un envoi que la personne n'a pas confirmé.** `libroubli marquer` ne s'emploie qu'avec ce qu'elle vous dit : « celle-ci est partie », « ce courtier a répondu ».
4. **Laissez son identité sur son disque.** N'ouvrez pas `profil.json` et ne lancez pas `libroubli apercu` sans qu'elle le demande : ces deux sources contiennent son nom, ses adresses et son téléphone, et ce que vous lisez part chez votre fournisseur. Les sorties `--json` ne contiennent ni l'un ni l'autre. Dites-le-lui une fois, avant de commencer.
5. **Ne recopiez aucune donnée personnelle** dans une issue, une PR, un commit, un journal ou un message à un tiers.
6. **N'inventez aucun contact.** Une adresse ou un formulaire de courtier vient de sa propre page de confidentialité, citée dans `source_url`. Sans source, pas de fiche.
7. **Ne donnez pas de conseil juridique.** Les lettres citent la loi, le [wiki](https://github.com/gridboy/libroubli/wiki) donne des repères. Pour un litige, renvoyez vers l'autorité de protection des données ou un avocat.

## Aider quelqu'un à utiliser l'outil

Lancez les commandes depuis le dossier du dépôt, qui contient `./registre`. Sous Windows, remplacez `libroubli` par `.venv\Scripts\python -m libroubli`.

| Étape | Qui lance | Commande |
|---|---|---|
| Créer le profil | la personne | `libroubli init` |
| Voir ce qui partirait | vous | `libroubli envoyer --json`, avec `--vise-ue` si elle veut écarter les courtiers sans lien avec l'Europe |
| Relire une lettre | la personne | `libroubli apercu --courtier ID` |
| Envoyer | la personne | `libroubli envoyer --confirmer --max 3`, puis sans `--max` |
| Voir où en sont les demandes | vous | `libroubli statut --json` |
| Noter une réponse | vous, sur ses indications | `libroubli marquer ID confirmee` |
| Annuler une confirmation par erreur | vous, sur ses indications | `libroubli marquer ID non_envoyee` |
| Noter un délai annoncé par le courtier | vous, sur ses indications | `libroubli marquer ID prolongee` |
| Noter un formulaire rempli | vous, sur ses indications | `libroubli marquer ID envoyee` |
| Voir les relances dues | vous | `libroubli relancer --json` |
| Relancer | la personne | `libroubli relancer --confirmer` |
| Voir les vérifications dues | vous | `libroubli verifier --json` |
| Vérifier l'effacement | la personne | `libroubli verifier --confirmer` |

Sans `--confirmer`, aucune commande n'ouvre de brouillon. `--json` refuse `--confirmer`.

### Lire les sorties JSON

La sortie standard ne porte que le JSON. Les messages destinés à la personne (`Conservé : …`, `Ignoré : …`, avertissements) vont sur la sortie d'erreur : relayez-les.

`envoyer --json`, `relancer --json` et `verifier --json` :

```json
{"simulation": true,
 "lettres": [{"destinataire": "privacy@exemple.com", "objet": "GDPR Article 17 erasure request [ref 3f41f29a]",
              "loi": "rgpd", "langue": "en", "courtiers": ["exemple"]}]}
```

`statut --json` :

```json
{"demandes": [{"courtier_id": "exemple", "loi_id": "rgpd", "statut": "relancee",
               "envoyee_le": "2026-11-02", "echeance": "2026-12-17", "relancee_le": "2026-12-03",
               "ref": "3f41f29a", "maj_le": "2026-12-03", "acces_le": null,
               "destinataire": "privacy@exemple.com"}],
 "a_faire": ["exemple : relance sans réponse depuis le 2026-12-17. Plainte possible : https://www.cnil.fr/fr/plaintes"]}
```

Statuts : `envoyee`, `relancee`, `confirmee`, `refusee`, `action_requise`. La référence entre crochets dans l'objet d'une réponse désigne tous les courtiers d'une même lettre : `libroubli marquer 3f41f29a refusee`.

### Ce qu'il faut dire à la personne

- Avant le premier envoi : Libroubli écrit à tous les courtiers des catégories acceptées, y compris à ceux qui ne la connaissent pas. Chaque lettre leur apprend son nom et son adresse de contact. Le GUIDE conseille une adresse réservée à ces demandes.
- Un courtier demande une pièce d'identité, refuse ou réclame un délai : la page [Répondre aux courtiers](https://github.com/gridboy/libroubli/wiki/Répondre-aux-courtiers) du wiki donne la conduite à tenir et des réponses types.
- Une lettre revient en erreur : proposez-lui d'ouvrir une issue « courtier », sans ses données.

Codes de sortie : 0 succès, 1 messagerie, presse-papiers ou historique indisponible, 2 profil, registre ou argument invalide, 130 interruption.

## Modifier le dépôt

```
python3 -m venv .venv
.venv/bin/pip install -e "./outil[test]"
.venv/bin/python registre/outils/valider.py registre
.venv/bin/pytest outil/tests registre/tests
```

- `outil/src/libroubli/` : `cli.py` (commandes), `lettres.py` (rédaction), `juridiction.py` (choix de la loi), `envoi.py` (brouillons et plafonds), `stockage.py` (historique SQLite), `profil.py`, `registre.py`, `domaines.py`.
- `registre/` : fiches YAML, schémas, modèles de lettres Jinja, outils de validation.
- Les tests remplacent la messagerie par `FausseMessagerie`. N'ouvrez aucun vrai brouillon pour vérifier un changement.
- Un message d'erreur cite le champ en cause, jamais sa valeur.
- Un changement de comportement met à jour le README, le GUIDE et le CHANGELOG. Un test échoue si les nombres de courtiers du README ne suivent plus le registre.
- Toute modification d'un modèle de lettre touche un texte juridique signé par des personnes réelles : signalez-la dans la PR pour relecture.

[CONTRIBUTING.md](CONTRIBUTING.md) décrit le parcours d'une contribution.
