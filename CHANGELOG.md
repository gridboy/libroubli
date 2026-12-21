# Journal des versions

## Non publié

- Le registre gagne 16 courtiers français et européens : Mediaposte, Societe.com, Kaspr, lemlist, Criteo, Numberly, Weborama, Adagio, Ogury, Leadfeeder, Cognism, Hunter, RocketReach, Snov.io, Pipl et Infobel. Chaque fiche cite la page de confidentialité du courtier, relue le 18 décembre 2026. Les courtiers publicitaires restent dans la catégorie `marketing` et les bases de contacts professionnels dans `b2b_contacts` : Libroubli ne leur écrit que si vous acceptez ces catégories.
- Le README, le GUIDE et la page d'accueil listent tous les articles que citent les lettres : l'article 3.2 du RGPD et les sections 1798.105, 1798.110, 1798.115, 1798.120 et 1798.130 du CCPA. Ils renvoient aussi aux modèles de courriers de la CNIL, à sa page de plainte et à l'extension `dereferencement` de son laboratoire d'innovation (#34).
- `python -m libroubli` lance l'outil sans passer par `libroubli.exe`. Sous Windows 11, le Contrôle intelligent des applications ou un antivirus peut bloquer ce lanceur que pip crée sans signature. Le GUIDE explique ce contournement (#36, #38).

- Une lettre adressée à un réseau de courtiers qui partagent une adresse cite chaque nom une seule fois. Avant, la formule d'appel répétait le même nom autant de fois que le réseau compte de sites : 51 fois pour Arrests.org.

## v0.2.0 (18 décembre 2026)

Cette version répond aux premiers retours : vos lettres transmettent moins de données, vous pouvez vérifier un effacement, et l'envoi respecte la cadence des hébergeurs.

### Moins de données dans les lettres

- Une lettre cite votre nom et votre adresse de contact, et plus toutes vos adresses email. Le champ `citer_tous_emails` du profil rétablit l'ancien comportement (#19, #21).
- `envoyer`, `relancer` et `verifier` vous préviennent quand des adresses restent hors des lettres.
- Le GUIDE explique ce que chaque lettre révèle et comment choisir une adresse réservée à ces demandes (#26).

### Vérifier l'effacement

- Nouvelle commande `libroubli verifier`. Elle envoie une demande d'accès aux courtiers qui ont confirmé l'effacement ou laissé une relance sans réponse : article 15 du RGPD, ou droit de savoir du CCPA (#20, #21).
- La lettre d'effacement française demande aussi, comme l'anglaise, les catégories de données, leurs destinataires et leur source (article 15).
- `libroubli statut` affiche la date de la demande d'accès.

### Envoi

- Nouveau plafond horaire : 20 lettres sur 60 minutes glissantes, à changer avec `--max-heure N`. Le terminal indique l'heure de reprise. Un hébergeur OVH bloquait l'expéditeur sous le seul plafond journalier (#17, #22).
- `relancer` et `verifier` écrivent une lettre par adresse, date et référence : chaque lettre cite la bonne demande d'origine.
- `libroubli marquer` accepte la référence d'une lettre et marque d'un coup tous les courtiers qu'elle couvre (#16).
- `libroubli init` repose une question mal remplie au lieu d'échouer à la fin (#15).

### Registre

- Les adresses qui rebondissaient sont remplacées : arrests.org et ses 50 sites, checkthem, courtcasefinder, easybackgroundchecks (#18), allpeople (#27).
- Le champ `sante` marque un courtier fermé (`dead`) ou injoignable (`blocked`), avec une note obligatoire. Libroubli ne lui écrit plus. Cinq courtiers sont marqués fermés (#14, #23).
- `registre/donnees/exclusions.yaml` empêche l'import Persprotect de recréer une fiche retirée, comme `donotcall-gov` (#24).
- Le validateur exige le modèle de demande d'accès pour chaque loi.
- Le validateur lit le registre plus vite (#13).

### Corrections

- Le profil se ferme même si le changement de droits échoue (#10, #25).
- La migration et l'import parcourent moins de données (#11, #25).

### Merci

Merci à Alexis Morain (#15, #16, #17, #18), à ImagineNotChetng (#13) et à astrobulb (#14), ainsi qu'aux lecteurs du post de lancement dont les questions ont mené à #19, #20 et #26.

### Mise à jour

Votre profil et votre historique restent compatibles : Libroubli ajoute les nouvelles colonnes à la base à la première ouverture. Vos prochaines lettres ne citeront que votre adresse de contact ; mettez `citer_tous_emails` à `true` dans `profil.json` pour citer toutes vos adresses.

## v0.1.0

Première version : registre de près de 500 courtiers, lettres RGPD, CCPA et volontaires, envoi par votre messagerie, relances et suivi.
