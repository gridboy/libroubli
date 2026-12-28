"""Les nombres de courtiers annoncés dans la documentation suivent le registre."""
import re
from collections import Counter
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
FICHES = [yaml.safe_load(f.read_text(encoding="utf-8"))
          for f in (REPO / "registre" / "courtiers").glob("*.yaml")]
CATEGORIES = Counter(f["categorie"] for f in FICHES)
METHODES = Counter(f["methode"] for f in FICHES)


def _lire(nom):
    return (REPO / nom).read_text(encoding="utf-8")


def test_categories_du_readme():
    lignes = re.findall(r"^\| `(\w+)` : .*\| (\d+) \|$", _lire("README.md"), re.M)
    assert {c: int(n) for c, n in lignes} == CATEGORIES


def test_totaux_du_readme():
    readme = _lire("README.md")
    assert f"Le registre décrit {len(FICHES)} courtiers" in readme
    assert f"registre-{len(FICHES)}%20courtiers" in readme
    assert (f"{METHODES['email']} courtiers acceptent une demande par email, "
            f"{METHODES['formulaire']} un formulaire") in readme


def test_categories_du_guide():
    lignes = re.findall(r"^- `(\w+)` \((\d+) courtiers?\)", _lire("GUIDE.md"), re.M)
    assert {c: int(n) for c, n in lignes} == CATEGORIES


def test_categorie_de_la_page_d_accueil():
    assert f"people_search de {CATEGORIES['people_search']} courtiers" in _lire("docs/index.html")
