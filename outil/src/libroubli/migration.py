"""Reprise des fichiers du prototype (identite.json, sites.json, suivi.json)."""
from __future__ import annotations

import json
from datetime import date, timedelta
from itertools import islice
from pathlib import Path
from urllib.parse import urlsplit

import tldextract

from libroubli.juridiction import choisir
from libroubli.profil import Profil, ProfilInvalide, preparer_dossier, sauver_profil
from libroubli.registre import Courtier, Registre
from libroubli.stockage import Stockage

# Instantané de la PSL fourni avec le paquet : aucun accès réseau, aucun cache disque.
_EXTRACTEUR = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)

_STATUTS = {"envoyé": "envoyee", "relancé": "relancee",
            "effacé": "confirmee", "effacé (vérifié)": "confirmee"}


def domaine_de(url_ou_email: str) -> str:
    """Domaine enregistrable en minuscules ; l'hôte tel quel sans suffixe public connu."""
    brut = url_ou_email.strip()
    if "@" in brut:
        brut = brut.rsplit("@", 1)[1]
    resultat = _EXTRACTEUR(brut)
    if resultat.suffix and resultat.domain:
        domaine = f"{resultat.domain}.{resultat.suffix}"
    else:
        domaine = resultat.domain or resultat.suffix or brut
    domaine = domaine.lower()
    return domaine.removeprefix("www.")


def _lire(chemin: Path):
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise ProfilInvalide(f"{Path(chemin).name} : JSON illisible") from None


def _liste(valeur) -> list[str]:
    return [valeur] if isinstance(valeur, str) and valeur.strip() else []


def _profil(identite: dict, pays: str, etat: str | None) -> Profil:
    return Profil(
        etat_residence=etat,
        prenom=identite.get("prenom", ""), nom=identite.get("nom", ""),
        emails=_liste(identite.get("email")), pays_residence=pays,
        alias=list(identite.get("autres_noms") or []),
        telephones=_liste(identite.get("telephone")),
        adresses=_liste(identite.get("adresse")),
        ville=identite.get("ville") or None,
        conserver_domaines=list(identite.get("conserver_domaines") or []))


def _hote(valeur: str) -> str:
    brut = valeur.strip().lower()
    if "@" in brut:
        brut = brut.rsplit("@", 1)[1]
    brut = urlsplit(brut if "//" in brut else "//" + brut).hostname or brut
    return brut.removeprefix("www.")


def _courtier_du_site(site: dict, courtiers) -> Courtier | None:
    """Courtier dont un domaine égale l'hôte du site, sinon son domaine enregistrable
    (accepté s'il désigne un seul courtier)."""
    brut = next((site[c] for c in ("email", "formulaire", "domaine") if site.get(c)), None)
    if brut is None:
        return None
    hote = _hote(brut)
    exacts = _deux_premiers(c for c in courtiers if any(_hote(d) == hote for d in c.domaines))
    if exacts:
        return exacts[0] if len(exacts) == 1 else None
    base = domaine_de(brut)
    proches = _deux_premiers(
        c for c in courtiers if any(domaine_de(d) == base for d in c.domaines))
    return proches[0] if len(proches) == 1 else None


def _deux_premiers(candidats) -> list:
    """Au plus deux candidats : de quoi savoir s'il y en a un seul, sans parcourir
    le reste du registre après le deuxième."""
    return list(islice(candidats, 2))


def migrer(identite: Path, suivi: Path, sites: Path, registre: Registre,
           donnees: Path, pays: str, etat: str | None = None,
           non_reprises: list[str] | None = None) -> list[str]:
    """Écrit profil.json et l'historique dans `donnees`.
    Renvoie les noms des sites suivis absents du registre (ou ambigus). Les entrées
    sans statut connu ni date sont ajoutées à `non_reprises` si on la fournit."""
    profil = _profil(_lire(identite), pays, etat)
    courtiers = list(registre.courtiers.values())
    sites_par_nom = {s["nom"]: s for s in _lire(sites)}
    inconnus = []
    historique = []
    for nom, entree in _lire(suivi).items():
        statut = _STATUTS.get(entree.get("statut"))
        # `fait` écrit « effacé » avec la date `confirme` et sans `envoi`.
        depart = entree.get("envoi") or (entree.get("confirme") if statut == "confirmee" else None)
        if statut is None or not depart:
            if non_reprises is not None:
                non_reprises.append(nom)
            continue
        courtier = _courtier_du_site(sites_par_nom.get(nom, {}), courtiers)
        if courtier is None:
            inconnus.append(nom)
            continue
        envoi = date.fromisoformat(depart)
        relance = date.fromisoformat(entree["relance"]) if entree.get("relance") else None
        choix = choisir(profil, courtier, registre)
        historique.append((courtier.id, choix.loi_id, statut, envoi,
                           envoi + timedelta(days=choix.delai_jours), relance))
    preparer_dossier(donnees)
    sauver_profil(profil, donnees / "profil.json")
    with Stockage(donnees / "libroubli.sqlite") as st:
        for h in historique:
            st.importer_demande(*h)
    return inconnus
