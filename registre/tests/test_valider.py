import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from valider import valider  # noqa: E402

FICHE = {
    "id": "exemple",
    "nom": "Exemple SA",
    "domaines": ["exemple.com"],
    "pays": "FR",
    "categorie": "people_search",
    "methode": "email",
    "email": "privacy@exemple.com",
    "source_url": "https://exemple.com/privacy",
    "verifie_le": "2026-01-15",
}

LOI = {
    "id": "rgpd",
    "nom": "RGPD",
    "articles": ["17"],
    "delai_jours": 30,
    "prolongation_jours": 60,
    "autorite_par_defaut": "cnil",
    "langues": ["fr"],
}

AUTORITE = {
    "id": "cnil",
    "nom": "CNIL",
    "pays": "FR",
    "plainte_url": "https://www.cnil.fr/plaintes",
}


def ecrire(chemin: Path, donnees: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")


def registre(tmp_path: Path, fiche: dict | None = None, nom: str = "exemple.yaml") -> Path:
    ecrire(tmp_path / "courtiers" / nom, FICHE if fiche is None else fiche)
    ecrire(tmp_path / "lois" / "rgpd.yaml", LOI)
    ecrire(tmp_path / "autorites" / "cnil.yaml", AUTORITE)
    for fichier in ("demande", "relance", "acces"):
        p = tmp_path / "modeles" / "rgpd" / "fr" / f"{fichier}.txt.j2"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("Bonjour", encoding="utf-8")
    return tmp_path


def test_fiche_valide_passe(tmp_path):
    assert valider(registre(tmp_path)) == []


def test_date_sans_guillemets_reste_du_texte(tmp_path):
    racine = registre(tmp_path)
    chemin = racine / "courtiers" / "exemple.yaml"
    sans_date = {k: v for k, v in FICHE.items() if k != "verifie_le"}
    chemin.write_text(yaml.safe_dump(sans_date) + "verifie_le: 2026-01-15\n", encoding="utf-8")
    assert valider(racine) == []


def test_tabulation_dans_un_nom_non_cite_refusee(tmp_path):
    racine = registre(tmp_path)
    chemin = racine / "courtiers" / "exemple.yaml"
    sans_nom = {k: v for k, v in FICHE.items() if k != "nom"}
    chemin.write_text(yaml.safe_dump(sans_nom) + "nom: Exemple\tSA\n", encoding="utf-8")
    erreurs = valider(racine)
    assert len(erreurs) == 1
    assert "YAML illisible" in erreurs[0]


def test_balise_non_specifique_sans_valeur_reste_nulle(tmp_path):
    racine = registre(tmp_path)
    chemin = racine / "courtiers" / "exemple.yaml"
    chemin.write_text(yaml.safe_dump(FICHE) + "notes: !\n", encoding="utf-8")
    erreurs = valider(racine)
    assert len(erreurs) == 1
    assert "notes:" in erreurs[0]


def test_sante_dead_ou_blocked_exige_une_note(tmp_path):
    for sante in ("dead", "blocked"):
        erreurs = valider(registre(tmp_path, FICHE | {"sante": sante}))
        assert len(erreurs) == 1 and "notes" in erreurs[0]
        assert valider(registre(tmp_path, FICHE | {"sante": sante, "notes": "Fermé."})) == []


def test_sante_valeur_inconnue_refusee(tmp_path):
    assert len(valider(registre(tmp_path, FICHE | {"sante": "fermé"}))) == 1


def test_modele_acces_requis(tmp_path):
    racine = registre(tmp_path)
    (racine / "modeles" / "rgpd" / "fr" / "acces.txt.j2").unlink()
    erreurs = valider(racine)
    assert len(erreurs) == 1 and "acces.txt.j2" in erreurs[0]


def test_email_requis_si_methode_email(tmp_path):
    fiche = {k: v for k, v in FICHE.items() if k != "email"}
    erreurs = valider(registre(tmp_path, fiche))
    assert len(erreurs) == 1
    assert "exemple.yaml" in erreurs[0]


def test_formulaire_url_requis_si_methode_formulaire(tmp_path):
    fiche = {k: v for k, v in FICHE.items() if k != "email"} | {"methode": "formulaire"}
    erreurs = valider(registre(tmp_path, fiche))
    assert len(erreurs) == 1


def test_id_egal_nom_fichier(tmp_path):
    erreurs = valider(registre(tmp_path, FICHE | {"id": "autre"}))
    assert len(erreurs) == 1
    assert "exemple.yaml" in erreurs[0]


def test_groupe_inconnu(tmp_path):
    erreurs = valider(registre(tmp_path, FICHE | {"groupe": "inexistant"}))
    assert len(erreurs) == 1
    assert "inexistant" in erreurs[0]


def test_modele_manquant(tmp_path):
    racine = registre(tmp_path)
    (racine / "modeles" / "rgpd" / "fr" / "demande.txt.j2").unlink()
    erreurs = valider(racine)
    assert len(erreurs) == 1
    assert "demande.txt.j2" in erreurs[0]


def test_autorite_inconnue(tmp_path):
    racine = registre(tmp_path)
    ecrire(racine / "lois" / "rgpd.yaml", LOI | {"autorite_par_defaut": "fantome"})
    assert len(valider(racine)) == 1


def test_loi_sans_autorite_par_defaut(tmp_path):
    racine = registre(tmp_path)
    ecrire(racine / "lois" / "rgpd.yaml", LOI | {"autorite_par_defaut": None})
    assert valider(racine) == []


def test_fichiers_partages_dans_modeles_ignores(tmp_path):
    racine = registre(tmp_path)
    (racine / "modeles" / "_identite_fr.txt.j2").write_text("x", encoding="utf-8")
    (racine / "modeles" / "NOTICE").write_text("x", encoding="utf-8")
    assert valider(racine) == []


def test_categorie_invalide(tmp_path):
    assert len(valider(registre(tmp_path, FICHE | {"categorie": "autre"}))) == 1


def test_pays_us_etat_accepte(tmp_path):
    assert valider(registre(tmp_path, FICHE | {"pays": "US-CA"})) == []


def test_yaml_illisible_signale(tmp_path):
    racine = registre(tmp_path)
    (racine / "courtiers" / "casse.yaml").write_text("a: [", encoding="utf-8")
    erreurs = valider(racine)
    assert len(erreurs) == 1
    assert "casse.yaml" in erreurs[0]
    with pytest.raises(yaml.YAMLError) as exc:
        yaml.safe_load("a: [")
    assert str(exc.value).replace("\n", " ") in erreurs[0]


import pytest  # noqa: E402


@pytest.mark.parametrize("email", [
    "x@gmail.com", "x@googlemail.com", "x@yahoo.fr", "x@yahoo.co.uk", "x@hotmail.com",
    "x@outlook.fr", "x@live.com", "x@aol.com", "x@gmx.de", "x@proton.me",
    "x@protonmail.com", "x@icloud.com", "x@yandex.ru", "x@mail.ru", "x@GMAIL.com"])
def test_email_messagerie_gratuite_refuse(tmp_path, email):
    erreurs = valider(registre(tmp_path, {**FICHE, "email": email}))
    assert any("messagerie gratuite" in e for e in erreurs)


def test_email_domaine_voisin_accepte(tmp_path):
    for email in ("privacy@gmail.example.com", "privacy@notgmail.com", "dpo@yahoo-corp.example"):
        assert valider(registre(tmp_path, {**FICHE, "email": email})) == []


def test_email_de_groupe_messagerie_gratuite_refuse(tmp_path):
    racine = registre(tmp_path)
    ecrire(racine / "groupes" / "g.yaml", {"id": "g", "nom": "G", "email": "g@gmail.com"})
    assert any("groupes/g.yaml" in e and "messagerie gratuite" in e for e in valider(racine))


@pytest.mark.parametrize("email", [
    "privacy@courtier.com,pirate@evil.com",
    "privacy@courtier.com;pirate@evil.com",
    "privacy@courtier.com?bcc=pirate@evil.com",
    "Privacy <privacy@courtier.com>",
    "privacy@courtier",
    "privacy courtier@courtier.com",
])
def test_email_unique_et_valide_exige(tmp_path, email):
    assert valider(registre(tmp_path, {**FICHE, "email": email})) != []


def test_email_de_groupe_unique_exige(tmp_path):
    racine = registre(tmp_path)
    ecrire(racine / "groupes" / "g.yaml",
           {"id": "g", "nom": "G", "email": "a@g.example,b@evil.example"})
    assert any("groupes/g.yaml" in e for e in valider(racine))
