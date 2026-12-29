"""Profil utilisateur : identité et préférences, stocké en JSON (mode 0600)."""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from urllib.parse import urlsplit

PAYS_UE = frozenset({
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU",
    "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE"})
PAYS_PRIS_EN_CHARGE = PAYS_UE | {"IS", "LI", "NO", "GB", "US", "CH"}


# Contrôle de forme seulement : la messagerie de l'utilisateur jugera du reste.
EMAIL_PLAUSIBLE = re.compile(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+")


class ProfilInvalide(ValueError):
    """Profil incorrect. Le message nomme le champ, jamais sa valeur."""


_CHAMPS_LISTES = ("emails", "alias", "telephones", "adresses",
                  "conserver_domaines", "consentement_categories")


def normaliser_hote(entree: str) -> str:
    """Hôte nu en minuscules : sans schéma, identifiants, chemin, requête, port,
    `www.` ni point final. Une entrée inexploitable devient une chaîne vide."""
    brut = entree.strip()
    if "://" not in brut:
        brut = "//" + brut
    try:
        hote = urlsplit(brut).hostname or ""
    except ValueError:
        return ""
    return hote.lower().rstrip(".").removeprefix("www.")


@dataclass
class Profil:
    prenom: str
    nom: str
    emails: list[str]
    pays_residence: str
    etat_residence: str | None = None
    alias: list[str] = field(default_factory=list)
    telephones: list[str] = field(default_factory=list)
    adresses: list[str] = field(default_factory=list)
    ville: str | None = None
    conserver_domaines: list[str] = field(default_factory=list)
    consentement_categories: list[str] = field(default_factory=list)
    email_contact: str = ""
    # Faux : les lettres ne citent que email_contact, pour ne pas révéler
    # les autres adresses à un courtier qui ne les connaît peut-être pas.
    citer_tous_emails: bool = False
    # Pages qui vous affichent, par id de courtier : seule la lettre de ce courtier les cite.
    pages: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for nom in ("prenom", "nom"):
            valeur = getattr(self, nom)
            if not isinstance(valeur, str) or not valeur.strip():
                raise ProfilInvalide(f"champ {nom} : texte non vide requis")
        for nom in _CHAMPS_LISTES:
            valeur = getattr(self, nom)
            if not isinstance(valeur, list) or not all(isinstance(v, str) for v in valeur):
                raise ProfilInvalide(f"champ {nom} : liste de chaînes attendue")
        if not isinstance(self.pages, dict) or not all(
                isinstance(k, str) and isinstance(v, list) and all(isinstance(u, str) for u in v)
                for k, v in self.pages.items()):
            raise ProfilInvalide("champ pages : objet « id de courtier » vers liste d'adresses attendu")
        self.conserver_domaines = [
            h for h in (normaliser_hote(d) for d in self.conserver_domaines) if h]
        if not isinstance(self.pays_residence, str):
            raise ProfilInvalide("champ pays_residence : code à 2 lettres attendu")
        self.pays_residence = self.pays_residence.strip().upper()
        if isinstance(self.etat_residence, str):
            self.etat_residence = self.etat_residence.strip().upper()
        if not isinstance(self.citer_tous_emails, bool):
            raise ProfilInvalide("champ citer_tous_emails : true ou false attendu")
        if not self.emails:
            raise ProfilInvalide("champ emails : au moins une adresse requise")
        if not all(EMAIL_PLAUSIBLE.fullmatch(e) for e in self.emails):
            raise ProfilInvalide("champ emails : adresse mal formée")
        if self.pays_residence not in PAYS_PRIS_EN_CHARGE:
            raise ProfilInvalide("champ pays_residence : pays non pris en charge")
        if self.pays_residence == "US" and not (
                isinstance(self.etat_residence, str) and len(self.etat_residence) == 2
                and self.etat_residence.isalpha()):
            raise ProfilInvalide(
                "champ etat_residence : code d'État à 2 lettres requis pour US")
        if not self.email_contact:
            self.email_contact = self.emails[0]
        elif self.email_contact not in self.emails:
            raise ProfilInvalide("champ email_contact : doit figurer dans emails")


def charger_profil(chemin: Path) -> Profil:
    try:
        donnees = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise ProfilInvalide("profil : JSON illisible") from None
    except UnicodeDecodeError:
        raise ProfilInvalide("profil : fichier à enregistrer en UTF-8") from None
    if not isinstance(donnees, dict):
        raise ProfilInvalide("profil : objet JSON attendu")
    connus = {f.name for f in fields(Profil)}
    inconnus = sorted(set(donnees) - connus)
    if inconnus:
        raise ProfilInvalide(f"champ inconnu : {', '.join(inconnus)}")
    for obligatoire in ("prenom", "nom", "emails", "pays_residence"):
        if obligatoire not in donnees:
            raise ProfilInvalide(f"champ {obligatoire} : manquant")
    return Profil(**donnees)


def sauver_profil(profil: Profil, chemin: Path) -> None:
    """Écrit le JSON en 0600, y compris sur un fichier existant (mode élargi à la main)."""
    contenu = json.dumps(asdict(profil), ensure_ascii=False, indent=2) + "\n"
    fd = os.open(chemin, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    # fdopen d'abord : le with ferme le descripteur même si chmod échoue.
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        if hasattr(os, "fchmod"):
            os.fchmod(f.fileno(), 0o600)
        else:
            os.chmod(chemin, 0o600)
        f.write(contenu)


def preparer_dossier(dossier: Path) -> None:
    """Crée le dossier de données en 0700 et resserre un dossier existant."""
    dossier.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(dossier, 0o700)
