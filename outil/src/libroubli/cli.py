"""Ligne de commande : relie registre, profil, lettres, stockage et envoi."""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import os
import sqlite3
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import yaml

from libroubli.domaines import est_conserve
from libroubli.juridiction import PAYS_RGPD, choisir
from libroubli.envoi import (MessagerieIndisponible, MessagerieSysteme,
                             Ouverture, PressePapiersIndisponible, traiter_lot)
from libroubli.lettres import Lettre, regrouper, rediger
from libroubli.profil import (EMAIL_PLAUSIBLE, PAYS_PRIS_EN_CHARGE, Profil, ProfilInvalide,
                             charger_profil, preparer_dossier, sauver_profil)
from libroubli.registre import charger_registre
from libroubli.stockage import STATUTS, Stockage


class ConfigInvalide(Exception):
    """Profil, registre ou argument inutilisable (code de sortie 2)."""


def _erreur(message: str) -> None:
    print(message, file=sys.stderr)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="libroubli", description="Demandes d'effacement aux courtiers en données.")
    p.add_argument("--registre", type=Path,
                   help="dossier du registre (défaut : $LIBROUBLI_REGISTRE, sinon ./registre)")
    p.add_argument("--donnees", type=Path,
                   help="dossier des données (défaut : $LIBROUBLI_DONNEES, "
                        "sinon ~/.local/share/libroubli)")
    sub = p.add_subparsers(dest="commande", required=True)
    init = sub.add_parser("init", help="crée le profil")
    init.add_argument("--force", action="store_true", help="écrase un profil existant")
    ap = sub.add_parser("apercu", help="affiche les lettres sans rien envoyer")
    ap.add_argument("--courtier", metavar="ID")
    ap.add_argument("--categorie")
    for nom, aide in (("envoyer", "ouvre les brouillons dans votre messagerie"),
                      ("relancer", "relance les demandes sans réponse"),
                      ("verifier", "demande aux courtiers ce qu'ils détiennent encore")):
        s = sub.add_parser(nom, help=aide)
        s.add_argument("--confirmer", action="store_true",
                       help="ouvre vraiment les brouillons (sinon simulation)")
        s.add_argument("--max", type=int, default=50, metavar="N",
                       help="plafond de lettres par jour (défaut 50)")
        s.add_argument("--max-heure", type=int, default=20, metavar="N",
                       help="plafond de lettres sur 60 minutes glissantes (défaut 20)")
        s.add_argument("--json", action="store_true",
                       help="simulation au format JSON, sans le texte des lettres")
        if nom == "envoyer":
            s.add_argument("--categorie")
            s.add_argument("--vise-ue", action="store_true",
                           help="seulement les courtiers installés dans l'EEE ou qui visent "
                                "le public européen")
    m = sub.add_parser("marquer", help="change le statut d'une demande")
    m.add_argument("courtier_id", metavar="ID",
                   help="id du courtier, ou référence de la lettre (ex. 3f41f29a)")
    m.add_argument("statut", choices=(*STATUTS, "non_envoyee", "prolongee"),
                   help="non_envoyee retire la demande : la lettre sera proposée à nouveau ; "
                        "prolongee repousse l'échéance quand le courtier annonce un délai")
    st = sub.add_parser("statut", help="liste les demandes")
    st.add_argument("--json", action="store_true", help="sortie au format JSON")
    mg = sub.add_parser("migrer", help="reprend les fichiers du prototype")
    mg.add_argument("--depuis", type=Path, required=True, metavar="DIR",
                    help="dossier contenant identite.json, sites.json et suivi.json")
    mg.add_argument("--pays", required=True, metavar="XX", help="pays de résidence (ex. FR)")
    mg.add_argument("--etat", metavar="XX", help="État américain à 2 lettres (requis pour --pays US)")
    mg.add_argument("--force", action="store_true", help="écrase un profil existant")
    return p


