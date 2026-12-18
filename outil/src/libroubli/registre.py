"""Chargement du registre ouvert (courtiers, lois, autorités, modèles)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Courtier:
    id: str
    nom: str
    domaines: tuple[str, ...]
    pays: str
    categorie: str
    methode: str
    email: str | None
    formulaire_url: str | None
    groupe: str | None
    notes: str | None
    vise_ue: str = "inconnu"
    identifiants_requis: tuple[str, ...] = ()
    sante: str = "ok"

    @property
    def joignable(self) -> bool:
        """Faux si le courtier a fermé (`dead`) ou si son contact refuse les demandes
        (`blocked`) : Libroubli ne lui écrit pas."""
        return self.sante not in ("dead", "blocked")


@dataclass(frozen=True)
class Loi:
    id: str
    nom: str
    articles: tuple[str, ...]
    delai_jours: int
    prolongation_jours: int
    autorite_par_defaut: str | None
    langues: tuple[str, ...]


@dataclass(frozen=True)
class Autorite:
    id: str
    nom: str
    pays: str
    plainte_url: str


class Registre:
    def __init__(self, racine: Path, courtiers: dict[str, Courtier],
                 lois: dict[str, Loi], autorites: dict[str, Autorite]):
        self.racine = racine
        self.courtiers = courtiers
        self.lois = lois
        self.autorites = autorites

    def chemin_modele(self, loi_id: str, langue: str, type_: str) -> Path:
        return self.racine / "modeles" / loi_id / langue / f"{type_}.txt.j2"


# Le chargeur en C lit les 498 fiches trois fois plus vite que le chargeur Python.
_CHARGEUR_YAML = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

# Une seule adresse, sans virgule ni paramètre : une fiche piégée ne doit pas
# ajouter un destinataire au brouillon.
EMAIL_VALIDE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def _fiches(dossier: Path):
    for chemin in sorted(dossier.glob("*.yaml")):
        yield yaml.load(chemin.read_text(encoding="utf-8"), Loader=_CHARGEUR_YAML)


def _vise_ue(valeur) -> str:
    if valeur is None:
        return "inconnu"
    return str(valeur).lower()


def _courtier(d: dict) -> Courtier:
    email = d.get("email")
    if email is not None and not EMAIL_VALIDE.fullmatch(email):
        raise ValueError(f"Fiche {d['id']} : adresse email invalide ou multiple")
    return Courtier(
        id=d["id"], nom=d["nom"], domaines=tuple(d["domaines"]), pays=d["pays"],
        categorie=d["categorie"], methode=d["methode"], email=d.get("email"),
        formulaire_url=d.get("formulaire_url"), groupe=d.get("groupe"),
        notes=d.get("notes"), vise_ue=_vise_ue(d.get("vise_ue")),
        identifiants_requis=tuple(d.get("identifiants_requis") or ()),
        sante=d.get("sante") or "ok",
    )


def _loi(d: dict) -> Loi:
    return Loi(
        id=d["id"], nom=d["nom"], articles=tuple(d["articles"]),
        delai_jours=d["delai_jours"], prolongation_jours=d["prolongation_jours"],
        autorite_par_defaut=d["autorite_par_defaut"], langues=tuple(d["langues"]),
    )


def _autorite(d: dict) -> Autorite:
    return Autorite(id=d["id"], nom=d["nom"], pays=d["pays"], plainte_url=d["plainte_url"])


def charger_registre(racine: Path) -> Registre:
    racine = Path(racine)
    if not racine.is_dir():
        raise FileNotFoundError(f"Registre introuvable : {racine}")
    courtiers = {c.id: c for c in map(_courtier, _fiches(racine / "courtiers"))}
    lois = {x.id: x for x in map(_loi, _fiches(racine / "lois"))}
    autorites = {a.id: a for a in map(_autorite, _fiches(racine / "autorites"))}
    return Registre(racine, courtiers, lois, autorites)
