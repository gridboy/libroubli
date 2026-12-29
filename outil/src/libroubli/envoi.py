"""Ouverture des brouillons dans la messagerie de l'utilisateur.

Rien n'est envoyé par l'outil : chaque lettre devient un lien mailto: ouvert
dans le client mail, l'utilisateur clique sur Envoyer puis indique ce qui est parti."""
from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable, Protocol
from urllib.parse import quote

from libroubli.lettres import Lettre
from libroubli.stockage import Stockage

LONGUEUR_WINDOWS = 1800  # ShellExecute et Outlook tronquent vers 2048 caractères
LONGUEUR_AUTRES = 8000


def longueur_max_mailto() -> int:
    """Longueur maximale d'un lien mailto: avant de passer par le presse-papiers.

    `LIBROUBLI_MAILTO_MAX` (entier positif) l'emporte ; sinon 1800 sous Windows, 8000 ailleurs."""
    try:
        valeur = int(os.environ.get("LIBROUBLI_MAILTO_MAX", ""))
    except ValueError:
        valeur = 0
    if valeur > 0:
        return valeur
    return LONGUEUR_WINDOWS if sys.platform == "win32" else LONGUEUR_AUTRES

_COMMANDES_PRESSE_PAPIERS = (
    ["pbcopy"],
    ["clip"],
    ["wl-copy"],
    ["xclip", "-selection", "clipboard"],
)


class PressePapiersIndisponible(RuntimeError):
    pass


class MessagerieIndisponible(RuntimeError):
    pass


def lien_mailto(lettre: Lettre, avec_corps: bool = True) -> str:
    lien = (f"mailto:{quote(lettre.destinataire, safe='@')}"
            f"?subject={quote(lettre.objet, safe='')}")
    if avec_corps:
        corps = lettre.corps.replace("\r\n", "\n").replace("\n", "\r\n")
        lien += f"&body={quote(corps, safe='')}"
    return lien


@dataclass(frozen=True)
class Ouverture:
    lettre: Lettre
    lien: str
    corps_copie: bool


class Messagerie(Protocol):
    def ouvrir(self, lien: str) -> None: ...
    def copier(self, texte: str) -> None: ...


class MessagerieSysteme:
    def ouvrir(self, lien: str) -> None:
        if not webbrowser.open(lien):
            raise MessagerieIndisponible(
                "Aucun client de messagerie n'a pu être ouvert.")

    def copier(self, texte: str) -> None:
        for commande in _COMMANDES_PRESSE_PAPIERS:
            # clip.exe lit son entrée en UTF-16LE ; les autres outils en UTF-8.
            donnees = texte.encode("utf-16-le" if commande[0] == "clip" else "utf-8")
            try:
                subprocess.run(commande, input=donnees, check=True)
                return
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue
        raise PressePapiersIndisponible(
            "Aucune commande de presse-papiers disponible "
            "(pbcopy, clip, wl-copy, xclip).")


def preparer(lettre: Lettre, longueur_max: int | None = None) -> Ouverture:
    if longueur_max is None:
        longueur_max = longueur_max_mailto()
    complet = lien_mailto(lettre)
    if len(complet) <= longueur_max:
        return Ouverture(lettre, complet, False)
    return Ouverture(lettre, lien_mailto(lettre, avec_corps=False), True)


@dataclass
class Bilan:
    confirmees: int
    non_confirmees: int
    restantes: int
    # Heure à partir de laquelle le plafond horaire libère une nouvelle lettre,
    # quand c'est lui qui a arrêté l'envoi.
    reprise: datetime | None = None


_HEURE = timedelta(hours=1)


def traiter_lot(lettres: list[Lettre], stockage: Stockage, messagerie: Messagerie,
                confirmer: Callable[[list[Ouverture]], set[int]], aujourdhui: date,
                max_par_jour: int = 50, taille_lot: int = 10,
                relance: bool = False, longueur_max: int | None = None,
                acces: bool = False, max_par_heure: int | None = None,
                horloge: Callable[[], datetime] = datetime.now) -> Bilan:
    """Ouvre les brouillons par lots, puis n'enregistre que les lettres confirmées.

    Hors relance et accès, les lettres dont tous les courtiers ont déjà une demande
    sont ignorées. Les lettres trop longues pour un lien sont ouvertes une à une.

    `max_par_heure` limite les envois confirmés sur 60 minutes glissantes : certains
    hébergeurs (OVH, mutualisés) refusent l'expéditeur au-delà d'une cadence."""
    if longueur_max is None:
        longueur_max = longueur_max_mailto()
    if not relance and not acces:
        lettres = [l for l in lettres
                   if not all(stockage.deja_demande(c, l.destinataire) for c in l.courtier_ids)]
    marge = max(0, max_par_jour - stockage.envois_du_jour(aujourdhui))
    limite_horaire = False
    if max_par_heure is not None:
        marge_heure = max(0, max_par_heure - len(stockage.envois_depuis(horloge() - _HEURE)))
        if marge_heure < marge and marge_heure < len(lettres):
            limite_horaire = True
        marge = min(marge, marge_heure)
    a_ouvrir = lettres[:marge]
    bilan = Bilan(0, 0, len(lettres) - len(a_ouvrir))

    def valider(lot: list[Ouverture]) -> None:
        partis = {i for i in confirmer(lot) if 0 <= i < len(lot)}
        for i in sorted(partis):
            if acces:
                stockage.enregistrer_acces(lot[i].lettre, aujourdhui, horloge())
            else:
                stockage.enregistrer_envoi(lot[i].lettre, aujourdhui, horloge())
        bilan.confirmees += len(partis)
        bilan.non_confirmees += len(lot) - len(partis)

    lot: list[Ouverture] = []
    for lettre in a_ouvrir:
        o = preparer(lettre, longueur_max)
        if o.corps_copie:
            if lot:
                valider(lot)
                lot = []
            messagerie.copier(lettre.corps)
            messagerie.ouvrir(o.lien)
            valider([o])
            continue
        messagerie.ouvrir(o.lien)
        lot.append(o)
        if len(lot) >= taille_lot:
            valider(lot)
            lot = []
    if lot:
        valider(lot)
    if limite_horaire and bilan.restantes:
        recents = stockage.envois_depuis(horloge() - _HEURE)
        if recents:
            bilan.reprise = recents[0] + _HEURE
    return bilan
