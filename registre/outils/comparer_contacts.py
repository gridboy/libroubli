#!/usr/bin/env python3
"""Liste les contacts (email, formulaire) qui changent entre deux registres.

Compare les fiches lues, pas leur texte : `"email": x` et `email: x` se valent."""
import os
import sys
from pathlib import Path

from urllib.parse import urlsplit

import yaml

from valider import _lire_yaml

CHAMPS = ("email", "formulaire_url")


def _contacts(racine: Path) -> dict[tuple[str, str], str]:
    contacts = {}
    for dossier in ("courtiers", "groupes"):
        for chemin in (racine / dossier).glob("*.yaml"):
            try:
                fiche = _lire_yaml(chemin.read_text(encoding="utf-8"))
            except (yaml.YAMLError, UnicodeDecodeError):
                fiche = None
            for champ in CHAMPS:
                valeur = fiche.get(champ) or "" if isinstance(fiche, dict) else "fiche illisible"
                contacts[f"{dossier}/{chemin.name}", champ] = str(valeur)
    return contacts


def comparer(avant: Path, apres: Path) -> list[tuple[str, str, str, str]]:
    """(fiche, champ, ancienne valeur, nouvelle valeur) pour chaque contact changé."""
    a, b = _contacts(Path(avant)), _contacts(Path(apres))
    return [(*cle, a.get(cle, ""), b.get(cle, "")) for cle in sorted(a.keys() | b.keys())
            if a.get(cle, "") != b.get(cle, "")]


def hors_domaine(racine: Path, fiche: str, valeur: str) -> bool:
    """Vrai si l'hôte du contact n'est ni un domaine de la fiche ni un de leurs
    sous-domaines : le relecteur doit alors établir le lien avec le courtier."""
    try:
        donnees = _lire_yaml((Path(racine) / fiche).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, UnicodeDecodeError):
        return True
    domaines = donnees.get("domaines") if isinstance(donnees, dict) else None
    if not isinstance(domaines, list):
        return True
    if "://" in valeur:
        try:
            hote = urlsplit(valeur).hostname or ""
        except ValueError:
            hote = ""
    else:
        hote = valeur.rsplit("@", 1)[-1]
    hote = hote.strip().lower().removeprefix("www.")
    return not any(hote == d or hote.endswith("." + d)
                   for d in (str(x).strip().lower().removeprefix("www.") for x in domaines))


def _afficher(texte: str) -> str:
    """Texte d'une PR, sur une ligne et sans « ##[ » : il ne doit former aucune
    commande GitHub Actions dans le journal."""
    visible = "".join(c if c.isprintable() else " " for c in texte)
    return " ".join(visible.split()).replace("##[", "## [")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: comparer_contacts.py <registre-avant> <registre-après>", file=sys.stderr)
        return 2
    bruts = comparer(Path(argv[1]), Path(argv[2]))
    # Un groupe n'a pas de domaines : seules les fiches courtiers sont comparées aux leurs.
    etrangers = {(_afficher(f), _afficher(c)) for f, c, _, nouveau in bruts
                 if nouveau and f.startswith("courtiers/") and hors_domaine(Path(argv[2]), f, nouveau)}
    changements = [tuple(map(_afficher, c)) for c in bruts]
    lignes = ["## Contacts modifiés", ""]
    if changements:
        lignes += ["```diff"]
        for fiche, champ, ancien, nouveau in changements:
            lignes += [f"# {fiche}"]
            lignes += [f"- {champ}: {ancien}"] if ancien else []
            lignes += [f"+ {champ}: {nouveau}"] if nouveau else []
            if (fiche, champ) in etrangers:
                lignes += [f"! {champ} hors des domaines de la fiche : lien avec le courtier à prouver"]
        lignes += ["```", "Vérifiez chaque contact ajouté auprès de la source officielle du courtier."]
    else:
        lignes += ["Aucun email ni formulaire ajouté ou modifié."]
    print("\n".join(lignes))
    if resume := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(resume, "a", encoding="utf-8") as f:
            f.write("\n".join(lignes) + "\n")
    for fiche, champ, _, nouveau in changements:
        if nouveau:
            message = f"{fiche} {champ} {nouveau}".replace("%", "%25")  # GitHub décode %0A
            titre = ("Contact hors des domaines de la fiche" if (fiche, champ) in etrangers
                     else "Contact ajouté ou modifié")
            print(f"::warning title={titre}::{message}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
