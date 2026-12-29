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


def test_faq_de_la_page_d_accueil_et_donnees_structurees():
    """Les moteurs écartent une FAQ structurée qui ne correspond pas au texte visible."""
    import json
    from html import unescape
    page = _lire("docs/index.html")
    blocs = [json.loads(b) for b in re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    faq = next(b for b in blocs if b["@type"] == "FAQPage")
    section = page[page.index('id="questions"'):page.index('aria-labelledby="t-contribuer"')]
    visibles = [(unescape(q), unescape(r)) for q, r in
                re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", section, re.S)]
    assert visibles and visibles == [
        (q["name"], q["acceptedAnswer"]["text"]) for q in faq["mainEntity"]]
