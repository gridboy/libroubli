import json
import stat

import pytest

from libroubli.profil import Profil, ProfilInvalide, charger_profil, sauver_profil


def _profil(**kw):
    base = dict(prenom="Ada", nom="Lovelace", emails=["a@x.fr"], pays_residence="FR")
    return Profil(**{**base, **kw})


def test_profil_aller_retour(tmp_path):
    p = _profil(alias=["Ada L."], ville="Paris", telephones=["+33100000000"],
                conserver_domaines=["pappers.fr"])
    chemin = tmp_path / "profil.json"
    sauver_profil(p, chemin)
    assert charger_profil(chemin) == p
    assert stat.S_IMODE(chemin.stat().st_mode) == 0o600


def test_sauver_ecrase_et_garde_0600(tmp_path):
    chemin = tmp_path / "profil.json"
    sauver_profil(_profil(), chemin)
    sauver_profil(_profil(prenom="Éloïse"), chemin)
    assert "Éloïse" in chemin.read_text(encoding="utf-8")
    assert stat.S_IMODE(chemin.stat().st_mode) == 0o600


def test_profil_sans_pays(tmp_path):
    chemin = tmp_path / "p.json"
    chemin.write_text(json.dumps({"prenom": "A", "nom": "B", "emails": ["a@x.fr"]}))
    with pytest.raises(ProfilInvalide, match="pays_residence"):
        charger_profil(chemin)


def test_profil_pays_inconnu():
    with pytest.raises(ProfilInvalide, match="pays_residence"):
        _profil(pays_residence="ZZ")


@pytest.mark.parametrize("pays", ["FR", "DE", "IS", "LI", "NO", "GB", "CH"])
def test_pays_pris_en_charge(pays):
    assert _profil(pays_residence=pays).pays_residence == pays


def test_email_contact():
    assert _profil(emails=["a@x.fr", "b@y.fr"]).email_contact == "a@x.fr"
    with pytest.raises(ProfilInvalide, match="email_contact"):
        _profil(emails=["a@x.fr", "b@y.fr"], email_contact="c@z.fr")


def test_citer_tous_emails_booleen():
    assert _profil().citer_tous_emails is False
    with pytest.raises(ProfilInvalide, match="citer_tous_emails"):
        _profil(citer_tous_emails="oui")


def test_emails_non_vides():
    with pytest.raises(ProfilInvalide, match="emails"):
        _profil(emails=[])


@pytest.mark.parametrize("champ, valeur", [
    ("prenom", ""), ("nom", "  "), ("prenom", None), ("nom", ["a"]),
    ("emails", ["pas-un-email"]), ("emails", ["a@x.fr", "b@y"]), ("pays_residence", ["FR"])])
def test_valeur_inutilisable_refusee(champ, valeur):
    with pytest.raises(ProfilInvalide, match=champ):
        _profil(**{champ: valeur})


def test_profil_hors_utf8(tmp_path):
    chemin = tmp_path / "p.json"
    chemin.write_bytes('{"prenom": "Élodie"}'.encode("cp1252"))
    with pytest.raises(ProfilInvalide, match="UTF-8"):
        charger_profil(chemin)


def test_profil_etat_requis_us():
    with pytest.raises(ProfilInvalide, match="etat_residence"):
        _profil(pays_residence="US")
    with pytest.raises(ProfilInvalide, match="etat_residence"):
        _profil(pays_residence="US", etat_residence="California")
    assert _profil(pays_residence="US", etat_residence="CA").etat_residence == "CA"


def test_message_sans_donnee_personnelle():
    with pytest.raises(ProfilInvalide) as e:
        _profil(emails=["a@x.fr"], email_contact="secret@z.fr")
    assert "secret" not in str(e.value)


def test_champ_inconnu_ou_json_invalide(tmp_path):
    chemin = tmp_path / "p.json"
    chemin.write_text("{pas du json")
    with pytest.raises(ProfilInvalide):
        charger_profil(chemin)