def _dossier_donnees(args) -> Path:
    if args.donnees:
        return args.donnees
    return Path(os.environ.get("LIBROUBLI_DONNEES") or "~/.local/share/libroubli").expanduser()


def _registre(args):
    racine = args.registre or Path(os.environ.get("LIBROUBLI_REGISTRE") or "registre")
    try:
        return charger_registre(racine)
    except FileNotFoundError:
        raise ConfigInvalide(f"Registre introuvable ({racine}). Lancez la commande depuis le "
                             "dossier libroubli, ou indiquez --registre.") from None
    except ValueError as e:  # message du registre public : id de fiche, aucune donnée perso
        raise ConfigInvalide(f"Registre inutilisable ({racine}) : {e}") from None
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as e:
        raise ConfigInvalide(f"Registre inutilisable ({racine}) : {type(e).__name__}") from None


def _profil(donnees: Path) -> Profil:
    chemin = donnees / "profil.json"
    if not chemin.exists():
        raise ConfigInvalide("Profil introuvable. Lancez « libroubli init » pour le créer.")
    try:
        return charger_profil(chemin)
    except ProfilInvalide as e:
        raise ConfigInvalide(f"Profil invalide : {e}") from None


_RAISON_INJOIGNABLE = {"dead": "courtier fermé", "blocked": "contact injoignable"}


def _injoignable(c) -> bool:
    """Affiche et signale un courtier que le registre marque fermé ou injoignable."""
    if c.joignable:
        return False
    print(f"Ignoré : {c.nom} ({_RAISON_INJOIGNABLE[c.sante]}, voir sa fiche)")
    return True


def _lie_a_l_europe(c) -> bool:
    """Courtier installé dans l'EEE, ou dont la fiche établit qu'il vise le public européen."""
    return c.pays.split("-")[0] in PAYS_RGPD or c.vise_ue == "true"


def _selection(profil, registre, categorie=None, stockage=None, courtier_id=None, email_seul=True,
               vise_ue=False):
    """Courtiers visés ; affiche les courtiers conservés. Aucun consentement : liste vide."""
    if courtier_id:
        if courtier_id not in registre.courtiers:
            raise ConfigInvalide(f"Courtier inconnu : {courtier_id}")
        candidats = [registre.courtiers[courtier_id]]
    else:
        candidats = list(registre.courtiers.values())
    if not courtier_id and not profil.consentement_categories:
        print("Aucune catégorie de courtiers n'est consentie : rien ne sera préparé.\n"
              "Lancez « libroubli init » ou ajoutez des catégories à "
              "consentement_categories dans profil.json.")
        return []
    retenus = []
    for c in candidats:
        if categorie and c.categorie != categorie:
            continue
        if not courtier_id and c.categorie not in profil.consentement_categories:
            continue
        if email_seul and c.methode != "email":
            continue
        if vise_ue and not _lie_a_l_europe(c):
            continue
        if est_conserve(c, profil.conserver_domaines):
            print(f"Conservé : {c.nom}")
            continue
        if _injoignable(c):
            continue
        if stockage is not None and stockage.deja_demande(c.id, c.email):
            continue
        retenus.append(c)
    return retenus


_CHAMP_EXIGE = {"adresse": "adresses", "telephone": "telephones", "ville": "ville"}


def _avertir_identifiants(profil, courtiers) -> None:
    """Un alias absent est normal ; les autres données exigées manquent vraiment."""
    for c in courtiers:
        absents = [champ for exige, champ in _CHAMP_EXIGE.items()
                   if exige in c.identifiants_requis and not getattr(profil, champ)]
        if absents:
            print(f"{c.nom} exige des données absentes de votre profil : "
                  f"{', '.join(absents)}. Ajoutez-les à profil.json.")


def _lettres(profil, registre, courtiers, **kw) -> list[Lettre]:
    _avertir_identifiants(profil, courtiers)
    return [rediger(profil, g, registre, **kw) for g in regrouper(courtiers)]


