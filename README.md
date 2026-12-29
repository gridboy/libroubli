# Libroubli

**Faites effacer vos données personnelles chez les courtiers en données, depuis votre propre messagerie.**

[![Licence EUPL 1.2](https://img.shields.io/badge/licence-EUPL%201.2-003399)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](outil/pyproject.toml)
[![CI](https://github.com/gridboy/libroubli/actions/workflows/ci.yml/badge.svg)](https://github.com/gridboy/libroubli/actions/workflows/ci.yml)
[![Registre : 530 courtiers](https://img.shields.io/badge/registre-530%20courtiers-2E7D32)](registre/courtiers)
[![RGPD et CCPA](https://img.shields.io/badge/droit-RGPD%20%C2%B7%20CCPA-6A1B9A)](#quelle-loi-pour-vous)

Des centaines de sites collectent votre nom, votre adresse, votre téléphone et votre adresse email, puis les revendent ou les affichent à qui les cherche. Le RGPD vous donne le droit d'exiger l'effacement (article 17). Le faire à la main, site par site, prend des semaines.

Libroubli fait ce travail pour vous. Il connaît plus de 500 courtiers, choisit la loi qui vous protège, rédige chaque lettre et la prépare dans votre messagerie. Vous relisez, vous envoyez. Libroubli suit ensuite les délais légaux et prépare les relances.

Libroubli est un commun numérique : le code, le registre des courtiers et les modèles de lettres restent libres, sous licence européenne EUPL.

**Site de présentation : https://gridboy.github.io/libroubli/**

*English summary: [README.en.md](README.en.md).*

![Libroubli ouvre trois brouillons, l'utilisatrice confirme leur envoi, le bilan compte 3 lettres confirmées et 156 restantes](docs/captures/envoyer.svg)

## Sommaire

**Première utilisation ? Suivez le [guide pas à pas](GUIDE.md)** : installation, création du profil, envoi, suivi et relances. Le [wiki](https://github.com/gridboy/libroubli/wiki) répond aux questions fréquentes et aide à traiter les réponses des courtiers.

- [Ce que Libroubli fait pour vous](#ce-que-libroubli-fait-pour-vous)
- [Quelle loi pour vous](#quelle-loi-pour-vous)
- [Sources : modèles de la CNIL](#sources--modèles-de-la-cnil)
- [Installation](#installation)
- [Premiers pas](#premiers-pas)
- [Vous gardez la main](#vous-gardez-la-main)
- [Vos données restent chez vous](#vos-données-restent-chez-vous)
- [Ce que Libroubli ne fait pas encore](#ce-que-libroubli-ne-fait-pas-encore)
- [Avec un assistant IA](#avec-un-assistant-ia)
- [Le registre des courtiers](#le-registre-des-courtiers)
- [Référence des commandes](#référence-des-commandes)
- [Feuille de route](#feuille-de-route)
- [Contribuer](#contribuer)
- [Licence et crédits](#licence-et-crédits)

## Ce que Libroubli fait pour vous

- **Une lettre juridique par courtier.** Libroubli cite le bon texte : articles 17, 21, 15, 19 et 12.3 du RGPD, ou sections 1798.105, 1798.120, 1798.130, 1798.110 et 1798.115 du Code civil de Californie. Si vous résidez dans l'Union européenne ou l'EEE, il écrit en français aux courtiers français, belges, suisses et luxembourgeois. Les autres lettres sont en anglais.
- **Une seule lettre par adresse.** Beaucoup de sites appartiennent au même groupe. Libroubli réunit par exemple les 50 sites d'arrests.org en une seule demande.
- **Vos sites à conserver restent intacts.** LinkedIn, GitHub, Wikipédia et les registres d'entreprises que vous désignez ne reçoivent jamais de demande.
- **Le suivi des délais.** Chaque demande porte une référence unique et une échéance : un mois pour le RGPD, 45 jours pour le CCPA. Libroubli prépare la relance quand le délai expire.
- **Le minimum de données.** Une lettre cite votre nom et votre adresse de contact. Elle ajoute votre adresse postale ou votre téléphone seulement si le courtier les exige pour vous retrouver, et les pages qui vous affichent sur son site si vous les avez notées dans `pages`. Un courtier qui ne vous connaissait pas n'apprend donc ni vos autres adresses email ni votre domicile.
- **La vérification de l'effacement.** Quand un courtier confirme l'effacement, ou ne répond pas à la relance, Libroubli prépare une demande d'accès (article 15 du RGPD, « right to know » du CCPA). Le courtier doit alors dire s'il détient encore des données sur vous, d'où elles viennent et à qui il les a transmises.

Exemple de lettre, pour une résidente française qui écrit à un courtier américain :

```
=== Apollo.io -> privacy@apollo.io
Objet : GDPR Article 17 erasure request [ref 3469403f]

To the Data Protection Officer at Apollo.io,

I am submitting this request as the data subject under the EU General Data
Protection Regulation. To the extent you offer goods or services to, or monitor
the behaviour of, individuals in the European Union, the GDPR applies to your
processing of my data (Article 3.2).

I exercise my right to erasure under Article 17 and request that you erase all
personal data you hold concerning me without undue delay. I also object, under
Article 21, to any processing of my personal data for direct marketing,
profiling or resale.
[...]
```

## Quelle loi pour vous

Libroubli choisit la loi selon votre pays de résidence et celui du courtier.

| Vous résidez | Courtier dans l'UE ou l'EEE | Courtier hors de l'UE et de l'EEE |
|---|---|---|
| Union européenne, Islande, Liechtenstein, Norvège | RGPD | RGPD (article 3.2), complété d'une demande de retrait |
| Californie | Demande volontaire | CCPA si le courtier est américain, demande volontaire sinon |
| Autre État des États-Unis | Demande volontaire | Demande volontaire |
| Royaume-Uni, Suisse | Demande volontaire | Demande volontaire |

Une demande volontaire invoque la loi applicable au courtier quand elle existe, et fait sinon appel à sa bonne volonté. Libroubli ne gère pas encore les autres pays.

Les lettres RGPD citent la CNIL pour un résident français, et l'autorité de protection des données de votre pays dans les autres cas.

## Sources : modèles de la CNIL

La CNIL publie ses propres [modèles de courriers](https://www.cnil.fr/fr/modeles/courrier), utiles pour comparer avec les lettres de Libroubli ou pour écrire à la main :

- [exercer son droit d'accès](https://www.cnil.fr/fr/modele/courrier/exercer-son-droit-dacces) (article 15) ;
- [supprimer des données personnelles](https://www.cnil.fr/fr/modele/courrier/supprimer-des-donnees-personnelles) (articles 17 et 19) ;
- [s'opposer au traitement de données](https://www.cnil.fr/fr/modele/courrier/sopposer-au-traitement-de-donnees) (article 21) ;
- [demander l'origine, une copie et la suppression de ses données](https://www.cnil.fr/fr/modele/courrier/demander-lorigine-une-copie-et-la-suppression-de-ses-donnees), le plus proche de la lettre de Libroubli.

Sans réponse d'un courtier, un résident français peut [porter plainte auprès de la CNIL](https://www.cnil.fr/fr/plaintes). Le laboratoire d'innovation de la CNIL publie aussi l'extension [dereferencement](https://github.com/LINCnil/dereferencement), qui vérifie si un lien sort dans les résultats d'un moteur de recherche quand on cherche votre nom.

## Installation

Il vous faut Python 3.11 ou plus récent et Git.

```
git clone https://github.com/gridboy/libroubli.git
cd libroubli
python3 -m venv .venv
.venv/bin/pip install ./outil
```

Avec `pipx`, une seule commande suffit : `pipx install ./outil`.

Pour mettre à jour l'outil et le registre : `git pull`, puis `.venv/bin/pip install ./outil`.

Lancez `libroubli` depuis le dossier du dépôt : la commande y lit le registre `./registre`. Ailleurs, indiquez le registre avec `--registre DIR` ou la variable `LIBROUBLI_REGISTRE`.

## Premiers pas

Cette section résume les étapes. Le [guide pas à pas](GUIDE.md) détaille chaque question, chaque champ du profil et chaque message d'erreur.

**1. Créez votre profil.**

```
libroubli init
```

![Session libroubli init : nom, adresses email, pays et accord par catégorie de courtiers](docs/captures/init.svg)

L'outil vous demande votre nom, vos adresses email, votre adresse de contact et votre pays. Il vous demande ensuite, catégorie par catégorie, si vous acceptez d'écrire aux courtiers sans savoir s'ils vous connaissent. Sans votre accord, il ne prépare aucune lettre.

**2. Relisez une lettre.**

```
libroubli apercu --courtier apollo
```

<details>
<summary>Voir la lettre complète</summary>

![Lettre RGPD en anglais adressée à Apollo.io](docs/captures/apercu.svg)

</details>

**3. Voyez ce qui partirait.**

```
libroubli envoyer
```

Cette commande simule l'envoi et liste les lettres prévues, sans rien ouvrir. Pour une résidente française qui accepte la catégorie des sites de recherche de personnes, elle prévoit 159 lettres.

**4. Envoyez.**

```
libroubli envoyer --confirmer
```

Libroubli vous rappelle l'adresse à utiliser, puis ouvre les brouillons dans votre messagerie, par lots de 10. Vous les relisez et vous les envoyez. Le terminal vous demande ensuite lesquels sont partis.

**5. Suivez vos demandes.**

```
libroubli statut
libroubli marquer apollo confirmee
```

![Tableau libroubli statut : courtier, loi, statut, date d'envoi et échéance](docs/captures/statut.svg)

**6. Relancez les courtiers silencieux.**

```
libroubli relancer --confirmer
```

Le délai légal passé, la relance reprend la référence de la demande d'origine et rappelle vos droits.

**7. Vérifiez l'effacement.**

```
libroubli verifier --confirmer
```

Libroubli écrit aux courtiers qui ont confirmé l'effacement ou laissé la relance sans réponse. La lettre leur demande ce qu'ils détiennent encore sur vous.

## Vous gardez la main

- **Rien ne part sans vous.** Libroubli ouvre des brouillons. Vous les envoyez vous-même, depuis votre adresse.
- **Rien ne s'enregistre sans vous.** Une demande compte comme envoyée seulement après votre confirmation. Si vous interrompez la session, les lettres non confirmées reviennent au lancement suivant.
- **Simulation par défaut.** Sans `--confirmer`, aucune commande n'ouvre de brouillon.
- **50 lettres par jour et 20 par heure au plus.** Les hébergeurs de messagerie bloquent les envois massifs, et certains, comme OVH, limitent aussi la cadence. Changez ces plafonds avec `--max N` et `--max-heure N`.
- **Lettres longues.** Une lettre trop longue pour un lien `mailto:` passe par le presse-papiers : Libroubli copie le texte, vous le collez dans le brouillon. La limite est de 1800 caractères sous Windows et de 8000 ailleurs. La variable `LIBROUBLI_MAILTO_MAX` la modifie. Le terminal vous rappelle alors de coller le texte. Vérifiez que votre premier brouillon contient la lettre entière.

## Vos données restent chez vous

- Libroubli ne contacte aucun serveur. Seule votre messagerie envoie les lettres.
- Votre profil se trouve dans `~/.local/share/libroubli/profil.json`, lisible par vous seul : droits 0600 sous macOS et Linux, protection du dossier utilisateur sous Windows. Changez ce dossier avec `--donnees DIR` ou `LIBROUBLI_DONNEES`.
- L'historique tient dans une base SQLite locale. Libroubli y note l'identifiant de chaque courtier contacté et l'adresse, publique, à laquelle votre lettre est partie. Si le registre corrige cette adresse avant la réponse du courtier, `libroubli envoyer` prépare une nouvelle demande.
- Les messages d'erreur citent le champ en cause, jamais sa valeur.

## Ce que Libroubli ne fait pas encore

- **Les formulaires.** 191 courtiers n'acceptent qu'un formulaire web. `libroubli apercu` vous donne l'adresse du formulaire et le texte à coller. Vous remplissez le formulaire vous-même, puis `libroubli marquer ID envoyee` ouvre le suivi de l'échéance.
- **Les captchas et les vérifications d'identité.** Certains courtiers les exigent. Vous les traitez vous-même.
- **La lecture des réponses.** Vous indiquez le résultat avec `libroubli marquer`.
- **La détection.** Libroubli ne cherche pas encore où vos données apparaissent. Il écrit aux courtiers des catégories que vous avez acceptées, y compris à ceux qui ne vous connaissent pas. Chaque lettre leur apprend votre nom et votre adresse de contact : utilisez une adresse réservée à ces demandes. Si vous résidez dans l'UE ou l'EEE, `libroubli envoyer --vise-ue` écarte les courtiers installés ailleurs dont rien n'établit qu'ils visent le public européen. La simulation vous dit combien de courtiers cela concerne.
- **Les sites de fuites et les forums de piratage.** Ces sites ignorent les demandes légales, et Libroubli ne les traite pas.

## Avec un assistant IA

Un assistant comme Claude Code, Codex ou Cursor peut vous guider : il simule les envois, suit vos demandes et note les réponses que vous lui rapportez. Le fichier [`AGENTS.md`](AGENTS.md) lui fixe ses règles, et `.claude/skills/libroubli/` les charge dans Claude Code.

- **Vous envoyez toujours vous-même.** L'assistant ne lance pas `--confirmer` et n'envoie aucun mail. Il vous donne la commande, vous relisez vos brouillons.
- **Votre identité reste sur votre disque.** L'assistant lit `libroubli envoyer --json` et `libroubli statut --json`, qui ne contiennent ni votre nom ni le texte des lettres. S'il ouvre `profil.json` ou une lettre à votre demande, ce contenu part chez son fournisseur.

Libroubli ne fournit pas de serveur MCP : la ligne de commande suffit à un assistant, sans processus ni dépendance en plus.

## Le registre des courtiers

Le registre décrit 530 courtiers dans `registre/courtiers/`, un fichier YAML par courtier :

| Catégorie | Courtiers |
|---|---|
| `people_search` : sites de recherche de personnes | 496 |
| `b2b_contacts` : bases de contacts professionnels (Lusha, ZoomInfo, Apollo…) | 14 |
| `marketing` : données marketing (Acxiom France, Criteo…) | 20 |

338 courtiers acceptent une demande par email, 191 un formulaire, 1 un portail dédié. 18 fiches marquent un courtier fermé et 21 un contact injoignable : Libroubli ne leur écrit pas. Chaque fiche cite une source et une date de contrôle. Pour les fiches importées de Persprotect, la source peut être le guide Persprotect et la date celle du jeu de données, tant que personne n'a relu la fiche. `libroubli envoyer` vous prévient quand une fiche date de plus d'un an. Le validateur refuse toute fiche dont le contact passe par une messagerie gratuite comme Gmail : rien ne garantit que cette adresse appartienne au courtier.

D'autres outils peuvent réutiliser ce registre librement.

## Référence des commandes

| Commande | Rôle |
|---|---|
| `libroubli init [--force]` | Crée votre profil. `--force` remplace le profil entier. |
| `libroubli apercu [--courtier ID] [--categorie C]` | Affiche les lettres sans rien envoyer. |
| `libroubli envoyer [--confirmer] [--max N] [--max-heure N] [--categorie C] [--vise-ue]` | Simule l'envoi, ou ouvre les brouillons avec `--confirmer`. `--vise-ue` garde les seuls courtiers installés dans l'EEE ou qui visent le public européen. |
| `libroubli relancer [--confirmer] [--max N] [--max-heure N]` | Prépare les relances des demandes en retard. |
| `libroubli verifier [--confirmer] [--max N] [--max-heure N]` | Prépare les demandes d'accès qui vérifient l'effacement. |
| `libroubli statut [--json]` | Liste vos demandes, leur statut, leur échéance et la date de la demande d'accès. Sous le tableau, la rubrique « À faire » donne la suite des demandes bloquées et l'adresse où porter plainte. |
| `libroubli marquer ID STATUT` | Change un statut : `envoyee`, `relancee`, `confirmee`, `refusee`, `action_requise`. `ID` est l'id du courtier ou la référence de la lettre, qui marque tous les courtiers qu'elle couvre. `non_envoyee` retire une demande confirmée par erreur. `prolongee` repousse l'échéance quand le courtier annonce un délai supplémentaire. `envoyee` sur un courtier à formulaire note la démarche que vous venez de faire. |
| `libroubli migrer --depuis DIR --pays XX [--etat XX]` | Reprend le profil et l'historique du prototype. |

Les options `--registre DIR` et `--donnees DIR` s'appliquent à toutes les commandes. `envoyer`, `relancer` et `verifier` acceptent aussi `--json` en simulation : la sortie liste les lettres prévues sans leur texte, pour un script ou un assistant.

<details>
<summary>Migrer depuis le prototype</summary>

`libroubli migrer --depuis DIR --pays FR` reprend votre identité et votre suivi. `DIR` contient vos fichiers `identite.json`, `suivi.json` et `sites.json` : le prototype les écrivait à la racine du dépôt. Pour un profil américain, ajoutez `--etat XX`.

La migration n'accepte aucune catégorie à votre place. Ajoutez celles de votre choix à `consentement_categories` dans `profil.json`. La commande vous rappelle les catégories disponibles. N'utilisez pas `libroubli init --force` après une migration : cette commande remplace tout le profil.

</details>

## Feuille de route

- **v0.1** : registre, lettres RGPD, CCPA et volontaires, envoi par votre messagerie, relances, suivi.
- **v0.2** : lettres limitées au nom et à l'adresse de contact, demande d'accès après effacement, plafond horaire, courtiers fermés signalés, `marquer` par référence.
- **v0.3 (actuelle, v0.3.0)** : suivi des démarches par formulaire, nouvelle demande quand le registre corrige une adresse, rubrique « À faire » avec l'adresse de plainte, pages citées par courtier, contrôle renforcé des adresses du registre. Détail dans le [CHANGELOG](CHANGELOG.md).
- **v0.4** : lecture et classement des réponses, préparation des plaintes auprès de l'autorité, détection de vos données en ligne, score d'exposition, envoi planifié.
- **v1.0** : interface web locale et guide d'installation pour les personnes qui n'utilisent pas le terminal.

## Contribuer

Le registre vieillit vite : des courtiers changent d'adresse, d'autres apparaissent. Chaque correction protège tous les utilisateurs.

- **Signaler un courtier** : ouvrez une issue avec l'étiquette `courtier`.
- **Corriger une fiche** : modifiez le fichier dans `registre/courtiers/`, citez une source officielle et la date de vérification, puis lancez le validateur. Le code de sortie 0 signifie que le registre est valide. Sinon, le validateur nomme le fichier et le champ en cause.

```
python registre/outils/valider.py registre/
```

- **Signaler un courtier fermé ou injoignable** : ne supprimez pas sa fiche, car l'import Persprotect la recréerait. Ajoutez `sante: dead` si le courtier a fermé, ou `sante: blocked` si son contact rebondit sans remplacement connu. Expliquez dans `notes` ce que vous avez constaté et à quelle date : le validateur exige cette note. Libroubli n'écrit plus à ces courtiers et affiche `Ignoré : <nom> (courtier fermé, voir sa fiche)`.
- **Retirer une fiche qui n'est pas un courtier** (un service public, par exemple) : supprimez la fiche et ajoutez son domaine, la raison et la date à `registre/donnees/exclusions.yaml`. Sinon, l'import Persprotect la recréera.

- **Lancer les tests** :

```
.venv/bin/pip install "./outil[test]"
.venv/bin/pytest outil/tests registre/tests
```

Les issues étiquetées `good first issue` conviennent à une première contribution.

## Licence et crédits

Tout le projet est sous la licence publique de l'Union européenne, [EUPL v. 1.2](LICENSE) : le code, le registre et les modèles de lettres. La Commission européenne publie cette licence libre et copyleft dans les [23 langues officielles de l'Union](https://interoperable-europe.ec.europa.eu/collection/eupl/eupl-text-eupl-12), avec la même valeur juridique. Elle reste compatible avec la GPL, l'AGPL, la MPL, la LGPL et la CeCILL.

Crédits :

- Fiches importées du jeu de données [Persprotect](https://persprotect.com/data-broker-opt-out), sous licence CC BY 4.0.
- Modèles de lettres dérivés de [Scrubbr](https://github.com/jamessk22/Scrubbr) (jamessk22, MIT) et de [digital-footprint](https://github.com/marc-shade/digital-footprint) (Marc Shade, MIT).

Le détail se trouve dans [`registre/CREDITS.md`](registre/CREDITS.md) et [`registre/modeles/NOTICE`](registre/modeles/NOTICE).

Libroubli figure parmi les outils de l'[Institut du Numérique Responsable](https://github.com/Institut-du-Numerique-Responsable).