@pytest.mark.parametrize("entree", [
    "https://pappers.fr", "pappers.fr/", "pappers.fr:443", "pappers.fr.",
    "WWW.Pappers.fr", "  https://user@www.Pappers.fr:8443/a/b?q=1#x  "])
def test_conserver_domaines_normalise(entree):
    assert _profil(conserver_domaines=[entree]).conserver_domaines == ["pappers.fr"]


@pytest.mark.parametrize("entree", [
    "https://pappers.fr", "pappers.fr/", "pappers.fr:443", "pappers.fr.", "WWW.Pappers.fr"])
def test_liste_blanche_protege_toutes_les_formes(entree):
    from libroubli.domaines import est_conserve
    from libroubli.registre import Courtier
    c = Courtier(id="c", nom="C", domaines=("pappers.fr",), pays="FR",
                 categorie="people_search", methode="email", email=None,
                 formulaire_url=None, groupe=None, notes=None)
    assert est_conserve(c, _profil(conserver_domaines=[entree]).conserver_domaines)
    assert est_conserve(c, [entree])


@pytest.mark.parametrize("champ", ["emails", "conserver_domaines", "consentement_categories",
                                   "alias", "telephones", "adresses"])
def test_chaine_a_la_place_d_une_liste(champ, tmp_path):
    donnees = {"prenom": "A", "nom": "B", "emails": ["a@x.fr"], "pays_residence": "FR"}
    donnees[champ] = "pappers.fr"
    chemin = tmp_path / "p.json"
    chemin.write_text(json.dumps(donnees))
    with pytest.raises(ProfilInvalide, match=champ) as e:
        charger_profil(chemin)
    assert "pappers.fr" not in str(e.value)


def test_liste_de_non_chaines():
    with pytest.raises(ProfilInvalide, match="alias"):
        _profil(alias=[1])


def test_sauver_force_0600_sur_fichier_existant(tmp_path):
    chemin = tmp_path / "profil.json"
    chemin.write_text("{}")
    chemin.chmod(0o644)
    sauver_profil(_profil(), chemin)
    assert stat.S_IMODE(chemin.stat().st_mode) == 0o600


def test_etat_residence_majuscules():
    assert _profil(pays_residence="us", etat_residence="ca").etat_residence == "CA"
    assert _profil(pays_residence="fr").pays_residence == "FR"


def test_preparer_dossier_en_0700(tmp_path):
    import stat
    from libroubli.profil import preparer_dossier
    neuf = tmp_path / "a" / "donnees"
    preparer_dossier(neuf)
    assert stat.S_IMODE(neuf.stat().st_mode) == 0o700
    ancien = tmp_path / "ancien"
    ancien.mkdir(mode=0o755)
    preparer_dossier(ancien)
    assert stat.S_IMODE(ancien.stat().st_mode) == 0o700


def test_sauver_profil_ferme_le_fichier_si_chmod_echoue(tmp_path, monkeypatch):
    import os
    ouverts = []
    vrai_open = os.open

    def espion(*a, **kw):
        fd = vrai_open(*a, **kw)
        ouverts.append(fd)
        return fd

    def refuse(*_a, **_kw):
        raise PermissionError("chmod refusé")

    monkeypatch.setattr(os, "open", espion)
    monkeypatch.setattr(os, "fchmod", refuse, raising=False)
    monkeypatch.setattr(os, "chmod", refuse)
    with pytest.raises(PermissionError):
        sauver_profil(_profil(), tmp_path / "profil.json")
    assert ouverts
    with pytest.raises(OSError):
        os.fstat(ouverts[0])  # descripteur fermé


@pytest.mark.parametrize("pages", [["https://x.example"], {"a": "https://x.example"}, {"a": [1]}])
def test_pages_mal_formees(pages):
    with pytest.raises(ProfilInvalide, match="champ pages"):
        Profil(prenom="A", nom="B", emails=["a@b.example"], pays_residence="FR", pages=pages)