def _lettres_de_suivi(profil, registre, courtiers, stockees, type_) -> list[Lettre]:
    """Relances et demandes d'accès : une lettre par (adresse, date, référence), pour
    que chaque lettre cite la demande d'origine de tous ses courtiers."""
    _avertir_identifiants(profil, courtiers)
    groupes: dict[tuple, list] = {}
    for g in regrouper(courtiers):
        for c in g:
            d = stockees[c.id]
            groupes.setdefault((g[0].email.lower(), d["envoyee_le"], d["ref"]), []).append(c)
    return [rediger(profil, g, registre, type_=type_,
                    date_envoi=date.fromisoformat(envoyee_le), ref=ref)
            for (_, envoyee_le, ref), g in groupes.items()]


def _confirmer_interactif(lot: list[Ouverture]) -> set[int]:
    if any(o.corps_copie for o in lot):
        # Sans ce rappel, un brouillon ouvert vide part tel quel.
        print("Le brouillon s'ouvre vide : le texte de la lettre est dans le presse-papiers. "
              "Collez-le dans le message avant d'envoyer.")
    for i, o in enumerate(lot, 1):
        print(f"  {i}. {o.lettre.destinataire} — {o.lettre.objet}")
    numeros = {str(i): i - 1 for i in range(1, len(lot) + 1)}
    while True:
        reponse = input("Lettres envoyées ? numéros séparés par des virgules, "
                        "t = toutes, vide = aucune : ").strip().lower()
        if reponse == "t":
            return set(numeros.values())
        jetons = [j.strip() for j in reponse.split(",") if j.strip()]
        invalides = [j for j in jetons if j not in numeros]
        if not invalides:
            return {numeros[j] for j in jetons}
        # Une réponse mal lue ferait rouvrir des lettres déjà parties.
        _erreur(f"Réponse non comprise : {', '.join(invalides)}. Rien n'est enregistré, "
                "répondez à nouveau.")


def _ecrire_json(args, donnees) -> None:
    """Écrit sur la vraie sortie standard : en mode JSON, `main` envoie les messages
    destinés aux humains sur la sortie d'erreur."""
    print(json.dumps(donnees, ensure_ascii=False, indent=2), file=args.sortie)


def _lancer_lot(args, profil, stockage, lettres, relance=False, acces=False) -> int:
    if args.json:
        if args.confirmer:
            raise ConfigInvalide("--json ne s'emploie qu'en simulation, sans --confirmer.")
        # Ni corps ni identité : un programme qui lit cette sortie n'apprend pas qui vous êtes.
        _ecrire_json(args, {"simulation": True, "lettres": [
            {"destinataire": l.destinataire, "objet": l.objet, "loi": l.choix.loi_id,
             "langue": l.choix.langue, "courtiers": list(l.courtier_ids)} for l in lettres]})
        return 0
    if not lettres:
        print("Aucune lettre à envoyer.")
        return 0
    autres = len(profil.emails) - 1
    if autres and not profil.citer_tous_emails:
        reste = "votre autre adresse" if autres == 1 else f"vos {autres} autres adresses"
        print(f"Les lettres citent seulement {profil.email_contact}, pas {reste}. "
              "Mettez citer_tous_emails à true dans profil.json pour les citer.")
    if not args.confirmer:
        print(f"{len(lettres)} lettre(s) prévue(s) :")
        for lettre in lettres:
            noms = ", ".join(lettre.courtier_ids)
            print(f"- {lettre.destinataire} | {lettre.objet} | {noms}")
        print("Simulation : ajoutez --confirmer pour ouvrir les brouillons.")
        return 0
    # La simulation a déjà montré la liste : ici, seulement le lot qui s'ouvre.
    print(f"{len(lettres)} lettre(s) prévue(s), {args.max} au plus aujourd'hui "
          f"et {args.max_heure} au plus par heure.")
    print(f"Envoyez depuis {profil.email_contact}")
    bilan = traiter_lot(lettres, stockage, MessagerieSysteme(), _confirmer_interactif,
                        date.today(), max_par_jour=args.max, relance=relance, acces=acces,
                        max_par_heure=args.max_heure)
    print(f"Bilan : {bilan.confirmees} confirmée(s), "
          f"{bilan.non_confirmees} non confirmée(s), {bilan.restantes} restante(s).")
    if bilan.reprise:
        print(f"Plafond horaire atteint : relancez la commande après "
              f"{bilan.reprise:%H:%M} pour continuer.")
    return 0


