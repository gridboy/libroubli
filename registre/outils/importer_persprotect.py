#!/usr/bin/env python3
"""Importe le CSV Persprotect (CC BY 4.0) en fiches courtiers du registre."""
import csv
import sys
from collections import Counter
from pathlib import Path

from valider import messagerie_gratuite

import yaml

LICENCE = "Persprotect, CC BY 4.0"
DATE_CSV = "2026-12-15"
# Repli quand la ligne n'a ni guide ni URL de retrait : la page source du jeu de données.
SOURCE_PAR_DEFAUT = "https://persprotect.com/data-broker-opt-out"


def _ecrire(chemin: Path, donnees: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )


def _id(domaine: str) -> str:
    return domaine.strip().lower().replace(".", "-")


def exclusions(racine: Path) -> set[str]:
    """Domaines listés dans donnees/exclusions.yaml : l'import ne les recrée pas."""
    chemin = Path(racine) / "donnees" / "exclusions.yaml"
    if not chemin.exists():
        return set()
    entrees = yaml.safe_load(chemin.read_text(encoding="utf-8")) or []
    return {e["domaine"].strip().lower() for e in entrees}


def _a_importer(ligne: dict, exclus: set[str]) -> bool:
    """Ligne avec un domaine non exclu et un contact. Une adresse de messagerie
    gratuite n'appartient pas au courtier : ligne ignorée."""
    email = ligne["optOutEmail"]
    return (bool(ligne["domain"]) and ligne["domain"].lower() not in exclus
            and bool(email or ligne["optOutUrl"])
            and not (email and messagerie_gratuite(email)))


def importer(csv_path: Path, racine: Path) -> tuple[int, int]:
    """Crée les fiches et groupes manquants, hors domaines exclus.
    Retourne (fiches, groupes) créés."""
    racine = Path(racine)
    exclus = exclusions(racine)
    # Un seul passage sur le CSV : chaque ligne est nettoyée puis filtrée à la volée,
    # sans liste intermédiaire.
    with open(csv_path, encoding="utf-8", newline="") as f:
        nettoyees = ({k: (v or "").strip() for k, v in ligne.items() if k}
                     for ligne in csv.DictReader(f))
        lignes = [l for l in nettoyees if _a_importer(l, exclus)]

    partages = {
        e for e, n in Counter(l["optOutEmail"].lower() for l in lignes if l["optOutEmail"]).items() if n > 1
    }

    fiches = groupes = 0
    for l in lignes:
        id_ = _id(l["domain"])
        chemin = racine / "courtiers" / f"{id_}.yaml"
        if chemin.exists():
            continue
        email = l["optOutEmail"]
        fiche = {
            "id": id_,
            "nom": l["company"] or l["domain"],
            "domaines": [l["domain"].lower()],
            "pays": "US",
            "categorie": "people_search",
            "methode": "email" if email else "formulaire",
        }
        if email:
            fiche["email"] = email
        if l["optOutUrl"]:
            fiche["formulaire_url"] = l["optOutUrl"]
        fiche["source_url"] = l["guide"] or l["optOutUrl"] or SOURCE_PAR_DEFAUT
        fiche["verifie_le"] = DATE_CSV
        if email and email.lower() in partages:
            groupe = _id(email.rsplit("@", 1)[1])
            fiche["groupe"] = groupe
            chemin_groupe = racine / "groupes" / f"{groupe}.yaml"
            if not chemin_groupe.exists():
                _ecrire(chemin_groupe, {"id": groupe, "nom": email.rsplit("@", 1)[1].lower(), "email": email})
                groupes += 1
        fiche["licence_source"] = LICENCE
        _ecrire(chemin, fiche)
        fiches += 1
    return fiches, groupes


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: importer_persprotect.py <csv> <dossier-registre>", file=sys.stderr)
        return 2
    f, g = importer(Path(argv[1]), Path(argv[2]))
    print(f"{f} fiches, {g} groupes créés")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
