import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from importer_persprotect import importer  # noqa: E402
from valider import valider  # noqa: E402

EN_TETE = "company,domain,optOutUrl,optOutEmail,difficulty,dataExposed,optOutMethod,guide\n"
LIGNES = (
    'Reseau A,a.example,https://a.example/optout,privacy@reseau.example,Easy,"Name, phone",Email,https://guide.example/a\n'
    "Reseau B,b.example,,privacy@reseau.example,,,,\n"
    "Sans contact,c.example,,,,,,\n"
    "Formulaire D,d.example,https://d.example/suppression,,,,,\n"
)


@pytest.fixture
def csv_et_racine(tmp_path):
    csv = tmp_path / "courtiers.csv"
    csv.write_text(EN_TETE + LIGNES, encoding="utf-8")
    racine = tmp_path / "registre"
    racine.mkdir()
    return csv, racine


def _fiche(racine, id_):
    return yaml.safe_load((racine / "courtiers" / f"{id_}.yaml").read_text(encoding="utf-8"))


def test_import_cree_fiches_valides(csv_et_racine):
    csv, racine = csv_et_racine
    assert importer(csv, racine) == (3, 1)
    assert valider(racine) == []


def test_import_groupe_pour_email_partage(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    assert _fiche(racine, "a-example")["groupe"] == "reseau-example"
    assert _fiche(racine, "b-example")["groupe"] == "reseau-example"
    assert "groupe" not in _fiche(racine, "d-example")


def test_import_ignore_ligne_sans_contact(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    assert not (racine / "courtiers" / "c-example.yaml").exists()


def test_import_licence_source(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    for id_ in ("a-example", "b-example", "d-example"):
        assert _fiche(racine, id_)["licence_source"] == "Persprotect, CC BY 4.0"


def test_import_champs_fiche(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    a = _fiche(racine, "a-example")
    assert (a["methode"], a["email"], a["pays"], a["categorie"]) == ("email", "privacy@reseau.example", "US", "people_search")
    assert a["source_url"] == "https://guide.example/a"
    assert a["verifie_le"] == "2026-12-15"
    d = _fiche(racine, "d-example")
    assert (d["methode"], d["formulaire_url"]) == ("formulaire", "https://d.example/suppression")
    assert d["source_url"] == "https://d.example/suppression"


def test_import_idempotent(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    assert importer(csv, racine) == (0, 0)


def test_import_source_par_defaut_sans_guide_ni_url(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    assert _fiche(racine, "b-example")["source_url"].startswith("https://persprotect.com/")


def test_import_ignore_messagerie_gratuite(tmp_path):
    csv = tmp_path / "c.csv"
    csv.write_text(
        EN_TETE
        + "Perso,perso.example,,perso@gmail.com,,,,\n"
        + "AvecUrl,avecurl.example,https://avecurl.example/o,x@aol.com,,,,\n"
        + "Bon,bon.example,,dpo@bon.example,,,,\n", encoding="utf-8")
    racine = tmp_path / "registre"
    racine.mkdir()
    assert importer(csv, racine) == (1, 0)
    assert [p.stem for p in (racine / "courtiers").glob("*.yaml")] == ["bon-example"]


def test_import_garde_les_corrections_manuelles(csv_et_racine):
    csv, racine = csv_et_racine
    importer(csv, racine)
    chemin = racine / "courtiers" / "a-example.yaml"
    fiche = _fiche(racine, "a-example") | {"email": "info@reseau.example", "sante": "ok"}
    chemin.write_text(yaml.safe_dump(fiche, allow_unicode=True, sort_keys=False), encoding="utf-8")
    importer(csv, racine)
    assert _fiche(racine, "a-example")["email"] == "info@reseau.example"


def test_import_recree_une_fiche_supprimee(csv_et_racine):
    """Raison de marquer un courtier fermé (sante: dead) plutôt que de supprimer sa fiche."""
    csv, racine = csv_et_racine
    importer(csv, racine)
    (racine / "courtiers" / "a-example.yaml").unlink()
    assert importer(csv, racine) == (1, 0)


def test_import_saute_les_domaines_exclus(csv_et_racine):
    csv, racine = csv_et_racine
    (racine / "donnees").mkdir()
    (racine / "donnees" / "exclusions.yaml").write_text(
        "- domaine: A.example\n  raison: test\n  depuis: '2026-12-18'\n", encoding="utf-8")
    # b.example ne partage plus son adresse avec a.example : pas de groupe.
    assert importer(csv, racine) == (2, 0)
    assert not (racine / "courtiers" / "a-example.yaml").exists()


def test_registre_reel_import_ne_recree_rien():
    """Relancer l'import sur le vrai registre ne crée aucune fiche."""
    import shutil
    import tempfile
    reel = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory() as d:
        copie = Path(d) / "registre"
        for dossier in ("courtiers", "groupes", "donnees"):
            shutil.copytree(reel / dossier, copie / dossier)
        assert importer(reel / "donnees" / "persprotect-data-brokers.csv", copie) == (0, 0)