def _cmd_init(args, donnees: Path) -> int:
    chemin = donnees / "profil.json"
    if chemin.exists() and not args.force:
        raise ConfigInvalide(f"Un profil existe déjà ({chemin}). Utilisez --force pour l'écraser.")
    registre = _registre(args)
    while not (prenom := input("Prénom : ").strip()):
        _erreur("Indiquez votre prénom.")
    while not (nom := input("Nom : ").strip()):
        _erreur("Indiquez votre nom.")
    emails: list[str] = []
    while not emails:
        emails = [e.strip() for e in
                  input("Adresses email (séparées par des virgules) : ").split(",")
                  if e.strip()]
        if not emails:
            _erreur("Indiquez au moins une adresse email.")
        elif not all(EMAIL_PLAUSIBLE.fullmatch(e) for e in emails):
            _erreur("Adresse email mal formée. Exemple attendu : nom@exemple.fr")
            emails = []
    while True:
        contact = input(f"Email d'envoi et de réponse [{emails[0]}] : ").strip() or emails[0]
        if contact in emails:
            break
        _erreur("Choisissez une des adresses email saisies plus haut.")
    while True:
        pays = input("Pays de résidence (code ISO, ex. FR) : ").strip().upper()
        if pays in PAYS_PRIS_EN_CHARGE:
            break
        _erreur("Code pays à 2 lettres attendu, parmi les pays pris en charge "
                "(UE, EEE, GB, CH, US).")
    etat = None
    while pays == "US":
        etat = input("État (2 lettres) : ").strip().upper()
        if len(etat) == 2 and etat.isalpha():
            break
        _erreur("Code d'État à 2 lettres attendu, ex. CA.")
    nb = Counter(c.categorie for c in registre.courtiers.values())
    consentement = [
        cat for cat in sorted(nb)
        if input(f"Contacter sans détection les courtiers de la catégorie {cat} "
                 f"({nb[cat]} courtier{'s' if nb[cat] > 1 else ''}) ? [o/N] ").strip().lower() in ("o", "oui")]
    try:
        profil = Profil(prenom=prenom, nom=nom, emails=emails, pays_residence=pays,
                        etat_residence=etat, consentement_categories=consentement,
                        email_contact=contact)
    except ProfilInvalide as e:
        raise ConfigInvalide(f"Profil invalide : {e}") from None
    preparer_dossier(donnees)
    sauver_profil(profil, chemin)
    print(f"Profil écrit : {chemin}")
    return 0


def _cmd_apercu(args, donnees: Path) -> int:
    registre, profil = _registre(args), _profil(donnees)
    courtiers = _selection(profil, registre, args.categorie, courtier_id=args.courtier,
                           email_seul=False)
    _avertir_identifiants(profil, courtiers)
    for c in courtiers:
        if c.email:
            lettre = rediger(profil, [c], registre)
            print(f"=== {c.nom} -> {lettre.destinataire}\nObjet : {lettre.objet}\n\n{lettre.corps}")
        else:
            lettre = rediger(profil, [dataclasses.replace(c, email="formulaire")], registre)
            print(f"=== {c.nom} (formulaire, à remplir vous-même)\n"
                  f"URL : {c.formulaire_url}\nTexte à coller :\n\n{lettre.corps}")
    return 0


_FICHE_PERIMEE = timedelta(days=365)


def _perimee(c, aujourdhui: date) -> bool:
    try:
        return date.fromisoformat(c.verifie_le[:10]) < aujourdhui - _FICHE_PERIMEE
    except ValueError:
        return False


