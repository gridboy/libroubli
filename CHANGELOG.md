# Journal des versions

## v0.5.0 (29 décembre 2026)

Cette version agrandit le registre : 82 courtiers de plus, soit 612, et douze fiches corrigées. Les commandes et les lettres ne changent pas.

Si vous acceptez la catégorie `marketing`, lancez `libroubli envoyer` sans `--confirmer` avant votre prochain envoi. Une résidente française passe de 18 à 76 lettres dans cette catégorie, et de 12 à 26 dans `b2b_contacts`. La plupart des nouveaux courtiers sont américains, sans lien établi avec l'Europe : `--vise-ue` les écarte et retient 32 lettres, toutes catégories confondues.

### Registre

- Neuf courtiers européens ou tournés vers l'Europe entrent au registre, chacun avec le contact que publie sa propre politique de confidentialité : Dropcontact, Altares (Dun & Bradstreet), Creditsafe, Yasni, Sirdata, Equativ, Outbrain, Taboola et Quantcast. `--vise-ue` les retient tous.
- Six autres courtiers européens entrent au registre, sur la même règle : SignalHire (Pologne), Kompass, Pappers, PagesJaunes (Solocal), Zeotap (Allemagne) et 192.com (Royaume-Uni, formulaire seul). `--vise-ue` retient les cinq premiers.
- Truecaller (Suède), PimEyes (Émirats arabes unis) et Skrapp (Singapour) entrent au registre. Leur politique de confidentialité s'adresse aux résidents européens : `--vise-ue` les retient.
- Huit courtiers inscrits au registre californien des courtiers en données (CPPA, 2025) entrent au registre : Carney Direct, FourLeaf, Semcasting, PacificEast, LeadPost, Swordfish AI, Sabio et Cybba. Le registre d'État a servi à les repérer ; chaque contact vient de la page de confidentialité du courtier.
- Cinquante-six autres courtiers du registre californien entrent au registre, dont Venntel, Unacast, GroundTruth, Meltwater, Wunderkind et Internet Brands. Chaque adresse figure sur la page de confidentialité du courtier, dans un passage sur l'exercice des droits, et sur son propre domaine. Ces fiches ne portent pas `vise_ue` : `--vise-ue` les écarte. Pour cinq d'entre elles, la page réserve l'adresse à des résidents américains, et la fiche le signale.
- RealtyHop : la fiche écrit à `privacy@realtyhop.com`, l'adresse que donne la politique de confidentialité du site. L'ancienne adresse n'y figure pas.
- FreePeopleSearch.io et USPeopleSearch : Libroubli ne leur écrit plus. Les deux sites ont refusé la connexion depuis un accès internet français, personne n'a pu lire leur politique de confidentialité ni confirmer l'adresse de leur fiche.
- FuryForums : la politique de confidentialité du site confirme `privacy@verticalscope.com`.
- TeamUnify, devenu SportsEngine Motion : la fiche écrit à `privacy@sportsengine.com`, l'adresse de la politique de confidentialité de SportsEngine. L'ancienne adresse, chez NBCUniversal, n'y figure pas. La fiche donne aussi le formulaire de demande de SportsEngine.
- AnswerLady : Libroubli ne lui écrit plus. La politique de confidentialité de PeopleFinders ne cite pas ce site, et réserve l'adresse de la fiche aux membres qui corrigent leur compte.
- Neustar : la fiche écrit à `privacy@transunion.com`, l'adresse que sa notice donne aux résidents de l'EEE. La notice nomme un représentant dans l'UE : `--vise-ue` retient désormais ce courtier.
- DexKnows : la fiche écrit à `dpo@thryv.com`, le délégué à la protection des données de Thryv. Sa politique nomme un représentant dans l'UE : `--vise-ue` retient aussi ce courtier.
- PropertyRecs : Libroubli ne lui écrit plus. Le site et son formulaire bloquent les connexions depuis la France.
- PeopleFinders et TransUnion : leur fiche cite maintenant leur propre politique de confidentialité, qui confirme le formulaire.
- OpenGovNY : le site ne publie ni page de confidentialité ni adresse email. La fiche renvoie vers son formulaire de contact, `libroubli apercu` donne le texte à y coller.

## v0.4.0 (29 décembre 2026)

