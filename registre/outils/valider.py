#!/usr/bin/env python3
"""Valide un registre Libroubli : schémas JSON puis contrôles croisés."""
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

SCHEMAS = Path(__file__).resolve().parent.parent / "schema"
# (dossier, schéma)
TYPES = (
    ("courtiers", "courtier"),
    ("lois", "loi"),
    ("autorites", "autorite"),
    ("groupes", "groupe"),
)
MODELES_REQUIS = ("demande.txt.j2", "relance.txt.j2", "acces.txt.j2")

# Fournisseurs de messagerie gratuite : une adresse personnelle n'est pas un contact
# de protection des données vérifiable.
MESSAGERIE_GRATUITE = re.compile(
    r"^(gmail\.com|googlemail\.com|yahoo\..+|hotmail\..+|outlook\..+|live\..+|aol\.com"
    r"|gmx\..+|proton\.me|protonmail\.com|icloud\.com|yandex\..+|mail\.ru)$")


def messagerie_gratuite(email: str) -> bool:
    return bool(MESSAGERIE_GRATUITE.match(email.rsplit("@", 1)[-1].strip().lower()))


class _Chargeur(yaml.SafeLoader):
    """SafeLoader qui laisse les dates en texte (le schéma attend des chaînes)."""


_Chargeur.yaml_implicit_resolvers = {
    cle: [(tag, rx) for tag, rx in resolveurs if tag != "tag:yaml.org,2002:timestamp"]
    for cle, resolveurs in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


if hasattr(yaml, "CSafeLoader"):
    class _ChargeurC(yaml.CSafeLoader):
        yaml_implicit_resolvers = _Chargeur.yaml_implicit_resolvers
else:
    _ChargeurC = None


def _lire_yaml(texte: str):
    # LibYAML accepte certaines tabulations et lit « notes: ! » comme une
    # chaîne vide plutôt qu'une valeur nulle. Garder le lecteur Python en cas de doute.
    if _ChargeurC is not None and "\t" not in texte and "!" not in texte:
        try:
            return yaml.load(texte, Loader=_ChargeurC)
        except yaml.YAMLError:
            pass  # Reprendre avec le chargeur Python pour conserver son diagnostic.
    return yaml.load(texte, Loader=_Chargeur)


def _validateur(nom: str) -> Draft202012Validator:
    schema = json.loads((SCHEMAS / f"{nom}.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def _charger(chemin: Path, validateur: Draft202012Validator, racine: Path, erreurs: list[str]):
    rel = chemin.relative_to(racine)
    try:
        donnees = _lire_yaml(chemin.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        erreurs.append(f"{rel}: YAML illisible ({e})".replace("\n", " "))
        return None
    ok = True
    for err in sorted(validateur.iter_errors(donnees), key=lambda e: list(e.absolute_path)):
        chemin_champ = ".".join(str(p) for p in err.absolute_path)
        champ = f"{chemin_champ}: " if chemin_champ else ""
        erreurs.append(f"{rel}: {champ}{err.message}")
        ok = False
    return donnees if ok else None


def valider(racine: Path) -> list[str]:
    racine = Path(racine)
    erreurs: list[str] = []
    fiches: dict[str, dict[str, tuple[Path, dict]]] = {}
    for dossier, schema in TYPES:
        validateur = _validateur(schema)
        fiches[dossier] = {}
        for chemin in sorted((racine / dossier).glob("*.yaml")):
            donnees = _charger(chemin, validateur, racine, erreurs)
            if donnees is None:
                continue
            if donnees["id"] != chemin.stem:
                erreurs.append(
                    f"{chemin.relative_to(racine)}: id « {donnees['id']} » différent du nom de fichier"
                )
            fiches[dossier][chemin.stem] = (chemin, donnees)

    # Les contrôles croisés restent linéaires en nombre de fiches et de langues :
    # les groupes et les autorités sont déjà indexés par identifiant.
    for dossier in ("courtiers", "groupes"):
        for chemin, fiche in fiches[dossier].values():
            if fiche.get("email") and messagerie_gratuite(fiche["email"]):
                erreurs.append(f"{chemin.relative_to(racine)}: email d'un service de "
                               "messagerie gratuite, contact non vérifiable")

    for chemin, courtier in fiches["courtiers"].values():
        groupe = courtier.get("groupe")
        if groupe and groupe not in fiches["groupes"]:
            erreurs.append(f"{chemin.relative_to(racine)}: groupe inconnu « {groupe} »")

    for chemin, loi in fiches["lois"].values():
        rel = chemin.relative_to(racine)
        autorite = loi["autorite_par_defaut"]
        if autorite is not None and autorite not in fiches["autorites"]:
            erreurs.append(f"{rel}: autorité inconnue « {autorite} »")
        for langue in loi["langues"]:
            for modele in MODELES_REQUIS:
                cible = racine / "modeles" / loi["id"] / langue / modele
                if not cible.is_file():
                    erreurs.append(f"{rel}: modèle manquant {cible.relative_to(racine)}")
    return erreurs


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: valider.py <dossier-registre>", file=sys.stderr)
        return 2
    erreurs = valider(Path(argv[1]))
    for e in erreurs:
        print(e)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