def _cmd_envoyer(args, donnees: Path) -> int:
    registre, profil = _registre(args), _profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        courtiers = _selection(profil, registre, args.categorie, st, vise_ue=args.vise_ue)
        sans_lien = sum(not _lie_a_l_europe(c) for c in courtiers)
        if sans_lien and profil.pays_residence in PAYS_RGPD:
            print(f"{sans_lien} courtier(s) retenu(s) sont installés hors de l'EEE, sans lien "
                  "établi avec le public européen : ils ne vous connaissent peut-être pas, et "
                  "votre lettre leur apprend votre nom. Ajoutez --vise-ue pour les écarter.")
        perimees = sum(_perimee(c, date.today()) for c in courtiers)
        if perimees:
            print(f"{perimees} fiche(s) du registre datent de plus d'un an : une adresse a pu "
                  "changer. Mettez Libroubli à jour (git pull) avant d'envoyer.")
        return _lancer_lot(args, profil, st, _lettres(profil, registre, courtiers))


def _cmd_suivi(args, donnees: Path) -> int:
    """`relancer` : demandes sans réponse. `verifier` : demande d'accès (article 15 RGPD,
    right to know CCPA) après un effacement confirmé ou une relance sans réponse."""
    acces = args.commande == "verifier"
    registre, profil = _registre(args), _profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        stockees = {d["courtier_id"]: d for d in st.demandes()}
        courtiers = []
        for i in (st.a_verifier if acces else st.a_relancer)(date.today()):
            c = registre.courtiers.get(i)
            if c is None:
                print(f"Ignoré : {i} (absent du registre)")
            elif c.methode != "email":
                print(f"{c.nom} : échéance dépassée. Ce courtier passe par un formulaire, "
                      f"refaites la démarche vous-même : {c.formulaire_url}")
            elif not st.deja_demande(i, c.email):
                print(f"{c.nom} : le registre a corrigé son adresse depuis votre envoi. "
                      "Lancez « libroubli envoyer » pour lui adresser une nouvelle demande.")
            elif est_conserve(c, profil.conserver_domaines):
                print(f"Conservé : {c.nom}")
            elif not _injoignable(c):
                courtiers.append(c)
        lettres = _lettres_de_suivi(profil, registre, courtiers, stockees,
                                    "acces" if acces else "relance")
        return _lancer_lot(args, profil, st, lettres, relance=not acces, acces=acces)


def _base(donnees: Path) -> Path:
    """Chemin de la base, qui doit exister : évite de la créer en lecture seule."""
    chemin = donnees / "libroubli.sqlite"
    if not chemin.exists():
        raise ConfigInvalide("Aucune donnée trouvée. Lancez « libroubli init » puis "
                             "« libroubli envoyer ».")
    return chemin


def _noter_formulaire(args, donnees: Path, cle: str) -> bool:
    """Ouvre le suivi d'une démarche faite par formulaire : `marquer ID envoyee` sur un
    courtier sans contact par email crée la demande, datée d'aujourd'hui."""
    if args.statut != "envoyee" or not (donnees / "profil.json").exists():
        return False
    registre = _registre(args)
    c = registre.courtiers.get(cle)
    if c is None or c.methode == "email":
        return False
    choix = choisir(_profil(donnees), c, registre)
    jour = date.today()
    with Stockage(donnees / "libroubli.sqlite") as st:
        st.importer_demande(c.id, choix.loi_id, "envoyee", jour,
                            jour + timedelta(days=choix.delai_jours))
    print(f"{c.id} : démarche par formulaire notée, échéance le "
          f"{jour + timedelta(days=choix.delai_jours):%d/%m/%Y}")
    return True