Cette version poursuit les corrections de l'audit et ouvre Libroubli aux assistants IA. Elle retire la commande `libroubli migrer` : lisez la rubrique « Retrait » si vous venez du prototype.

### Suivi des demandes

- `libroubli marquer ID prolongee` repousse l'échéance quand un courtier annonce un délai supplémentaire : 60 jours pour le RGPD, 45 pour le CCPA. Avant, il fallait détourner le statut `action_requise`.

### Envoi

- Pour un résident de Californie, `libroubli envoyer` signale DROP, la plateforme publique qui transmet une seule demande d'effacement à tous les courtiers enregistrés dans l'État.
- `libroubli envoyer --vise-ue` n'écrit qu'aux courtiers installés dans l'EEE ou dont la fiche établit qu'ils visent le public européen. Pour un résident de l'UE ou de l'EEE, la simulation compte les courtiers retenus sans ce lien. Le comportement par défaut ne change pas.
- Quand le registre manque, le message dit de lancer la commande depuis le dossier `libroubli`.

### Lettres

- La lettre RGPD en anglais adressée à un courtier de l'EEE ne dit plus « As an EU resident », faux pour un résident d'Islande, du Liechtenstein ou de Norvège. Elle dit « I live in the European Economic Area ».
- Les lettres CCPA et volontaires ne demandent plus deux fois de répondre à votre adresse.

### Retrait

- La commande `libroubli migrer` disparaît, avec la dépendance `tldextract`. Elle reprenait les fichiers du prototype `effgga.py`. La version 0.3.0 est la dernière à la contenir : si vous avez encore ces fichiers, migrez avec elle avant de mettre à jour.

### Registre

