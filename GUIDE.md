# Guide d'utilisation de Libroubli

Ce guide vous accompagne de l'installation à la dernière relance. Comptez 15 minutes pour installer l'outil et créer votre profil, puis quelques minutes par jour pendant les envois.

Les exemples utilisent une personne fictive, Élodie Exemple, qui habite en France.

## Sommaire

1. [Avant de commencer](#1-avant-de-commencer)
2. [Installer Libroubli](#2-installer-libroubli)
3. [Créer votre profil](#3-créer-votre-profil)
4. [Compléter votre profil](#4-compléter-votre-profil)
5. [Relire une lettre](#5-relire-une-lettre)
6. [Envoyer vos demandes](#6-envoyer-vos-demandes)
7. [Traiter les courtiers à formulaire](#7-traiter-les-courtiers-à-formulaire)
8. [Suivre les réponses](#8-suivre-les-réponses)
9. [Relancer les courtiers silencieux](#9-relancer-les-courtiers-silencieux)
10. [Vérifier l'effacement](#10-vérifier-leffacement)
11. [Vos données sur votre disque](#11-vos-données-sur-votre-disque)
12. [En cas de problème](#12-en-cas-de-problème)
13. [Les modèles de la CNIL](#13-les-modèles-de-la-cnil)
14. [Utiliser Libroubli avec un assistant IA](#14-utiliser-libroubli-avec-un-assistant-ia)

## 1. Avant de commencer

Il vous faut :

- **Python 3.11 ou plus récent.** Tapez `python3 --version` dans un terminal pour vérifier.
- **Git**, pour télécharger le projet.
- **Une messagerie par défaut configurée sur votre ordinateur** : Mail sur macOS, Outlook ou Thunderbird sur Windows et Linux. Libroubli ouvre ses brouillons dans cette messagerie. Si vous lisez vos mails uniquement dans un navigateur (Gmail, Outlook.com), associez les liens `mailto:` à ce site dans les réglages du navigateur.
- **Un outil de presse-papiers**, pour les lettres trop longues pour un lien : `pbcopy` (fourni avec macOS), `clip` (fourni avec Windows), `wl-copy` ou `xclip` (à installer sous Linux).

Libroubli fonctionne si vous résidez dans l'Union européenne, en Islande, au Liechtenstein, en Norvège, au Royaume-Uni, en Suisse ou aux États-Unis.

## 2. Installer Libroubli

Sur macOS et Linux :

```
git clone https://github.com/gridboy/libroubli.git
cd libroubli
python3 -m venv .venv
.venv/bin/pip install ./outil
```

Sur Windows, dans PowerShell :

```
git clone https://github.com/gridboy/libroubli.git
cd libroubli
py -m venv .venv
.venv\Scripts\pip install .\outil
```

Lancez ensuite toutes les commandes **depuis le dossier `libroubli`** : l'outil y trouve le registre des courtiers (`./registre`). Pour lancer Libroubli depuis un autre dossier, indiquez le chemin du registre avec `--registre` ou la variable `LIBROUBLI_REGISTRE`.

Pour taper `libroubli` au lieu de `.venv/bin/libroubli`, activez l'environnement une fois par session de terminal :

```
source .venv/bin/activate        # macOS et Linux
.venv\Scripts\Activate.ps1       # Windows
```

La suite du guide suppose l'environnement activé.

Sous Windows 11, le Contrôle intelligent des applications (Smart App Control) ou un antivirus peut bloquer `libroubli.exe`, avec le message « bloquée par la stratégie Device Guard » ou « Accès refusé ». pip crée ce petit lanceur sur votre ordinateur au moment de l'installation : il n'a ni signature ni réputation, et aucune version signée ne peut le remplacer. Lancez alors Libroubli par Python : l'installateur de python.org et le Microsoft Store fournissent un `python.exe` signé, que Windows laisse démarrer.

```
.venv\Scripts\python -m libroubli init
```

Remplacez `libroubli` par `.venv\Scripts\python -m libroubli` dans toutes les commandes du guide. Ne désactivez pas le Contrôle intelligent des applications : sur beaucoup d'ordinateurs, Windows ne le réactive qu'après une réinitialisation du système.

### Mettre à jour

Le registre change souvent : des courtiers ferment ou changent d'adresse. Avant une série d'envois, depuis le dossier `libroubli` :

```
git pull
.venv/bin/pip install ./outil           # macOS et Linux
.venv\Scripts\pip install .\outil       # Windows
```

Votre profil et votre historique se trouvent hors de ce dossier : la mise à jour n'y touche pas.

## 3. Créer votre profil

```
libroubli init
```

Libroubli vous pose sept questions.

| Question | Ce qu'il faut répondre |
|---|---|
| `Prénom :` et `Nom :` | Votre état civil, tel qu'un courtier peut l'avoir enregistré. |
| `Adresses email (séparées par des virgules) :` | Vos adresses, y compris les anciennes et celles du travail. Les lettres ne les citent pas toutes : voir l'étape 4. |
| `Email d'envoi et de réponse [...] :` | L'adresse email depuis laquelle vous enverrez les lettres et où le courtier répondra, pas votre adresse postale. Appuyez sur Entrée pour garder la première adresse. Elle doit figurer dans la liste précédente. |
| `Pays de résidence (code ISO, ex. FR) :` | Le code à deux lettres de votre pays : `FR`, `BE`, `CH`, `GB`, `US`… Ce code décide de la loi citée dans les lettres. |
| `État (2 lettres) :` | Seulement si vous avez répondu `US` : votre État, par exemple `CA` pour la Californie. Si vous y résidez, la plateforme publique [DROP](https://privacy.ca.gov/drop/) transmet une seule demande à tous les courtiers enregistrés dans l'État : utilisez-la en plus de Libroubli. |
| `Contacter sans détection les courtiers de la catégorie ... ? [o/N]` | Une question par catégorie, voir ci-dessous. |

Libroubli vous repose aussitôt une question mal remplie (nom vide, email mal formé ou absent de la liste, code pays inconnu) et garde vos réponses précédentes.

**Les catégories.** Libroubli ne vérifie pas encore si un courtier détient vos données. Il vous demande donc votre accord pour écrire à toute une catégorie à l'aveugle :

- `people_search` (496 courtiers) : les sites de recherche de personnes, qui affichent nom, adresse, téléphone et proches. C'est la catégorie la plus utile.
- `b2b_contacts` (14 courtiers) : les bases de contacts professionnels vendues aux commerciaux.
- `marketing` (20 courtiers) : les courtiers en données marketing.

Répondez `o` pour accepter, ou appuyez sur Entrée pour refuser. Sans aucune catégorie acceptée, Libroubli ne prépare aucune lettre.

![Session libroubli init](docs/captures/init.svg)

Libroubli écrit votre profil dans `~/.local/share/libroubli/profil.json`. Sous macOS et Linux, seul votre compte peut le lire (droits 0600). Sous Windows, ces droits n'existent pas : le fichier a la protection de votre dossier utilisateur, que les autres comptes sans droits d'administrateur ne lisent pas.

Pour recommencer depuis le début : `libroubli init --force`. Cette commande écrase le profil existant, mais garde l'historique de vos demandes.

## 4. Compléter votre profil

`init` ne pose que les questions indispensables. Certains courtiers demandent davantage d'informations pour retrouver vos fiches. Ajoutez-les en modifiant `profil.json` avec un éditeur de texte :

```json
{
  "prenom": "Élodie",
  "nom": "Exemple",
  "emails": ["elodie@example.org", "e.exemple@example.net"],
  "pays_residence": "FR",
  "etat_residence": null,
  "alias": ["Élodie Martin"],
  "telephones": ["+33 6 12 34 56 78"],
  "adresses": ["12 rue des Lilas, 69003 Lyon"],
  "ville": "Lyon",
  "conserver_domaines": ["monentreprise.fr"],
  "consentement_categories": ["people_search"],
  "email_contact": "elodie@example.org",
  "citer_tous_emails": false,
  "pages": {"radaris": ["https://radaris.com/p/Elodie/Exemple/"]}
}
```

| Champ | Usage |
|---|---|
| `alias` | Vos autres noms : nom de naissance, nom d'usage, surnom. |
| `telephones` | Vos numéros, anciens compris. |
| `adresses` | Vos adresses postales, anciennes comprises. |
| `ville` | Votre ville actuelle. |
| `conserver_domaines` | Les sites qui ne doivent **jamais** recevoir de demande. |
| `consentement_categories` | Les catégories acceptées à la question précédente. Ajoutez ou retirez-en ici. |
| `citer_tous_emails` | `false` par défaut : les lettres ne citent que `email_contact`. Mettez `true` pour citer toutes vos adresses. |
| `pages` | Les pages qui vous affichent, rangées par identifiant de courtier. Seule la lettre adressée à ce courtier les cite. |

**Notez les pages qui vous affichent.** Un site de recherche de personnes classe ses fiches par nom et par ville : avec votre nom et une adresse email qu'il n'a jamais vue, il peut répondre qu'il ne vous trouve pas. Si vous avez trouvé votre fiche sur son site, copiez son adresse dans `pages`. La lettre la cite sous « Pages me concernant », et le courtier sait quelle fiche effacer.

Une lettre ne contient votre téléphone, votre adresse, votre ville ou vos alias que si le courtier les exige pour vous identifier. Les autres lettres s'en tiennent à votre nom et à votre adresse de contact. Si votre profil ne contient pas une donnée exigée, le terminal nomme le courtier et le champ à remplir.

**Ce que chaque lettre révèle.** Libroubli ne sait pas encore quels courtiers détiennent vos données. Il écrit donc aussi à des courtiers qui ne vous connaissent pas, et chaque lettre leur apprend votre nom et votre adresse de contact. Le RGPD leur interdit d'utiliser ces informations à une autre fin que votre demande, et la lettre le rappelle. Pour limiter le risque :

- créez une adresse email réservée à ces demandes et choisissez-la comme adresse de contact. Vous pourrez l'abandonner une fois les démarches finies ;
- laissez `citer_tous_emails` à `false`. Passez-le à `true` seulement si un courtier ne retrouve pas une fiche liée à une autre adresse : il découvrira alors toutes vos adresses.

**Quelle adresse réservée choisir.** Libroubli ouvre des brouillons que vous envoyez vous-même : l'adresse doit pouvoir *écrire* un premier message, garder la même adresse pour chaque courtier et recevoir les réponses pendant plusieurs mois, relances comprises.

| Solution | Convient ? |
|---|---|
| Un second compte chez votre fournisseur habituel, ou chez un autre | Oui. C'est la solution la plus simple. |
| Une adresse de votre propre domaine, si votre hébergeur permet d'écrire depuis elle | Oui. |
| Une adresse jetable (quelques heures ou quelques jours) | Non : elle expire avant la réponse du courtier, qui a un mois, voire 45 jours. |
| Firefox Relay | Non : un masque ne peut que répondre, pas écrire le premier message. |
| iCloud « Masquer mon adresse e-mail » | Non : Mail crée une adresse différente pour chaque destinataire, alors que la lettre demande de répondre à votre adresse de contact. |
| SimpleLogin ou les alias de Proton Pass | Possible avec un abonnement payant, mais il faut créer un contact par courtier : peu pratique pour 160 lettres. |

Pourquoi ne pas hacher l'email ou le téléphone dans la lettre ? Pour vérifier un hash, le courtier doit pouvoir refaire le calcul, et il retrouve alors un numéro de téléphone en quelques secondes. Le RGPD considère d'ailleurs une donnée hachée comme une donnée personnelle pseudonymisée (considérant 26). Enfin, un courtier peut refuser une demande qu'il ne peut pas relier à une personne (articles 11.2 et 12.2).

**Les sites à conserver.** Libroubli n'écrit jamais à LinkedIn, GitHub, Wikipédia, Wikidata, Google et YouTube. Ajoutez dans `conserver_domaines` les autres sites où vous tenez à rester visible : le site de votre entreprise, un annuaire professionnel, votre ordre professionnel. Écrivez le domaine seul, par exemple `societe.com` : Libroubli retire de lui-même `https://`, `www.` et le chemin.

Libroubli vérifie le profil à chaque commande. Un champ mal écrit produit un message comme `Profil invalide : champ emails : au moins une adresse requise`.

## 5. Relire une lettre

Avant tout envoi, lisez une lettre pour savoir ce que les courtiers recevront :

```
libroubli apercu --courtier apollo
```

Chaque courtier porte un identifiant : le nom de son fichier dans `registre/courtiers/`, sans `.yaml`. Pour en trouver un : `ls registre/courtiers | grep apollo`.

La lettre :

- cite les articles de loi qui s'appliquent à vous : articles 17, 21, 15, 19 et 12.3 du RGPD pour une résidente européenne, plus l'article 3.2 quand le courtier est installé hors de l'Union européenne et de l'EEE ; sections 1798.105, 1798.120 et 1798.130 du Code civil de Californie pour une demande CCPA ;
- exige l'effacement de vos données et s'oppose à leur revente ;
- liste les informations qui permettent au courtier de vous retrouver ;
- porte une référence unique entre crochets dans l'objet, par exemple `[ref 698dde23]`.

Si vous résidez dans l'Union européenne ou l'EEE, Libroubli écrit en français aux courtiers installés en France, en Belgique, en Suisse et au Luxembourg, et en anglais aux autres. Si vous résidez au Royaume-Uni, en Suisse ou aux États-Unis, toutes vos lettres sont en anglais.

`libroubli apercu --categorie people_search` affiche les lettres de toute une catégorie, soit plusieurs centaines. Réservez cette commande à une recherche, par exemple `libroubli apercu --categorie people_search | grep formulaire`.

`apercu` n'envoie rien et n'enregistre rien.

## 6. Envoyer vos demandes

### Simuler d'abord

```
libroubli envoyer
```

Sans option, la commande liste les lettres prévues et n'ouvre rien. Chaque ligne donne le destinataire, l'objet et les courtiers concernés. Un même destinataire reçoit une seule lettre pour tous ses sites : les 50 sites d'arrests.org reçoivent une lettre commune.

### Envoyer pour de bon

```
libroubli envoyer --confirmer
```

Libroubli procède ainsi :

1. Il ouvre jusqu'à **10 brouillons** dans votre messagerie, déjà adressés et remplis.
2. Vous relisez chaque brouillon, puis vous cliquez sur Envoyer.
3. Le terminal affiche la liste numérotée du lot et demande lesquels sont partis.
4. Vous répondez `t` si vous avez tout envoyé, les numéros séparés par des virgules (`1,3,4`) pour une partie, ou rien pour aucun. Si Libroubli ne comprend pas la réponse, il repose la question.
5. Libroubli enregistre seulement les lettres confirmées, puis ouvre le lot suivant.

![Session libroubli envoyer](docs/captures/envoyer.svg)

**Envoyez depuis l'adresse de contact.** Le terminal la rappelle (`Envoyez depuis elodie@example.org`). Si votre messagerie gère plusieurs comptes, choisissez ce compte dans chaque brouillon : le courtier répondra à cette adresse.

**Ne confirmez que les lettres réellement parties.** Une lettre non confirmée reste à envoyer : Libroubli la rouvrira au prochain `envoyer`.

### Les plafonds d'envoi

Les hébergeurs de messagerie bloquent les comptes qui envoient trop de mails, sur la journée mais aussi sur l'heure. Un utilisateur a vu son hébergeur OVH refuser l'expéditeur après une trentaine de lettres envoyées en un peu plus d'une heure, alors que 40 lettres parties de Gmail le même jour sont passées. Libroubli applique donc deux plafonds :

- **50 lettres par jour**, à changer avec `--max N`. Relancez `libroubli envoyer --confirmer` le lendemain pour continuer. La catégorie `people_search` représente environ 159 lettres : comptez quatre jours.
- **20 lettres sur 60 minutes glissantes**, à changer avec `--max-heure N`. Quand ce plafond arrête l'envoi, le terminal affiche l'heure à partir de laquelle relancer la commande : `Plafond horaire atteint : relancez la commande après 11:42 pour continuer.`

Les deux plafonds comptent les lettres confirmées, relances et demandes d'accès comprises.

Votre adresse est hébergée chez OVH ou un autre hébergeur mutualisé ? Gardez ces valeurs, ou baissez-les : ces offres peuvent limiter la cadence d'envoi. Vérifiez la limite exacte dans la documentation de votre offre. Chez un grand fournisseur comme Gmail ou Outlook.com, vous pouvez monter le plafond horaire, mais n'allez pas au-delà de 50 lettres par jour sans connaître ses limites.

Pour n'envoyer qu'une catégorie : `libroubli envoyer --confirmer --categorie people_search`.

### Écrire seulement aux courtiers liés à l'Europe

La plupart des sites de recherche de personnes sont américains et indexent surtout des résidents américains. Si vous résidez dans l'UE ou l'EEE, la simulation vous dit combien de courtiers retenus sont installés hors de l'EEE sans lien établi avec le public européen. Ceux-là ne vous connaissent peut-être pas, et votre lettre leur apprend votre nom.

```
libroubli envoyer --vise-ue
```

Avec `--vise-ue`, Libroubli n'écrit qu'aux courtiers installés dans l'EEE et à ceux dont la fiche porte `vise_ue: true`. Vous envoyez beaucoup moins de lettres : une seule fiche de `people_search` porte aujourd'hui cette mention. Sans l'option, Libroubli écrit à tous, comme avant.

### Les lettres trop longues

Un lien `mailto:` a une taille limite : 1 800 caractères sous Windows, 8 000 ailleurs. Au-delà, Libroubli ouvre un brouillon avec le destinataire et l'objet seulement, et copie le texte dans le presse-papiers. Le terminal vous le rappelle. Collez le texte dans le corps du message avant d'envoyer : un brouillon parti vide ne contient ni votre demande ni votre nom. Libroubli traite ces lettres une à une.

Sous Windows, toutes les lettres RGPD dépassent cette limite : comptez un collage par lettre.

Si votre messagerie coupe les lettres, abaissez la limite : `LIBROUBLI_MAILTO_MAX=1500 libroubli envoyer --confirmer`.

## 7. Traiter les courtiers à formulaire

191 courtiers refusent les demandes par email et imposent un formulaire web. `envoyer` les ignore. Pour chacun :

```
libroubli apercu --courtier acxiom-fr
```

La commande affiche l'adresse du formulaire et le texte à coller dans le champ de message. Remplissez le formulaire vous-même dans votre navigateur.

Une fois le formulaire envoyé, notez la démarche :

```
libroubli marquer acxiom-fr envoyee
```

Libroubli enregistre la date du jour et calcule l'échéance. Le courtier apparaît dans `libroubli statut`, et vous notez sa réponse comme pour une lettre. À l'échéance, `libroubli relancer` vous rappelle l'adresse du formulaire : Libroubli ne peut pas relancer ce courtier à votre place.

## 8. Suivre les réponses

```
libroubli statut
```

![Tableau libroubli statut](docs/captures/statut.svg)

Le tableau donne pour chaque courtier la loi invoquée, le statut, la date d'envoi et l'échéance légale : 31 jours pour le RGPD (le mois légal le plus long), 30 jours pour les demandes volontaires, 45 jours pour le CCPA.

Quand un courtier répond, enregistrez le résultat :

```
libroubli marquer apollo confirmee
```

Une lettre peut couvrir plusieurs courtiers : les 50 sites d'arrests.org partagent une adresse. Pour les marquer d'un coup, donnez la référence qui figure dans l'objet de la réponse, `[ref 3f41f29a]` :

```
libroubli marquer 3f41f29a refusee
```

| Statut | À utiliser quand |
|---|---|
| `confirmee` | Le courtier confirme l'effacement. |
| `refusee` | Le courtier refuse ou affirme ne détenir aucune donnée. |
| `action_requise` | Le courtier vous demande quelque chose : vérifier votre identité, remplir un formulaire, cliquer un lien de confirmation. |
| `envoyee` et `relancee` | Libroubli les pose lui-même. Utilisez `envoyee` pour annuler un marquage par erreur, ou pour noter une démarche faite par formulaire (étape 7). |
| `prolongee` | Le courtier annonce qu'il lui faut plus de temps. Libroubli repousse l'échéance de 60 jours pour le RGPD et de 45 jours pour le CCPA, sans changer le statut. |
| `non_envoyee` | Vous avez confirmé une lettre qui n'est pas partie. Libroubli retire la demande et `libroubli envoyer` propose de nouveau la lettre. |

Sous le tableau, `libroubli statut` affiche une rubrique « À faire » pour les demandes bloquées : relance restée sans réponse, refus, action attendue de votre part. Elle donne l'adresse où porter plainte quand la loi invoquée désigne une autorité.

Répondez aux courtiers depuis votre adresse de contact, en gardant la référence dans l'objet. Un courtier peut exiger une preuve d'identité s'il a un doute raisonnable sur qui vous êtes. Ne lui envoyez que le strict nécessaire, et masquez sur une pièce d'identité le numéro et la photo s'ils ne lui servent pas.

## 9. Relancer les courtiers silencieux

Une fois l'échéance dépassée, relancez les courtiers qui n'ont pas répondu :

```
libroubli relancer            # simulation
libroubli relancer --confirmer
```

La relance concerne les demandes au statut `envoyee` dont l'échéance est passée. Elle reprend la référence et la date de la première lettre, et rappelle le délai légal. Le déroulé est le même qu'à l'étape 6 : brouillons par lots, confirmation, plafonds d'envoi.

Libroubli relance une seule fois : la demande passe au statut `relancee`, avec une nouvelle échéance 14 jours plus tard. La lettre laisse 8 jours au courtier sous le RGPD et 10 jours ouvrés sous le CCPA. Pour un courtier résident de l'Union européenne ou qui vise le public européen, la relance mentionne la possibilité d'une plainte auprès de l'autorité de protection des données. En France, c'est la CNIL : https://www.cnil.fr/fr/plaintes.

Lancez `libroubli relancer` une fois par semaine : la commande ne fait rien tant qu'aucune échéance n'est dépassée.

**Si le registre a corrigé l'adresse d'un courtier.** Votre première lettre est partie vers une adresse qui ne fonctionnait pas : le courtier ne l'a pas reçue, et une relance lui reprocherait un silence dont il n'est pas responsable. `libroubli relancer` vous le signale, et `libroubli envoyer` prépare une nouvelle demande à la bonne adresse. Le délai légal repart de ce nouvel envoi.

## 10. Vérifier l'effacement

Un courtier peut confirmer l'effacement et garder une copie, ou ne jamais répondre. La demande d'accès l'oblige à dire ce qu'il détient encore :

```
libroubli verifier            # simulation
libroubli verifier --confirmer
```

La commande écrit aux courtiers dont la demande a le statut `confirmee`, ou le statut `relancee` avec une échéance passée. Elle n'écrit qu'une fois à chaque courtier. La lettre reprend la référence et la date de la première demande, et invoque :

- l'article 15 du RGPD : le courtier dit s'il traite encore vos données, lesquelles, d'où elles viennent, à qui il les a transmises et combien de temps il les garde ;
- les sections 1798.110 et 1798.115 du Code civil de Californie pour une demande CCPA ;
- une simple demande d'information pour une demande volontaire.

La lettre demande aussi le contenu de la liste d'opposition. Un courtier qui a effacé votre fiche garde souvent votre nom ou votre email sur une liste, pour ne pas vous réinscrire.

Elle cite les mêmes données que la demande d'effacement, rien de plus. `libroubli statut` affiche la date de la demande d'accès dans la dernière colonne. Le déroulé reste celui de l'étape 6 : brouillons par lots, confirmation, plafonds d'envoi.

## 11. Vos données sur votre disque

Libroubli range tout dans `~/.local/share/libroubli/`, sur toutes les plateformes :

| Fichier | Contenu |
|---|---|
| `profil.json` | Votre identité et vos préférences. |
| `libroubli.sqlite` | L'historique : courtier, loi, statut, dates, référence, et l'adresse du courtier à laquelle la lettre est partie. Cette adresse figure déjà dans le registre public. |

Sous macOS et Linux, le dossier et les fichiers ne sont lisibles que par votre compte. Sous Windows, ils ont la protection de votre dossier utilisateur. Libroubli n'envoie rien sur Internet : seule votre messagerie envoie les lettres.

Pour utiliser un autre dossier, par exemple sur une clé chiffrée : `--donnees /chemin/du/dossier`, ou la variable `LIBROUBLI_DONNEES`.

Pour tout effacer : supprimez le dossier `~/.local/share/libroubli/`.

## 12. En cas de problème

| Message | Solution |
|---|---|
| `Profil introuvable. Lancez « libroubli init » pour le créer.` | Créez le profil (étape 3), ou vérifiez `--donnees` et `LIBROUBLI_DONNEES`. |
| `Un profil existe déjà (...). Utilisez --force pour l'écraser.` | Modifiez `profil.json` à la main, ou relancez `libroubli init --force`. |
| `Registre introuvable (registre). ...` | Lancez la commande depuis le dossier `libroubli`, ou indiquez `--registre`. |
| `Registre inutilisable (registre) : ...` | Une fiche du registre est abîmée. Mettez Libroubli à jour avec `git pull`. |
| `Profil invalide : champ pays_residence : pays non pris en charge` | Votre pays n'est pas encore pris en charge (voir étape 1). |
| `Profil invalide : champ email_contact : doit figurer dans emails` | Ajoutez l'adresse de contact à la liste `emails`. |
| `Aucune catégorie de courtiers n'est consentie : rien ne sera préparé.` | Ajoutez une catégorie à `consentement_categories` (étape 4). |
| `Messagerie indisponible : ...` | Configurez une messagerie par défaut (étape 1). |
| `Presse-papiers indisponible : ...` | Installez `wl-copy` ou `xclip` sous Linux. |
| `libroubli.exe` bloqué sous Windows (« stratégie Device Guard », « Accès refusé ») | Lancez `.venv\Scripts\python -m libroubli` à la place de `libroubli` (étape 2). |
| `Courtier inconnu : ...` | Vérifiez l'identifiant avec `ls registre/courtiers`. |
| `Aucune demande pour : ...` | Ce courtier n'a pas de demande enregistrée : lettre non confirmée, ou identifiant mal écrit. Pour un courtier à formulaire, seul `marquer ID envoyee` ouvre le suivi. |
| `Aucune lettre à envoyer.` | Toutes les demandes sont parties, ou tous les courtiers restants passent par un formulaire (étape 7). |

Un courtier a changé d'adresse ou manque au registre ? [Signalez-le](https://github.com/gridboy/libroubli/issues/new?labels=courtier).

## 13. Les modèles de la CNIL

La CNIL publie ses propres [modèles de courriers](https://www.cnil.fr/fr/modeles/courrier). Servez-vous-en pour comparer avec une lettre de Libroubli, ou pour écrire à un organisme absent du registre :

- [exercer son droit d'accès](https://www.cnil.fr/fr/modele/courrier/exercer-son-droit-dacces) (article 15) ;
- [supprimer des données personnelles](https://www.cnil.fr/fr/modele/courrier/supprimer-des-donnees-personnelles) (articles 17 et 19) ;
- [s'opposer au traitement de données](https://www.cnil.fr/fr/modele/courrier/sopposer-au-traitement-de-donnees) (article 21) ;
- [demander l'origine, une copie et la suppression de ses données](https://www.cnil.fr/fr/modele/courrier/demander-lorigine-une-copie-et-la-suppression-de-ses-donnees).

Pour vérifier qu'un moteur de recherche n'affiche plus un lien sur vous, installez l'extension [dereferencement](https://github.com/LINCnil/dereferencement) du laboratoire d'innovation de la CNIL.

## 14. Utiliser Libroubli avec un assistant IA

Un assistant de terminal comme Claude Code, Codex ou Cursor peut vous accompagner. Ouvrez-le dans le dossier `libroubli` : il y lit [`AGENTS.md`](AGENTS.md), qui lui fixe ses règles. Claude Code charge aussi le skill `.claude/skills/libroubli/`.

Dites-lui par exemple : « Aide-moi à envoyer mes demandes d'effacement avec Libroubli. »

| L'assistant fait | Vous faites |
|---|---|
| Il simule : `libroubli envoyer --json` | Vous créez votre profil : `libroubli init` |
| Il suit vos demandes : `libroubli statut --json` | Vous lancez `libroubli envoyer --confirmer`, relisez et envoyez |
| Il note ce que vous lui rapportez : `libroubli marquer` | Vous lui dites quelles lettres sont parties et ce que les courtiers répondent |
| Il vous signale les relances et les plaintes possibles | Vous lancez `libroubli relancer --confirmer` |

**Ce que l'assistant apprend de vous.** Les sorties `--json` listent les destinataires, les objets et les courtiers. Elles ne contiennent ni votre nom, ni vos adresses, ni le texte des lettres. Si vous demandez à l'assistant d'ouvrir `profil.json` ou de relire une lettre, ce contenu part chez le fournisseur de l'assistant : décidez-le en connaissance de cause.

**Ce que l'assistant ne doit pas faire.** Envoyer un mail à votre place, lancer `--confirmer`, remplir un formulaire de courtier, noter une lettre comme envoyée sans que vous le lui disiez. S'il le propose, refusez.

Les mêmes sorties servent à un script : `libroubli statut --json` donne vos demandes et la rubrique `a_faire`.
