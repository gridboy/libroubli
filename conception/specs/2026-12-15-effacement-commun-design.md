# Commun numérique d'effacement des données personnelles : conception

Date : 2026-12-15
Statut : brouillon à approuver
Point de départ : le prototype `effgga.py` + `detection.py` de ce dossier.

## 1. Intention

Toute personne doit pouvoir découvrir où ses données personnelles circulent sur Internet, en demander l'effacement en s'appuyant sur la loi qui la protège, puis vérifier que les sites ont obéi, sans payer un abonnement à un service privé (Incogni, DeleteMe : 8 à 15 € par mois).

Le projet est livré comme un commun numérique : code libre, registre des courtiers en données ouvertes, maintenu par une communauté. Le porteur l'utilise d'abord pour lui-même (résident français, profil pro LinkedIn et GitHub à conserver).

## 2. Public

- v0.x : personnes à l'aise avec un terminal (installation par `pipx`).
- v1 : grand public, via une interface web locale lancée par une commande ou une application.
- Contributeurs : bénévoles qui ajoutent ou corrigent des fiches de courtiers dans le registre, sans écrire de code.

Choix du concepteur, à confirmer : ligne de commande d'abord, interface web ensuite.

## 3. Objectifs, non-objectifs, anti-objectifs

Objectifs :
1. Couvrir les courtiers du monde entier connus d'un registre public, en commençant par l'Union européenne et les États-Unis.
2. Détecter les expositions propres à chaque utilisateur (recherche web, fuites, fiches des courtiers).
3. Choisir la base légale selon le pays de résidence de l'utilisateur et le pays du site.
4. Envoyer, suivre, relancer, vérifier, puis préparer la plainte auprès de l'autorité compétente.
5. Conserver ce que l'utilisateur veut garder (liste blanche : LinkedIn, GitHub, registres d'entreprises, sites désignés).

Non-objectifs (v1) :
- Lois hors UE, Royaume-Uni et États-Unis (Brésil LGPD, Canada PIPEDA, Japon APPI) : le format du registre les prévoit, aucun contenu en v1.
- Service hébergé multi-utilisateurs.
- Suppression de comptes sur les réseaux sociaux à la place de l'utilisateur : l'outil guide, l'utilisateur clique.
- Effacement des données sur les forums de pirates et les bases volées (aucun interlocuteur légal) : l'outil détecte et conseille.

Anti-objectifs (échec même si « ça marche ») :
- Envoyer une demande à un site qui n'avait pas les données de l'utilisateur, faute de validation : chaque lettre transmet des données personnelles.
- Envoi en masse qui fait bloquer le compte mail de l'utilisateur ou ressemble à du spam.
- Contourner un captcha, une vérification d'identité ou les conditions d'un site. L'outil passe la main à l'humain.
- Une donnée personnelle qui sort de la machine vers un tiers autre que le site visé ou les API choisies par l'utilisateur. Les journaux ne contiennent aucune donnée personnelle en clair.
- Promettre un résultat. L'outil affiche « bloqué » ou « inconnu », jamais un faux « propre ».

## 4. Cadre juridique

Le moteur de juridiction croise **le pays de résidence de l'utilisateur** et **le pays du responsable du traitement**.

