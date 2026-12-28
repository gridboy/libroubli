#!/usr/bin/env python3
"""Liste les contacts (email, formulaire) qui changent entre deux registres.

Compare les fiches lues, pas leur texte : `"email": x` et `email: x` se valent."""
import os
import sys
from pathlib import Path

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


def _afficher(texte: str) -> str:
    """Texte d'une PR, sur une ligne et sans « ##[ » : il ne doit former aucune
    commande GitHub Actions dans le journal."""
    visible = "".join(c if c.isprintable() else " " for c in texte)
    return " ".join(visible.split()).replace("##[", "## [")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: comparer_contacts.py <registre-avant> <registre-après>", file=sys.stderr)
        return 2
    changements = [tuple(map(_afficher, c)) for c in comparer(Path(argv[1]), Path(argv[2]))]
    lignes = ["## Contacts modifiés", ""]
    if changements:
        lignes += ["```diff"]
        for fiche, champ, ancien, nouveau in changements:
            lignes += [f"# {fiche}"]
            lignes += [f"- {champ}: {ancien}"] if ancien else []
            lignes += [f"+ {champ}: {nouveau}"] if nouveau else []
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
            print(f"::warning title=Contact ajouté ou modifié::{message}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
