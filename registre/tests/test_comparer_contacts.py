import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))
from comparer_contacts import comparer, main

FICHE = "id: a\nemail: dpo@a.example\nformulaire_url: https://a.example/retrait\n"


@pytest.fixture
def registres(tmp_path):
    avant, apres = tmp_path / "avant", tmp_path / "apres"
    for racine in (avant, apres):
        (racine / "courtiers").mkdir(parents=True)
        (racine / "courtiers" / "a.yaml").write_text(FICHE, encoding="utf-8")
    return avant, apres


def test_sans_changement(registres):
    assert comparer(*registres) == []


@pytest.mark.parametrize("cle", ["email", '"email"', "'email'", "? email\n"])
def test_adresse_changee_quelle_que_soit_l_ecriture(registres, cle):
    fiche = registres[1] / "courtiers" / "a.yaml"
    fiche.write_text(FICHE.replace("email", cle, 1).replace("dpo@a", "vol@pirate"),
                     encoding="utf-8")
    assert comparer(*registres) == [
        ("courtiers/a.yaml", "email", "dpo@a.example", "vol@pirate.example")]


def test_formulaire_change(registres):
    fiche = registres[1] / "courtiers" / "a.yaml"
    fiche.write_text(FICHE.replace("https://a.", "https://pirate."), encoding="utf-8")
    assert [c[1] for c in comparer(*registres)] == ["formulaire_url"]


def test_groupe_ajoute_et_fiche_retiree(registres):
    (registres[1] / "courtiers" / "a.yaml").unlink()
    (registres[1] / "groupes").mkdir()
    (registres[1] / "groupes" / "g.yaml").write_text("email: dpo@g.example\n", encoding="utf-8")
    assert ("groupes/g.yaml", "email", "", "dpo@g.example") in comparer(*registres)
    assert ("courtiers/a.yaml", "email", "dpo@a.example", "") in comparer(*registres)


def test_fiche_illisible_signalee(registres):
    (registres[1] / "courtiers" / "a.yaml").write_text("email: [", encoding="utf-8")
    assert "illisible" in comparer(*registres)[0][3]


def test_resume_et_avertissement_sur_une_ligne(registres, tmp_path, monkeypatch, capsys):
    (registres[1] / "courtiers" / "a.yaml").write_text(
        'email: "vol@pirate.example\\n::error::faux"\n', encoding="utf-8")
    resume = tmp_path / "resume.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(resume))
    assert main(["x", *map(str, registres)]) == 0
    sortie = capsys.readouterr().out
    assert "vol@pirate.example" in sortie and "vol@pirate.example" in resume.read_text("utf-8")
    assert not any(l.startswith("::error") for l in sortie.splitlines())


def test_nom_de_fichier_piege_reste_sur_une_ligne(registres, capsys):
    (registres[1] / "courtiers" / "b\n::error::faux.yaml").write_text(FICHE, encoding="utf-8")
    assert main(["x", *map(str, registres)]) == 0
    sortie = capsys.readouterr().out
    assert "faux.yaml" in sortie
    assert not any(l.startswith("::error") for l in sortie.splitlines())


def test_valeur_ne_forme_aucune_commande_github(registres, capsys):
    (registres[1] / "courtiers" / "a.yaml").write_text(
        "formulaire_url: 'https://pirate.example/##[add-mask]x%0Afaux'\n", encoding="utf-8")
    assert main(["x", *map(str, registres)]) == 0
    sortie = capsys.readouterr().out
    assert "pirate.example" in sortie and "##[" not in sortie
    avertissement = next(l for l in sortie.splitlines() if l.startswith("::warning"))
    assert "%250Afaux" in avertissement