| Résidence de l'utilisateur | Site dans l'UE / EEE | Site aux États-Unis | Site ailleurs |
|---|---|---|---|
| UE / EEE | RGPD | RGPD art. 3.2 (le site vise ou observe des personnes dans l'UE) + demande de retrait volontaire | RGPD art. 3.2 |
| Royaume-Uni | UK GDPR | UK GDPR art. 3.2 + retrait volontaire | UK GDPR art. 3.2 |
| Californie | CCPA/CPRA si le site y est soumis, sinon retrait volontaire | CCPA/CPRA (suppression, opposition à la vente) + Delete Act (portail DROP) | retrait volontaire |
| Autre État américain doté d'une loi | loi de l'État si applicable | loi de l'État (droit de suppression, 45 jours) | retrait volontaire |
| Autre État américain sans loi | retrait volontaire | retrait volontaire | retrait volontaire |

Contenu minimum par loi, stocké dans le registre (`lois/*.yaml`) :
- articles invoqués (RGPD : 17 effacement, 21 opposition, 19 notification aux destinataires, 15 accès en option, 12.3 délai) ;
- délai de réponse et prolongation (RGPD : 1 mois + 2 ; CCPA : 45 jours + 45) ;
- autorité de plainte et lien de dépôt (CNIL, ICO, autorités de chaque État membre, California Privacy Protection Agency, procureurs généraux des États) ;
- modèles de lettre par langue (fr, en en v1), de relance et de plainte.

Points établis lors de l'étude :
- California Delete Act : portail DROP de la California Privacy Protection Agency, une seule demande vérifiée pour tous les courtiers inscrits au registre californien ; traitement obligatoire depuis le 2026-08-01. Réservé aux résidents californiens. Ne couvre ni les courtiers non inscrits, ni certaines données tirées de registres publics : les retraits site par site restent utiles.
- Registres officiels de courtiers : Californie, Vermont, Texas, Oregon.
- Un non-résident des États-Unis n'a aucun droit américain : pour lui, la lettre invoque le RGPD (art. 3.2) et demande en plus un retrait volontaire, que la plupart des sites de recherche de personnes accordent à tous.

À vérifier par le constructeur, source officielle à l'appui, avant de figer les modèles : liste à jour des États dotés d'une loi générale de protection des données et leurs délais ; procédure DROP actuelle ; liste et adresses des autorités de protection de l'UE.

Hors champ : FCRA (rapports de solvabilité, enquêtes d'antécédents), qui suit d'autres procédures.

## 5. Étude des projets existants

| Projet | Licence | On reprend | Défaut |
|---|---|---|---|
| afaro-ai/afaro | MIT | fiches datées avec `source_url`, `verified_on`, capture ; étapes déclaratives ; `human_gate` pour captcha et identité ; aucune promesse de résultat | 12 courtiers, États-Unis seuls |
| stephenlthorn/auto-identity-remove | MIT | contrôle hebdomadaire des pages de retrait (ok, drifted, blocked, dead) en CI ; score d'exposition ; vérification après retrait ; plaintes générées ; import du registre californien | résolution de captcha payante (CapSolver) : refusé ; centré États-Unis (nom + État) |
| digisamroc/eraser | aucune | taxonomie des réponses : succès, formulaire requis, confirmation requise, refus, en attente, rebond, inconnu | aucune licence : idées seulement, aucun code ni donnée copiés |
| marc-shade/digital-footprint | MIT | schéma YAML par courtier, `search_url_pattern`, catégories ; « bloqué » distinct de « propre » | 4 courtiers vérifiables sur 50 |
| rlnunez/OpenOptOut | AGPL-3.0 | regroupement par maison mère ; suivi des confirmations par IMAP ; revérification contre la réapparition | lourd (PostgreSQL, Redis, gRPC) ; code non repris |
| jamessk22/Scrubbr | MIT | profils multiples, local d'abord, modèles GDPR/CCPA séparés | petit registre |
| Persprotect/data-broker-opt-out-list | CC BY 4.0 | 499 courtiers américains, 320 adresses : amorce du registre, avec attribution | États-Unis seuls |
| yaelwrites/BADBOOL | CC BY-NC-SA | lien depuis la documentation | clause non commerciale incompatible avec un commun ouvert : pas d'import |

Défauts communs, que la conception corrige :
1. Aucun moteur de juridiction : tout est écrit pour la loi californienne.
2. Registre enfermé dans le code de chaque outil : chacun refait le même travail.
3. Envoi à l'aveugle sans détection préalable ni validation des homonymes.
4. Données personnelles en clair dans un fichier de configuration.
5. Pas de liste blanche des sites à conserver.

## 6. Approches considérées

- A. Contribuer à OpenOptOut : base mûre, mais lourde à installer pour un particulier et gouvernance extérieure.
- **B. Projet propre en deux dépôts, registre + outil (retenue par le porteur)** : simple à installer, registre réutilisable par tous les outils, code repris sous licence compatible.
- C. Registre seul : durable, mais aucun outil pour le grand public.

Le porteur a choisi B en demandant de « reprendre ce qui est bon et reconcevoir ce qui fait défaut ».

## 7. Architecture

### 7.1 Dépôt `registre` (données ouvertes)

```
courtiers/<id>.yaml      une fiche par site
groupes/<id>.yaml        maisons mères et réseaux (une lettre par adresse)
lois/<id>.yaml           RGPD, UK-GDPR, CCPA, DELETE-ACT, lois d'États
modeles/<loi>/<langue>/  demande, relance, plainte
autorites/<id>.yaml      CNIL, ICO, CPPA…
schema/*.json            JSON Schema de chaque type
```

Fiche courtier (champs v1) : `id`, `nom`, `domaines[]`, `pays` (siège), `categorie` (people_search, marketing, b2b_contacts, background_check, image_search, aggregator, social, merchant, search_engine), `groupe`, `methode` (email, formulaire, portail, courrier), `email`, `formulaire_url`, `recherche_url` (gabarit `{prenom}`, `{nom}`, `{ville}`), `lois_reconnues[]`, `etapes[]` avec `human_gate`, `verification_identite`, `delai_constate_jours`, `source_url`, `verifie_le`, `sante` (ok, drifted, blocked, dead, n/a), `notes`.

CI du registre : validation de schéma à chaque contribution ; contrôle hebdomadaire de santé des pages (repris d'auto-identity-remove) qui ouvre un ticket quand une page meurt ou change.

Amorce : Persprotect (CC BY 4.0, attribution dans `CREDITS.md`), registres officiels de Californie et du Vermont, entrées européennes du prototype (Acxiom France, Lusha, Kaspr, ZoomInfo, Apollo), moteurs de recherche, services anti-pourriel français.

### 7.2 Dépôt `outil` (Python, installable par `pipx`)

| Module | Rôle |
|---|---|
| `profil` | identités, alias, plusieurs emails et une adresse de contact, liste blanche ; fichier chiffré au repos (v0.2) |
| `registre` | télécharge et met à jour le registre, vérifie la version du schéma |
| `juridiction` | choisit loi, modèle, langue et délai pour un couple (utilisateur, courtier) |
| `detection` | recherche web (SearXNG ou recherche guidée), fuites (API gratuite), consultation des `recherche_url` autorisées ; un site qui bloque donne « bloqué » |
| `validation` | file des détections à confirmer par l'utilisateur (homonymes, sites à conserver) |
| `lettres` | rend les modèles du registre ; une lettre par adresse de groupe |
| `envoi` | ouvre un brouillon par lettre dans la messagerie de l'utilisateur (`mailto:`, repli sur le presse-papiers pour les lettres longues) ; enregistre après confirmation ; plafond quotidien ; lots de 10 |
| `boite` | lecture IMAP des réponses ; classement selon la taxonomie d'eraser, motifs fr + en ; action demandée à l'utilisateur |
| `verification` | revisite les pages signalées ; détecte la réapparition |
| `escalade` | relance à échéance ; plainte pré-remplie pour l'autorité compétente ; l'utilisateur la dépose |
| `rapport` | tableau de bord, score d'exposition, notification système |
| `planif` | tâche hebdomadaire (launchd, systemd, Planificateur de tâches Windows) |

Stockage local : SQLite (historique des demandes, réponses, détections). Aucun serveur.

Interface : ligne de commande en v0.x ; interface web locale en v1 (serveur intégré sur `127.0.0.1`).

## 8. Cycle de vie d'une demande

`detecte → a_valider → validee → envoyee → (reponse classee) → confirmee | action_requise | refusee → verifiee | reapparue → relancee → plainte_preparee`

Chaque transition est datée. L'échéance légale vient de la loi choisie.

## 9. Licences

- Code de l'outil : EUPL-1.2 (licence libre de la Commission européenne, compatible avec AGPL et GPL).
- Registre et modèles : EUPL-1.2 aussi (décision du 16/12/2026 : une seule licence européenne pour tout le projet, à la place de ODbL 1.0 et CC BY-SA 4.0).
- Code repris de projets MIT : notices conservées.
- Aucun code d'OpenOptOut ni d'eraser.

## 10. Livraisons

1. v0.1 : registre amorcé (UE + États-Unis), outil en ligne de commande, juridiction RGPD + retrait volontaire + CCPA, envoi, relance, migration du prototype.
2. v0.2 : boîte de réception et classement, vérification, plaintes.
3. v0.3 : détection complète, score, planification.
4. v1.0 : interface web locale, guide d'installation pour non-techniciens, gouvernance de la communauté.

## 11. Décisions issues de la relecture

Réponses du porteur (2026-12-15) : 1, 2, 4, 5 et 7 validés ; 3 remplacé (aucune API payante) ; 7 complété (modèles repris des projets GitHub) ; 6 validé par défaut.

1. **Envoi préventif aux courtiers du registre.** Le porteur veut être effacé des courtiers américains sans attendre la détection. Un courtier inscrit au registre (catégories `people_search`, `marketing`, `b2b_contacts`, `background_check`, `image_search`) peut recevoir une demande sans détection, après un consentement explicite de l'utilisateur, par catégorie. L'anti-objectif 1 vise les sites découverts par la détection et absents du registre : ceux-là passent toujours par la validation.
2. **Pages de recherche des courtiers.** Aucune consultation automatique en v0.1. L'outil ouvre la page dans le navigateur de l'utilisateur, qui vérifie lui-même. La consultation automatique en v0.3 respectera les conditions de chaque site, indiquées dans sa fiche (`recherche_auto: autorisee | interdite | inconnue`).
3. **Aucune API payante.** Le porteur exclut Brave Search API et Have I Been Pwned (clé payante). La détection (v0.3) n'utilise que des sources gratuites : API gratuite de fuites par email (XposedOrNot, conditions et limites à vérifier par le constructeur), moteur de recherche SearXNG installé par l'utilisateur ou instance de son choix, et recherches guidées que l'utilisateur fait lui-même (Google « Results About You », moteurs classiques). Le prototype `detection.py` perd Brave et HIBP en migrant.
4. **Article 3.2 du RGPD.** La lettre à un site hors UE invoque le RGPD et demande aussi un retrait volontaire. La fiche porte `vise_ue: true | false | inconnu`. L'escalade prépare une plainte auprès d'une autorité européenne seulement si `vise_ue: true`.
5. **Un seul profil.** Le porteur demande « simple et efficace » : un profil, pas de foyer. Gérer les membres d'un foyer arrivera plus tard, avec les règles de consentement.
6. **Migration du prototype.** Elle couvre le code, l'historique d'envoi (`suivi.json`, dont les délais courent déjà) et les fiches choisies à la main. Chaque fiche reprend sa source chez le site lui-même (ex. Acxiom France : page acxiom.com), jamais chez BADBOOL.
7. **Modèles repris des projets GitHub.** Les lettres partent des modèles MIT de Scrubbr (`gdpr.txt`, `ccpa.txt`, `generic.txt`, `_identity.txt`) et de digital-footprint (`followup.j2`, `regulatory_complaint.j2`), notices MIT conservées dans `registre/modeles/NOTICE`. On reprend : référence `[ref]` dans l'objet pour rapprocher les réponses (v0.2), « ne m'obligez pas à créer un compte », « je demande pour moi-même, pas comme mandataire », bloc d'identité qui n'affiche que les champs remplis. Versions françaises écrites à partir du prototype.
9. **Adresse de contact trouvée par la détection** (relecture de sécurité du 2026-12-15) : l'outil ne retient d'office qu'une adresse du domaine du site. Une adresse d'un autre domaine exige une confirmation explicite de l'utilisateur, après un avertissement qui nomme ce domaine.
10. **Domaines** : calcul selon la Public Suffix List (`ancestry.co.uk`, pas `co.uk`).
8. **Champs transmis.** Une lettre contient par défaut le nom, les emails et les pages trouvées. Adresse, téléphone et alias partent seulement si la fiche du courtier les exige (`identifiants_requis`).

11. **Envoi par la messagerie personnelle** (décision du porteur) : aucun SMTP ni mot de passe dans l'outil. Lien `mailto:` par lettre, confirmation de l'utilisateur avant enregistrement.
12. **Plusieurs adresses email** (décision du porteur) : toutes citées dans les lettres ; une adresse de contact pour envoyer et recevoir les réponses.

## 12. Laissé au constructeur

Bibliothèques (gabarits, client IMAP, chiffrement), structure interne des modules, format exact du score, motifs du classement, choix du serveur web local, découpage des tâches et tests.

## 13. Questions ouvertes pour le porteur

- Nom du projet et des dépôts.
- Hébergement public : GitHub ou Codeberg ; organisation dédiée ou compte personnel.
- Gouvernance : qui valide les contributions au registre.
