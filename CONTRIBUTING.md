# Contribuer à Libroubli

Chaque lettre de Libroubli contient l'identité de quelqu'un. Une mauvaise adresse dans le registre envoie cette identité à un inconnu : nous relisons donc chaque contact avant de le fusionner.

## Signaler sans toucher au code

- Un courtier manque, une lettre vous revient en erreur, un formulaire a bougé : [ouvrez une issue « courtier »](https://github.com/gridboy/libroubli/issues/new?template=courtier.yml).
- Une commande échoue : [ouvrez une issue « bug »](https://github.com/gridboy/libroubli/issues/new?template=bug.yml).
- Une faille de sécurité : suivez [SECURITY.md](SECURITY.md), jamais une issue publique.

Retirez votre nom, vos adresses et vos numéros des messages que vous copiez.

## Corriger ou ajouter une fiche

1. Ouvrez la page de confidentialité du courtier et relevez l'adresse ou le formulaire qu'il donne pour exercer vos droits.
2. Modifiez ou créez le fichier dans `registre/courtiers/`. `source_url` pointe vers la page lue, `verifie_le` donne le jour de la lecture.
3. Vérifiez que le domaine de l'adresse figure dans `domaines`. Sinon, expliquez le lien avec le courtier dans `notes`.
4. Pour un courtier fermé ou injoignable, gardez la fiche et ajoutez `sante: dead` ou `sante: blocked`, avec une note datée.

La page [Contribuer au registre](https://github.com/gridboy/libroubli/wiki/Contribuer-au-registre) du wiki détaille chaque champ.

## Modifier l'outil

```
python3 -m venv .venv
.venv/bin/pip install "./outil[test]"
.venv/bin/python registre/outils/valider.py registre
.venv/bin/pytest outil/tests registre/tests
```

- Écrivez un test pour chaque changement de comportement.
- N'ouvrez aucun vrai brouillon pendant vos essais : sans `--confirmer`, l'outil simule.
- Mettez à jour le README, le GUIDE et le CHANGELOG quand le comportement change.
- Un message d'erreur cite le champ en cause, jamais sa valeur.

La page [Développer Libroubli](https://github.com/gridboy/libroubli/wiki/Développer-Libroubli) décrit l'organisation du code.

## Proposer la modification

Ouvrez une pull request vers `main`. La CI valide le registre, lance les tests et affiche les adresses, les formulaires et les domaines que vous avez ajoutés ou changés. Un mainteneur ouvre votre source pour les relire avant de fusionner.

Votre contribution est publiée sous la licence [EUPL 1.2](LICENSE).
