"""Regroupement des courtiers par adresse email et rédaction des lettres."""
from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Literal

from jinja2 import FileSystemLoader, StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

from libroubli.juridiction import Choix, choisir
from libroubli.profil import Profil
from libroubli.registre import Courtier, Registre

_RGPD_FR = "Demande d'effacement de données personnelles (article 17 RGPD)"
_RGPD_EN = "GDPR Article 17 erasure request"
_CCPA_EN = "CCPA request to delete and opt out of sale/sharing"
_VOLONTAIRE_EN = "Request to remove my personal information"

_DEMANDES = {
    ("rgpd", "fr"): _RGPD_FR,
    ("rgpd", "en"): _RGPD_EN,
    ("ccpa", "en"): _CCPA_EN,
    ("volontaire", "en"): _VOLONTAIRE_EN,
}
_PREFIXE_RELANCE = {"fr": "RELANCE : ", "en": "REMINDER: "}
_ACCES = {
    ("rgpd", "fr"): "Demande d'accès aux données personnelles (article 15 RGPD)",
    ("rgpd", "en"): "GDPR Article 15 access request",
    ("ccpa", "en"): "CCPA request to know",
    ("volontaire", "en"): "Request for information about my personal data",
}

OBJETS: dict[tuple[str, str, str], str] = {}
for (_loi, _langue), _objet in _DEMANDES.items():
    OBJETS[(_loi, _langue, "demande")] = _objet
    OBJETS[(_loi, _langue, "relance")] = _PREFIXE_RELANCE[_langue] + _objet
    OBJETS[(_loi, _langue, "acces")] = _ACCES[(_loi, _langue)]


@dataclass(frozen=True)
class Lettre:
    destinataire: str
    objet: str
    corps: str
    courtier_ids: tuple[str, ...]
    choix: Choix
    ref: str


def regrouper(courtiers: Iterable[Courtier]) -> list[list[Courtier]]:
    """Un groupe par adresse email (casse ignorée), dans l'ordre de première apparition.
    Les courtiers sans email sont exclus. Le pays et `vise_ue` entrent dans la clé :
    la loi d'une lettre vaut ainsi pour tous ses courtiers."""
    groupes: dict[tuple, list[Courtier]] = {}
    for c in courtiers:
        if c.email:
            cle = (c.email.lower(), c.pays.split("-")[0], c.vise_ue)
            groupes.setdefault(cle, []).append(c)
    return list(groupes.values())


def rediger(profil: Profil, groupe: list[Courtier], registre: Registre,
            type_: Literal["demande", "relance", "acces"] = "demande",
            date_envoi: date | None = None, ref: str | None = None) -> Lettre:
    if not groupe:
        raise ValueError("groupe de courtiers vide")
    sans_email = [c.id for c in groupe if not c.email]
    if sans_email:
        raise ValueError(f"courtier sans email : {', '.join(sans_email)}")
    choix = choisir(profil, groupe[0], registre)
    ref = ref or secrets.token_hex(4)
    # Plainte annoncée seulement si le RGPD s'applique en propre au courtier.
    plainte = not choix.retrait_volontaire or groupe[0].vise_ue == "true"
    if not date_envoi:
        date_txt = ""
    elif choix.langue == "fr":
        date_txt = date_envoi.strftime("%d/%m/%Y")
    else:
        date_txt = date_envoi.isoformat()
    identifiants = sorted({i for c in groupe for i in c.identifiants_requis})
    # Bac à sable : un modèle venu d'une contribution n'accède ni à Python ni au système.
    env = SandboxedEnvironment(loader=FileSystemLoader(registre.racine / "modeles"),
                      undefined=StrictUndefined, keep_trailing_newline=True)
    corps = env.get_template(f"{choix.loi_id}/{choix.langue}/{type_}.txt.j2").render(
        profil=profil, courtiers=groupe,
        noms_courtiers=", ".join(dict.fromkeys(c.nom for c in groupe)),
        urls=list(dict.fromkeys(u for c in groupe for u in profil.pages.get(c.id, []))),
        date_envoi=date_txt, loi=registre.lois[choix.loi_id], choix=choix, ref=ref, plainte=plainte,
        identifiants_requis=identifiants)
    # Le bloc d'identité se termine par un saut de ligne : on évite la double ligne vide.
    corps = re.sub(r"\n{3,}", "\n\n", corps)
    objet = f"{OBJETS[(choix.loi_id, choix.langue, type_)]} [ref {ref}]"
    return Lettre(groupe[0].email, objet, corps, tuple(c.id for c in groupe), choix, ref)
