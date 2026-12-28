import json
from datetime import date

import pytest

from libroubli.migration import migrer
from libroubli.profil import charger_profil
from libroubli.registre import charger_registre
from libroubli.stockage import Stockage


@pytest.fixture
def proto(tmp_path):
    d = tmp_path / "proto"
    d.mkdir()
    (d / "identite.json").write_text(json.dumps({
        "prenom": "Élodie", "nom": "Exemple", "autres_noms": ["E. Exemple"],
        "email": "elodie@example.org", "adresse": "1 rue X", "telephone": "0102030405",
        "ville": "Lyon", "conserver_domaines": ["monsite.example"]}), encoding="utf-8")
    (d / "sites.json").write_text(json.dumps([
        {"nom": "FR Exemple", "categorie": "courtier", "email": "dpo@fr.example"},
        {"nom": "US Exemple", "categorie": "courtier", "formulaire": "https://www.us.example/x"},
        {"nom": "Réseau A", "categorie": "courtier", "domaine": "reseau-a.example"},
        {"nom": "Inconnu", "categorie": "courtier", "email": "x@inconnu.example"},
    ]), encoding="utf-8")
    (d / "suivi.json").write_text(json.dumps({
        "FR Exemple": {"statut": "envoyé", "envoi": "2026-10-01"},
        "US Exemple": {"statut": "relancé", "envoi": "2026-09-01", "relance": "2026-10-15"},
        "Réseau A": {"statut": "effacé (vérifié)", "envoi": "2026-08-01"},
        "Inconnu": {"statut": "envoyé", "envoi": "2026-10-01"},
    }), encoding="utf-8")
    return d


def lancer(proto, tmp_path, registre_test):
    donnees = tmp_path / "donnees"
    donnees.mkdir()
    inconnus = migrer(proto / "identite.json", proto / "suivi.json", proto / "sites.json",
                      charger_registre(registre_test), donnees, "FR")
    return donnees, inconnus


def test_migre_profil(proto, tmp_path, registre_test):
    donnees, _ = lancer(proto, tmp_path, registre_test)
    p = charger_profil(donnees / "profil.json")
    assert (p.prenom, p.nom, p.emails, p.alias) == ("Élodie", "Exemple", ["elodie@example.org"],
                                                     ["E. Exemple"])
    assert p.adresses == ["1 rue X"] and p.telephones == ["0102030405"] and p.ville == "Lyon"
    assert p.conserver_domaines == ["monsite.example"]
    assert p.pays_residence == "FR" and p.consentement_categories == []


def test_migre_suivi(proto, tmp_path, registre_test):
    donnees, _ = lancer(proto, tmp_path, registre_test)
    with Stockage(donnees / "libroubli.sqlite") as st:
        d = {x["courtier_id"]: x for x in st.demandes()}
    assert set(d) == {"fr-exemple", "us-exemple", "us-reseau-a"}
    assert d["fr-exemple"]["statut"] == "envoyee"
    assert d["fr-exemple"]["envoyee_le"] == "2026-10-01"
    assert d["fr-exemple"]["loi_id"] == "rgpd"
    assert d["fr-exemple"]["echeance"] == "2026-11-01"
    assert d["us-exemple"]["statut"] == "relancee"
    assert d["us-exemple"]["relancee_le"] == "2026-10-15"
    assert d["us-reseau-a"]["statut"] == "confirmee"


def test_signale_inconnus(proto, tmp_path, registre_test):
    _, inconnus = lancer(proto, tmp_path, registre_test)
    assert inconnus == ["Inconnu"]


def test_site_sans_suivi_ignore(proto, tmp_path, registre_test):
    (proto / "suivi.json").write_text("{}", encoding="utf-8")
    donnees, inconnus = lancer(proto, tmp_path, registre_test)
    with Stockage(donnees / "libroubli.sqlite") as st:
        assert st.demandes() == []
    assert inconnus == []


def test_effacement_sans_envoi_repris_par_date_confirme(proto, tmp_path, registre_test):
    suivi = json.loads((proto / "suivi.json").read_text(encoding="utf-8"))
    suivi["FR Exemple"] = {"statut": "effacé", "confirme": "2026-11-01"}
    (proto / "suivi.json").write_text(json.dumps(suivi), encoding="utf-8")
    donnees, _ = lancer(proto, tmp_path, registre_test)
    with Stockage(donnees / "libroubli.sqlite") as st:
        d = {x["courtier_id"]: x for x in st.demandes()}
    assert d["fr-exemple"]["statut"] == "confirmee"
    assert d["fr-exemple"]["envoyee_le"] == "2026-11-01"
    assert d["fr-exemple"]["echeance"] == "2026-12-02"


def test_entrees_sans_date_ou_statut_signalees(proto, tmp_path, registre_test):
    (proto / "suivi.json").write_text(json.dumps({
        "FR Exemple": {"statut": "effacé"},
        "US Exemple": {"statut": "bizarre", "envoi": "2026-10-01"}}), encoding="utf-8")
    donnees = tmp_path / "donnees"
    ignorees = []
    migrer(proto / "identite.json", proto / "suivi.json", proto / "sites.json",
           charger_registre(registre_test), donnees, "FR", non_reprises=ignorees)
    assert ignorees == ["FR Exemple", "US Exemple"]
    with Stockage(donnees / "libroubli.sqlite") as st:
        assert st.demandes() == []


def test_hote_ambigu_traite_comme_inconnu(proto, tmp_path, registre_test):
    fiche = registre_test / "courtiers" / "us-exemple.yaml"
    jumeau = registre_test / "courtiers" / "us-jumeau.yaml"
    jumeau.write_text(fiche.read_text(encoding="utf-8").replace("id: us-exemple", "id: us-jumeau"),
                      encoding="utf-8")
    _, inconnus = lancer(proto, tmp_path, registre_test)
    assert "US Exemple" in inconnus