def _cmd_marquer(args, donnees: Path) -> int:
    cle = args.courtier_id.strip()
    # Référence de la lettre, telle qu'elle figure dans l'objet : « [ref 3f41f29a] ».
    ref = cle.removeprefix("[").removesuffix("]").removeprefix("ref").strip()
    if not (donnees / "libroubli.sqlite").exists():
        if _noter_formulaire(args, donnees, cle):
            return 0
        _base(donnees)
    if args.statut == "prolongee":
        jours = {loi.id: loi.prolongation_jours for loi in _registre(args).lois.values()}
        with Stockage(donnees / "libroubli.sqlite") as st:
            connues = {d["courtier_id"] for d in st.demandes() if cle in (d["courtier_id"], d["ref"])
                       or ref == d["ref"]}
            prolongees = st.prolonger(cle, jours) or st.prolonger(ref, jours)
        if not connues:
            raise ConfigInvalide(f"Aucune demande pour : {cle}")
        for i, echeance in prolongees:
            print(f"{i} : échéance repoussée au {echeance}")
        for i in sorted(connues - {i for i, _ in prolongees}):
            print(f"{i} : la loi de cette demande ne prévoit pas de prolongation")
        return 0
    with Stockage(donnees / "libroubli.sqlite") as st:
        if args.statut == "non_envoyee":
            ids = st.supprimer(cle) or st.supprimer(ref)
        else:
            try:
                st.changer_statut(cle, args.statut)
                ids = [cle]
            except KeyError:
                ids = st.changer_statut_par_ref(ref, args.statut)
    if not ids:
        if _noter_formulaire(args, donnees, cle):
            return 0
        raise ConfigInvalide(f"Aucune demande pour : {cle}")
    for i in ids:
        if args.statut == "non_envoyee":
            print(f"{i} : demande retirée, « libroubli envoyer » proposera de nouveau la lettre")
        else:
            print(f"{i} : {args.statut}")
    return 0


_AUTORITES_UE = "https://www.edpb.europa.eu/about-edpb/about-edpb/members_fr"


def _plainte(args, donnees: Path):
    """Fonction loi_id -> adresse de plainte, ou None. Le registre et le profil sont
    facultatifs ici : `statut` doit s'afficher sans eux."""
    try:
        registre, profil = _registre(args), _profil(donnees)
    except ConfigInvalide:
        return lambda loi_id: None

    def url(loi_id: str) -> str | None:
        loi = registre.lois.get(loi_id)
        if loi is None or loi.autorite_par_defaut is None:
            return None
        if loi_id == "rgpd" and profil.pays_residence != "FR":
            return _AUTORITES_UE
        autorite = registre.autorites.get(loi.autorite_par_defaut)
        return autorite.plainte_url if autorite else None
    return url


def _suites(lignes: list[dict], plainte, aujourdhui: str) -> list[str]:
    """Ce qu'il reste à faire pour les demandes bloquées."""
    suites = []
    for d in lignes:
        url = plainte(d["loi_id"])
        recours = f" Plainte possible : {url}" if url else ""
        if d["statut"] == "relancee" and d["echeance"] < aujourdhui:
            suites.append(f"- {d['courtier_id']} : relance sans réponse depuis le "
                          f"{d['echeance']}.{recours}")
        elif d["statut"] == "refusee":
            suites.append(f"- {d['courtier_id']} : refus. Demandez-en le motif s'il manque."
                          f"{recours}")
        elif d["statut"] == "action_requise":
            suites.append(f"- {d['courtier_id']} : le courtier attend une action de votre part. "
                          "Une fois faite, remettez la demande à « envoyee ».")
    return suites


def _cmd_statut(args, donnees: Path) -> int:
    with Stockage(_base(donnees)) as st:
        lignes = st.demandes()
    if args.json:
        suites = _suites(lignes, _plainte(args, donnees), date.today().isoformat())
        _ecrire_json(args, {"demandes": lignes, "a_faire": [s.removeprefix("- ") for s in suites]})
        return 0
    if not lignes:
        print("Aucune demande enregistrée.")
        return 0
    entete = ("courtier", "loi", "statut", "envoyée le", "échéance", "accès demandé le")
    rows = [entete] + [(d["courtier_id"], d["loi_id"], d["statut"], d["envoyee_le"],
                        d["echeance"], d["acces_le"] or "") for d in lignes]
    largeurs = [max(len(r[i]) for r in rows) for i in range(len(entete))]
    for r in rows:
        print("  ".join(v.ljust(w) for v, w in zip(r, largeurs)).rstrip())
    suites = _suites(lignes, _plainte(args, donnees), date.today().isoformat())
    if suites:
        print("\nÀ faire :\n" + "\n".join(suites))
    return 0