- Dix-neuf fiches corrigées après lecture de la page de confidentialité de chaque courtier (#49). Le registre leur prêtait une adresse d'un autre domaine que le leur.
  - Cinq adresses changent pour celle que le courtier publie : `transparentnevada-com`, `recordsquarry-com`, `pointcom-com`, `radaris-de`, `publicrecordssearcher-com`.
  - Quatre courtiers passent au formulaire, le seul moyen que leur site propose : `floridaparcels-com`, `bayparcels-com`, `datacloudoptout-oracle-com`, `searchbug-com`.
  - Quatre fiches passent à `dead` (domaine en vente, en attente ou transféré par un tribunal) : `rain-street-org`, `number-com`, `callername-com`, `courtrecordfinder-com`. `instantcheckspy-com` passe à `blocked` : son site ne donne aucun contact.
  - Quatre adresses confirmées gardent leur valeur et citent leur source : `getemail-io`, `merkle-com`, `alliantinsight-com`, `govqa-us`. `corelogic-com` l'était déjà.
  - Dix anciennes adresses ne figurent pas sur le site du courtier : rien ne prouve que votre lettre lui soit parvenue. Relancez `libroubli envoyer`, qui prépare une nouvelle demande pour les cinq courtiers dont l'adresse change. Pour les quatre passés au formulaire, suivez l'étape du GUIDE sur les formulaires.
- Chaque lundi, un contrôle cherche les domaines de contact sans serveur de messagerie auprès de deux résolveurs DNS, et ouvre une issue s'il en trouve.

### Assistants IA

- `AGENTS.md` fixe les règles d'un assistant qui vous aide à utiliser Libroubli : il simule et suit vos demandes, vous relisez et envoyez chaque lettre. Le skill `.claude/skills/libroubli/` charge ces règles dans Claude Code.
- `libroubli statut --json` et l'option `--json` de `envoyer`, `relancer` et `verifier` donnent une sortie lisible par un programme. Elle ne contient ni votre nom ni le texte des lettres, et `--json` refuse `--confirmer`.

### Documentation

- La page d'accueil répond à six questions fréquentes, avec leurs données structurées, et le site publie `llms.txt`, un résumé destiné aux assistants IA.
- Le GUIDE gagne une étape 14, « Utiliser Libroubli avec un assistant IA ».
- La page d'accueil porte une image de partage, une adresse canonique et des données structurées. Le site publie `robots.txt` et `sitemap.xml`.
- `README.en.md` résume le projet en anglais.
- `CONTRIBUTING.md` explique comment signaler un courtier, corriger une fiche et proposer une modification. `CITATION.cff` indique comment citer le projet.
- Les plans de conception quittent `docs/`, que le site publie, pour le dossier `conception/`.

## v0.3.0 (29 décembre 2026)

Cette version suit un audit complet du projet. Elle rend le suivi de vos demandes plus sûr après l'envoi, et protège mieux les adresses du registre. Le registre garde 530 courtiers, dont 34 marqués fermés ou injoignables.

### Suivi des demandes

- Quand le registre corrige l'adresse d'un courtier qui ne vous a pas répondu, `libroubli envoyer` lui adresse une nouvelle demande. Avant, `libroubli relancer` écrivait à la nouvelle adresse « je vous ai demandé le… », alors que ce courtier n'avait rien reçu. C'était le cas d'arrests.org, de CoreLogic et de Mississippi People Records. L'historique note pour cela l'adresse du courtier à laquelle chaque lettre part : cette adresse figure déjà dans le registre public.
- `libroubli marquer ID non_envoyee` retire une demande confirmée par erreur. `libroubli envoyer` propose de nouveau la lettre.
- `libroubli marquer ID envoyee` note une démarche faite par formulaire et calcule son échéance. `statut`, `marquer` et `relancer` suivent alors ce courtier, et `relancer` rappelle l'adresse du formulaire à l'échéance.
- `libroubli statut` affiche une rubrique « À faire » : relance restée sans réponse, refus, action attendue de votre part. Elle donne l'adresse où porter plainte, celle de la CNIL pour un résident français.
- Après une relance, l'échéance tombe 14 jours plus tard. Avant, Libroubli recomptait un mois, ou 45 jours pour le CCPA, alors que la lettre laisse 8 jours ou 10 jours ouvrés. Vos relances déjà enregistrées gardent leur échéance.

### Lettres

- Le champ `pages` du profil range par courtier les pages qui vous affichent. La lettre adressée à ce courtier les cite, et lui seul les reçoit.
- Une lettre commune à plusieurs sites ne réunit plus que des courtiers du même pays et du même `vise_ue`. La loi citée vaut ainsi pour chacun. Aucun groupe du registre actuel ne change.

### Envoi

- Quand une lettre passe par le presse-papiers, le terminal rappelle de coller le texte avant d'envoyer. Sous Windows, toutes les lettres RGPD suivent ce chemin, et rien ne signalait que le brouillon s'ouvrait vide.
- `libroubli envoyer` prévient quand des fiches du registre datent de plus d'un an.

### Registre

- Kiwi Searches et PhoneNumberInfo.us passent en injoignables : leur domaine n'a aucun serveur de messagerie, vos lettres ne pouvaient pas arriver. Une résidente française qui accepte `people_search` a maintenant 159 lettres à envoyer.
- La CI lance le contrôle des contacts depuis la branche de base. Avant, une PR pouvait réécrire ce script et masquer une adresse qu'elle modifiait.
- Le contrôle signale au relecteur une adresse ou un formulaire dont le domaine ne figure pas dans les `domaines` de la fiche : il doit alors prouver le lien avec le courtier. Il lit ces domaines dans la branche de base et affiche toute modification du champ `domaines`.
- Le schéma refuse un `formulaire_url` qui ne commence pas par `http://` ou `https://` suivi d'un nom d'hôte.

### Documentation

- Le README et le GUIDE précisent que les droits 0600 du profil valent sous macOS et Linux. Sous Windows, le dossier utilisateur protège le fichier.
- Le README ne dit plus que chaque fiche porte sa date de vérification : pour une fiche importée et jamais relue, c'est la date du jeu de données Persprotect.

### Mise à jour

Depuis le dossier `libroubli` : `git pull`, puis `.venv/bin/pip install ./outil` (`.venv\Scripts\pip install .\outil` sous Windows). Votre profil et votre historique restent compatibles : Libroubli ajoute la colonne de l'adresse à la base à la première ouverture.

Libroubli ne connaît pas l'adresse à laquelle vos lettres d'avant cette version sont parties. Si vous aviez écrit à arrests.org avant la v0.2.0, à CoreLogic ou à Mississippi People Records avant la v0.2.1, votre lettre n'a pas atteint le courtier. Retirez la demande avec `libroubli marquer ID non_envoyee`, puis relancez `libroubli envoyer`.

Vous aviez écrit à Kiwi Searches ou à PhoneNumberInfo.us ? Votre lettre n'a pas pu arriver. Libroubli ne relance plus ces deux courtiers.

## v0.2.1 (29 décembre 2026)

Cette version met le registre à jour et corrige l'outil. Le registre passe à 530 courtiers, dont 32 marqués fermés ou injoignables.

### Registre

- Le registre ne fait plus écrire à `privacy@mississippi.org` pour Mississippi People Records : rien ne relie ce domaine au courtier (#41).
- Contrôle des 514 fiches le 29 décembre 2026 : 9 courtiers passent en fermés et 18 en injoignables. Libroubli ne leur écrit plus. Douze formulaires de retrait changent d'adresse, dix liens morts disparaissent et CoreLogic reçoit vos lettres à `privacy@cotality.com` (#41).
- 16 courtiers français et européens : Mediaposte, Societe.com, Kaspr, lemlist, Criteo, Numberly, Weborama, Adagio, Ogury, Leadfeeder, Cognism, Hunter, RocketReach, Snov.io, Pipl et Infobel (#31).
- 16 courtiers inscrits au registre californien : StackAdapt, Semasio, Evorra, Quadrant, LoopMe, Captify, Fifty, ID5, OnAudience, B.I Science, Media.net, Teads et Adsquare en `marketing`, Cision, LeadIQ et UpLead en `b2b_contacts` (#42).
- Chaque nouvelle fiche cite la page de confidentialité du courtier. Libroubli écrit aux catégories `marketing` et `b2b_contacts` si vous les acceptez.

### Lettres et délais

- Une lettre adressée à un réseau de courtiers qui partagent une adresse cite chaque nom une seule fois. Avant, la formule d'appel répétait le même nom autant de fois que le réseau compte de sites : 51 fois pour Arrests.org (#37).
- Libroubli compte 31 jours pour l'échéance RGPD, au lieu de 30. Pour une demande envoyée le 15 juillet, il proposait la relance le 15 août, dernier jour du délai légal. Vos demandes déjà enregistrées gardent leur échéance (#40).
- Le terminal nomme les courtiers qui exigent une adresse, un téléphone ou une ville que votre profil ne contient pas (#40).

### Corrections

- `python -m libroubli` lance l'outil sans passer par `libroubli.exe`. Sous Windows 11, le Contrôle intelligent des applications ou un antivirus peut bloquer ce lanceur que pip crée sans signature. Le GUIDE explique ce contournement (#36, #38, #39).
- Libroubli repose la question « Lettres envoyées ? » quand il ne comprend pas votre réponse, par exemple `toutes` ou `1-3`. Avant, il n'enregistrait rien et rouvrait au lancement suivant des lettres que vous aviez envoyées (#40).
- Libroubli refuse un prénom ou un nom vide et une adresse email mal formée, dans `init` et dans `profil.json` (#40).
- Libroubli affiche un message d'erreur à la place d'une trace Python si votre historique est abîmé, si votre profil n'est pas en UTF-8 ou si vous tapez Ctrl-D (#40).
- Après une migration du prototype, `marquer` accepte la référence de vos demandes d'accès (#40).
- Libroubli n'enregistre plus l'empreinte de l'adresse des courtiers. La même base contient leur identifiant en clair, et le registre public donne leur adresse (#40).
- La CI compare les emails et les formulaires de chaque fiche avant et après une PR. L'ancien contrôle laissait passer un formulaire modifié ou une clé YAML entre guillemets (#40).

### Documentation

- Le README, le GUIDE et la page d'accueil listent tous les articles que citent les lettres et renvoient aux modèles de courriers de la CNIL, à sa page de plainte et à l'extension `dereferencement` de son laboratoire d'innovation (#34).
- Ils précisent la langue des lettres : le français dépend de votre pays de résidence et de celui du courtier.
- Le GUIDE explique comment mettre Libroubli à jour.

### Merci

Merci à Nicolas Thomas (#37), à Zatop1962 (#36) et à extempo-h (#38).

### Mise à jour

Depuis le dossier `libroubli` : `git pull`, puis `.venv/bin/pip install ./outil` (`.venv\Scripts\pip install .\outil` sous Windows). Votre profil et votre historique restent compatibles. Si votre profil contient un nom vide ou une adresse email mal formée, Libroubli vous demande de le corriger.

Vous aviez écrit à Mississippi People Records ? Votre lettre est partie à `privacy@mississippi.org`, une adresse sans lien établi avec ce courtier. Elle contenait votre nom et votre adresse de contact.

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
