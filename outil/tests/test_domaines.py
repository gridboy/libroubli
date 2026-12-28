import socket

import pytest

from libroubli.domaines import LISTE_BLANCHE_DEFAUT, est_conserve
from libroubli.migration import domaine_de
from libroubli.registre import Courtier


def _courtier(*domaines: str) -> Courtier:
    return Courtier(id="c", nom="C", domaines=tuple(domaines), pays="US",
                    categorie="people_search", methode="email", email=None,
                    formulaire_url=None, groupe=None, notes=None)


def test_domaine_sous_domaine(monkeypatch):
    def interdit(*a, **k):
        raise AssertionError("accès réseau")
    monkeypatch.setattr(socket.socket, "connect", interdit)
    assert domaine_de("https://fr.linkedin.com/in/x") == "linkedin.com"
    assert domaine_de("privacy@Lusha.com") == "lusha.com"
    assert domaine_de("https://www.exemple.co.uk/") == "exemple.co.uk"
    assert domaine_de("privacy@peopleconnect.us.com") == "peopleconnect.us.com"


def test_domaine_sans_suffixe_public():
    assert domaine_de("http://Localhost:8080/x") == "localhost"


def test_liste_blanche_defaut():
    assert LISTE_BLANCHE_DEFAUT == frozenset({
        "linkedin.com", "github.com", "githubusercontent.com", "github.io",
        "wikipedia.org", "wikidata.org", "google.com", "youtube.com"})


def test_conserve_sous_domaine():
    assert est_conserve(_courtier("www.github.com"), [])


@pytest.mark.parametrize("hote", ["user.github.io", "raw.githubusercontent.com"])
def test_conserve_suffixe_public_liste_blanche(hote):
    assert est_conserve(_courtier(hote), [])


def test_conserve_profil():
    c = _courtier("pappers.fr")
    assert est_conserve(c, ["pappers.fr"])
    assert not est_conserve(c, [])


def test_non_conserve_faux_ami():
    assert not est_conserve(_courtier("notgithub.com"), [])
