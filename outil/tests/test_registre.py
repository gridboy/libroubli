import sys

import pytest
import yaml

from libroubli.registre import charger_registre
from conftest import REGISTRE_REEL

sys.path.insert(0, str(REGISTRE_REEL / "outils"))
from valider import valider  # noqa: E402


def test_fixture_valide_contre_schema(registre_test):
    assert valider(registre_test) == []


def test_charge_courtiers(registre_test):
    reg = charger_registre(registre_test)
    assert len(reg.courtiers) == 4
    assert reg.courtiers["us-exemple"].email == "privacy@us.example"
    assert reg.courtiers["us-exemple"].domaines == ("us.example",)
    assert reg.courtiers["us-reseau-a"].groupe == "reseau"
    assert reg.courtiers["fr-exemple"].formulaire_url is None


def test_defauts_courtier(registre_test):
    c = charger_registre(registre_test).courtiers["us-exemple"]
    assert c.vise_ue == "inconnu"
    assert c.identifiants_requis == ()


@pytest.mark.parametrize("valeur,attendu", [
    (True, "true"), (False, "false"), ("true", "true"), ("inconnu", "inconnu")])
def test_vise_ue_normalise(registre_test, valeur, attendu):
    p = registre_test / "courtiers" / "us-exemple.yaml"
    fiche = yaml.safe_load(p.read_text(encoding="utf-8"))
    fiche["vise_ue"] = valeur
    fiche["identifiants_requis"] = ["adresse", "ville"]
    p.write_text(yaml.safe_dump(fiche), encoding="utf-8")
    c = charger_registre(registre_test).courtiers["us-exemple"]
    assert c.vise_ue == attendu
    assert c.identifiants_requis == ("adresse", "ville")


def test_charge_lois(registre_test):
    reg = charger_registre(registre_test)
    assert reg.lois["rgpd"].delai_jours == 30
    assert reg.lois["rgpd"].autorite_par_defaut == "cnil"
    assert reg.lois["rgpd"].langues == ("fr", "en")
    assert isinstance(reg.lois["rgpd"].articles, tuple)
    assert reg.autorites["cnil"].pays == "FR"


def test_chemin_modele(registre_test):
    reg = charger_registre(registre_test)
    assert reg.chemin_modele("rgpd", "fr", "demande").is_file()


def test_racine_absente(tmp_path):
    absente = tmp_path / "nulle-part"
    with pytest.raises(FileNotFoundError, match="nulle-part"):
        charger_registre(absente)


def test_registre_reel():
    reg = charger_registre(REGISTRE_REEL)
    assert len(reg.courtiers) >= 490
    assert {"rgpd", "ccpa", "volontaire"} <= set(reg.lois)


def test_charger_refuse_email_multiple(registre_test):
    fiche = registre_test / "courtiers" / "fr-exemple.yaml"
    d = yaml.safe_load(fiche.read_text(encoding="utf-8"))
    d["email"] = "dpo@fr.example,pirate@evil.example"
    fiche.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="fr-exemple") as exc:
        charger_registre(registre_test)
    assert "pirate" not in str(exc.value)


def test_chargeur_yaml_c_si_disponible():
    from libroubli import registre as module
    attendu = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    assert module._CHARGEUR_YAML is attendu


def test_sante_par_defaut_et_joignable(registre_test):
    fiche = registre_test / "courtiers" / "us-exemple.yaml"
    d = yaml.safe_load(fiche.read_text(encoding="utf-8"))
    assert charger_registre(registre_test).courtiers["us-exemple"].joignable
    for sante, joignable in (("dead", False), ("blocked", False), ("drifted", True)):
        fiche.write_text(yaml.safe_dump(d | {"sante": sante, "notes": "n"}), encoding="utf-8")
        c = charger_registre(registre_test).courtiers["us-exemple"]
        assert c.sante == sante and c.joignable is joignable