def _cmd_migrer(args, donnees: Path) -> int:
    from libroubli.migration import migrer  # charge tldextract, lent et inutile ailleurs
    chemin = donnees / "profil.json"
    if chemin.exists() and not args.force:
        raise ConfigInvalide(f"Un profil existe déjà ({chemin}). Utilisez --force pour l'écraser.")
    pays = args.pays.strip().upper()
    etat = args.etat.strip().upper() if args.etat else None
    if pays == "US" and not etat:
        raise ConfigInvalide("--etat est requis avec --pays US (code d'État à 2 lettres).")
    registre = _registre(args)
    source = args.depuis
    non_reprises: list[str] = []
    try:
        inconnus = migrer(source / "identite.json", source / "suivi.json",
                          source / "sites.json", registre, donnees, pays, etat, non_reprises)
    except FileNotFoundError as e:
        raise ConfigInvalide(f"Fichier du prototype introuvable : {Path(e.filename).name}") from None
    except ProfilInvalide as e:
        raise ConfigInvalide(f"Migration impossible : {e}") from None
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise ConfigInvalide("Migration impossible : identite.json, sites.json ou suivi.json "
                             f"est incomplet ou mal formé ({type(e).__name__}).") from None
    with Stockage(donnees / "libroubli.sqlite") as st:
        nb = len(st.demandes())
    categories = sorted({c.categorie for c in registre.courtiers.values()})
    print(f"Profil écrit : {chemin}")
    print(f"{nb} demande(s) reprise(s) dans l'historique.")
    if inconnus:
        print(f"{len(inconnus)} site(s) absent(s) du registre, non repris : {', '.join(inconnus)}")
    if non_reprises:
        print(f"{len(non_reprises)} entrée(s) non reprise(s) (date ou statut manquant) : "
              f"{', '.join(non_reprises)}")
    print("Aucune catégorie de courtiers n'est consentie. Ajoutez les catégories de votre choix "
          f"à consentement_categories dans {chemin}.\n"
          f"Catégories disponibles : {', '.join(categories)}")
    return 0


_COMMANDES = {"init": _cmd_init, "apercu": _cmd_apercu, "envoyer": _cmd_envoyer,
              "relancer": _cmd_suivi, "verifier": _cmd_suivi, "marquer": _cmd_marquer,
              "statut": _cmd_statut, "migrer": _cmd_migrer}


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    donnees = _dossier_donnees(args)
    args.sortie = sys.stdout
    try:
        if getattr(args, "json", False):
            # La sortie standard ne porte que le JSON.
            with contextlib.redirect_stdout(sys.stderr):
                return _COMMANDES[args.commande](args, donnees)
        return _COMMANDES[args.commande](args, donnees)
    except ConfigInvalide as e:
        _erreur(str(e))
        return 2
    except PressePapiersIndisponible as e:
        _erreur(f"Presse-papiers indisponible : {e}\nInstallez pbcopy, wl-copy ou xclip "
                "pour les lettres trop longues pour un lien.")
        return 1
    except MessagerieIndisponible as e:
        _erreur(f"Messagerie indisponible : {e}\nConfigurez un client mail par défaut.")
        return 1
    except sqlite3.Error as e:
        _erreur(f"Historique inutilisable ({donnees / 'libroubli.sqlite'}) : {e}")
        return 1
    except (KeyboardInterrupt, EOFError):
        _erreur("Interrompu.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
