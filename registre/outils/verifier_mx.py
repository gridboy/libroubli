#!/usr/bin/env python3
"""Liste les domaines de contact du registre qui n'ont plus de serveur de messagerie.

Un domaine sans enregistrement MX ne reçoit pas les lettres. Le script interroge deux
résolveurs publics et ne retient un domaine que si les deux répondent « aucun MX » :
un seul résolveur a déjà donné un faux positif. Il ne contacte aucun courtier."""
import re
import subprocess
import sys
from pathlib import Path

from valider import _lire_yaml

RESOLVEURS = ("1.1.1.1", "8.8.8.8")
# Forme stricte : la valeur part en argument d'une commande.
_DOMAINE = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)+")


def domaines(racine: Path) -> dict[str, list[str]]:
    """Domaine de contact -> fiches actives qui l'utilisent."""
    resultat: dict[str, list[str]] = {}
    for chemin in sorted((Path(racine) / "courtiers").glob("*.yaml")):
        fiche = _lire_yaml(chemin.read_text(encoding="utf-8"))
        if not isinstance(fiche, dict) or fiche.get("methode") != "email":
            continue
        if fiche.get("sante") in ("dead", "blocked") or "@" not in str(fiche.get("email") or ""):
            continue
        domaine = fiche["email"].rsplit("@", 1)[1].strip().lower()
        if _DOMAINE.fullmatch(domaine):
            resultat.setdefault(domaine, []).append(chemin.stem)
    return resultat


def mx(domaine: str, resolveur: str) -> list[str] | None:
    """Enregistrements MX, liste vide s'il n'y en a pas, None si le résolveur n'a pas répondu."""
    try:
        r = subprocess.run(["dig", "+short", "+time=5", "+tries=2", "MX", domaine, f"@{resolveur}"],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0 or ";;" in r.stdout:
        return None
    # « 0 . » : MX nul, le domaine déclare ne recevoir aucun mail (RFC 7505).
    return [l for l in r.stdout.splitlines() if l.strip() and l.split()[-1] != "."]


def sans_mx(racine: Path, interroger=mx) -> dict[str, list[str]]:
    """Domaines pour lesquels chaque résolveur a répondu, et aucun n'a trouvé de MX."""
    return {d: fiches for d, fiches in domaines(racine).items()
            if all(interroger(d, r) == [] for r in RESOLVEURS)}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: verifier_mx.py <dossier-registre>", file=sys.stderr)
        return 2
    trouves = sans_mx(Path(argv[1]))
    for domaine, fiches in trouves.items():
        print(f"- `{domaine}` : {', '.join(f'`{f}`' for f in fiches)}")
    return 1 if trouves else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
