from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

REGISTRE = Path(__file__).resolve().parent.parent
MODELES = REGISTRE / "modeles"
CAS = sorted(
    (p.parent.parent.name, p.parent.name, p.name.split(".")[0])
    for p in MODELES.glob("*/*/*.txt.j2")
)
TOUS = ["adresse", "telephone", "alias", "ville"]


def _contexte(loi_id, langue, requis, volontaire, etat):
    loi = yaml.safe_load((REGISTRE / "lois" / f"{loi_id}.yaml").read_text(encoding="utf-8"))
    courtier = NS(nom="Courtier Exemple")
    return {
        "profil": NS(email_contact="elodie@example.org", citer_tous_emails=False,
            prenom="Élodie", nom="O'Brien", emails=["elodie@example.org", "elo@perso.example"],
            alias=["Elo O'Brien"], telephones=["+33 6 12 34 56 78"],
            adresses=["1 rue de l'Église, 75001 Paris"], ville="Paris",
            pays_residence="FR", etat_residence=etat,
        ),
        "courtiers": [courtier],
        "noms_courtiers": "Courtier Exemple",
        "urls": ["https://exemple.com/profil/elodie"],
        "date_envoi": "01/12/2026" if langue == "fr" else "2026-12-01",
        "loi": NS(id=loi["id"], nom=loi["nom"], articles=loi["articles"],
                  delai_jours=loi["delai_jours"], prolongation_jours=loi["prolongation_jours"]),
        "choix": NS(loi_id=loi_id, langue=langue, delai_jours=loi["delai_jours"],
                    autorite_id=loi["autorite_par_defaut"], retrait_volontaire=volontaire),
        "ref": "a1b2c3d4",
        "plainte": True,
        "identifiants_requis": requis,
    }


def test_modeles_decouverts():
    assert len(CAS) == 12


@pytest.mark.parametrize("loi_id,langue,type_", CAS)
@pytest.mark.parametrize("requis", [[], TOUS])
@pytest.mark.parametrize("volontaire", [False, True])
@pytest.mark.parametrize("etat", [None, "Texas"])
def test_modele_se_rend_sans_variable_indefinie(loi_id, langue, type_, requis, volontaire, etat):
    env = Environment(loader=FileSystemLoader(MODELES), undefined=StrictUndefined)
    texte = env.get_template(f"{loi_id}/{langue}/{type_}.txt.j2").render(
        **_contexte(loi_id, langue, requis, volontaire, etat)
    )
    assert "Élodie O'Brien" in texte
    assert "Subject:" not in texte
    assert ("1 rue de l'Église" in texte) == bool(requis)
    assert ("+33 6 12" in texte) == bool(requis)
    assert "elodie@example.org" in texte
    assert "https://exemple.com/profil/elodie" in texte


def test_volontaire_n_invoque_pas_de_droit_hors_etat():
    env = Environment(loader=FileSystemLoader(MODELES), undefined=StrictUndefined)
    texte = env.get_template("volontaire/en/demande.txt.j2").render(
        **_contexte("volontaire", "en", [], True, None)
    )
    assert "outside the United States" in texte
    assert "California" not in texte
    assert "I invoke" not in texte


COURTOISIE = {
    "en": "In any case, I ask you to remove all listings and records about me and to stop selling or sharing my data.",
    "fr": "En tout état de cause, je vous demande de retirer toute fiche me concernant et de cesser de vendre ou de partager mes données.",
}


def _rendre(loi_id, langue, type_, volontaire, pays="FR", etat=None):
    env = Environment(loader=FileSystemLoader(MODELES), undefined=StrictUndefined)
    ctx = _contexte(loi_id, langue, [], volontaire, etat)
    ctx["profil"].pays_residence = pays
    return env.get_template(f"{loi_id}/{langue}/{type_}.txt.j2").render(**ctx)


@pytest.mark.parametrize("langue", ["en", "fr"])
def test_rgpd_volontaire_invoque_le_rgpd_et_demande_un_retrait(langue):
    texte = _rendre("rgpd", langue, "demande", True)
    for article in ("17", "21", "19", "15", "12", "3.2"):
        assert article in texte
    assert COURTOISIE[langue] in texte
    assert COURTOISIE[langue] in _rendre("rgpd", langue, "relance", True)


@pytest.mark.parametrize("langue", ["en", "fr"])
def test_rgpd_sans_volontaire_pas_d_article_3_2_ni_courtoisie(langue):
    texte = _rendre("rgpd", langue, "demande", False)
    assert "3.2" not in texte
    assert COURTOISIE[langue] not in texte
    assert COURTOISIE[langue] not in _rendre("rgpd", langue, "relance", False)


def test_volontaire_resident_us_sans_etat_ne_pretend_rien_sur_la_residence():
    texte = _rendre("volontaire", "en", "demande", True, pays="US")
    assert "outside the United States" not in texte
    assert "I invoke" not in texte


@pytest.mark.parametrize("loi_id,langue,type_", CAS)
@pytest.mark.parametrize("tous", [False, True])
def test_bloc_identite_ne_cite_que_l_adresse_de_contact_par_defaut(loi_id, langue, type_, tous):
    env = Environment(loader=FileSystemLoader(MODELES), undefined=StrictUndefined)
    ctx = _contexte(loi_id, langue, [], False, None)
    ctx["profil"].citer_tous_emails = tous
    texte = env.get_template(f"{loi_id}/{langue}/{type_}.txt.j2").render(**ctx)
    assert "elodie@example.org" in texte
    assert ("elo@perso.example" in texte) == tous
