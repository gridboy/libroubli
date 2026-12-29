#!/usr/bin/env python3
"""Liste les contacts (email, formulaire, domaines) qui changent entre deux registres.

Compare les fiches lues, pas leur texte : `"email": x` et `email: x` se valent."""
import os
import re
import sys
from pathlib import Path

import yaml

from valider import _lire_yaml

# `domaines` sert de référence au contrôle des hôtes : sa modification se relit aussi.
CHAMPS = ("email", "formulaire_url", "domaines")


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


_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
_URL = re.compile(r"https?://([A-Za-z0-9.-]+)(?::\d+)?(?:[/?#].*)?")


def _hote(champ: str, valeur: str) -> str | None:
    """Hôte du contact, lu selon le champ et non selon la valeur. None si la valeur
    sort de la forme stricte attendue : une écriture ambiguë ne doit pas passer."""
    if any(c.isspace() or not c.isprintable() for c in valeur) or "\\" in valeur:
        return None
    m = (_EMAIL if champ == "email" else _URL).fullmatch(valeur)
    return m.group(1).lower().removeprefix("www.") if m else None


def _domaines(racine: Path, fiche: str) -> list[str] | None:
    try:
        donnees = _lire_yaml((Path(racine) / fiche).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, UnicodeDecodeError):
        return None
    domaines = donnees.get("domaines") if isinstance(donnees, dict) else None
    if not isinstance(domaines, list):
        return None
    # Un domaine sans point (un suffixe seul) couvrirait n'importe quel hôte.
    return [d for d in (str(x).strip().lower().removeprefix("www.") for x in domaines)
            if "." in d.strip(".")]


def hors_domaine(avant: Path, apres: Path, fiche: str, champ: str, valeur: str) -> bool:
    """Vrai si l'hôte du contact n'est ni un domaine de la fiche ni un de leurs
    sous-domaines. Les domaines de référence viennent de la branche de base : une PR
    ne peut pas y ajouter le sien. Une fiche nouvelle n'a que ses propres domaines,
    que le relecteur vérifie aussi."""
    domaines = _domaines(avant, fiche)
    if domaines is None:
        domaines = _domaines(apres, fiche)
    hote = _hote(champ, valeur)
    if hote is None or not domaines:
        return True
    return not any(hote == d or hote.endswith("." + d) for d in domaines)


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
                 if nouveau and c != "domaines" and f.startswith("courtiers/")
                 and hors_domaine(Path(argv[1]), Path(argv[2]), f, c, nouveau)}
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
        lignes += ["Aucun email, formulaire ni domaine ajouté ou modifié."]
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
