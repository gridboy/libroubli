import pytest

from libroubli.juridiction import PAYS_RGPD, Choix, choisir
from libroubli.profil import Profil
from libroubli.registre import charger_registre


@pytest.fixture
def registre(registre_test):
    return charger_registre(registre_test)


def _profil(pays, etat=None):
    return Profil(prenom="A", nom="B", emails=["a@b.example"],
                  pays_residence=pays, etat_residence=etat)


def _courtier(registre, id_, pays=None):
    c = registre.courtiers[id_]
    if pays is None:
        return c
    from dataclasses import replace
    return replace(c, pays=pays)


def test_pays_rgpd():
    assert len(PAYS_RGPD) == 30
    assert {"FR", "IS", "LI", "NO"} <= PAYS_RGPD
    assert not PAYS_RGPD & {"CH", "GB", "US"}


def test_fr_vers_fr(registre):
    assert choisir(_profil("FR"), _courtier(registre, "fr-exemple"), registre) == Choix(
        "rgpd", "fr", 31, "cnil", False)


def test_fr_vers_de(registre):
    c = _courtier(registre, "fr-exemple", "DE")
    assert choisir(_profil("FR"), c, registre) == Choix("rgpd", "en", 31, "cnil", False)


def test_fr_vers_ch_et_be(registre):
    for pays in ("CH", "BE", "LU"):
        c = _courtier(registre, "fr-exemple", pays)
        assert choisir(_profil("FR"), c, registre).langue == "fr"


def test_fr_vers_us(registre):
    c = _courtier(registre, "us-exemple")
    assert choisir(_profil("FR"), c, registre) == Choix("rgpd", "en", 31, "cnil", True)


def test_fr_vers_us_etat(registre):
    c = _courtier(registre, "us-exemple", "US-CA")
    assert choisir(_profil("FR"), c, registre).retrait_volontaire is True


def test_fr_vers_us_delai(registre):
    ch = choisir(_profil("FR"), _courtier(registre, "us-exemple"), registre)
    assert ch.delai_jours == 31
    assert ch.autorite_id == "cnil"


def test_gb_vers_us(registre):
    c = _courtier(registre, "us-exemple")
    assert choisir(_profil("GB"), c, registre) == Choix("volontaire", "en", 30, None, True)


def test_ch_vers_fr_reste_en(registre):
    c = _courtier(registre, "fr-exemple")
    assert choisir(_profil("CH"), c, registre) == Choix("volontaire", "en", 30, None, True)


def test_ca_vers_us(registre):
    c = _courtier(registre, "us-exemple")
    assert choisir(_profil("US", "CA"), c, registre) == Choix("ccpa", "en", 45, "cppa", False)


def test_ca_vers_us_etat_courtier(registre):
    c = _courtier(registre, "us-exemple", "US-NY")
    assert choisir(_profil("US", "CA"), c, registre).loi_id == "ccpa"


def test_tx_vers_us(registre):
    c = _courtier(registre, "us-exemple")
    assert choisir(_profil("US", "TX"), c, registre) == Choix(
        "volontaire", "en", 30, None, True)


def test_ca_vers_fr_volontaire(registre):
    c = _courtier(registre, "fr-exemple")
    assert choisir(_profil("US", "CA"), c, registre).loi_id == "volontaire"


def test_aucune_regle_message_sans_donnees(registre):
    p = _profil("FR")
    object.__setattr__(p, "pays_residence", "ZZ")
    with pytest.raises(ValueError) as e:
        choisir(p, _courtier(registre, "us-exemple"), registre)
    assert "ZZ" in str(e.value) and "a@b.example" not in str(e.value)


def test_ca_minuscules_vers_us(registre):
    c = _courtier(registre, "us-exemple")
    assert choisir(_profil("us", "ca"), c, registre).loi_id == "ccpa"
