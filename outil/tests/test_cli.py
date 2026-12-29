import builtins
import json

import pytest

from libroubli import cli
from libroubli.envoi import PressePapiersIndisponible
from libroubli.profil import Profil, sauver_profil
from libroubli.stockage import Stockage


class FausseMessagerie:
    instances = []
    copie_indisponible = False

    def __init__(self):
        self.ouverts = []
        FausseMessagerie.instances.append(self)

    def ouvrir(self, lien):
        self.ouverts.append(lien)

    def copier(self, texte):
        if FausseMessagerie.copie_indisponible:
            raise PressePapiersIndisponible("pas de presse-papiers")


@pytest.fixture(autouse=True)
def messagerie(monkeypatch):
    FausseMessagerie.instances = []
    FausseMessagerie.copie_indisponible = False
    monkeypatch.setattr(cli, "MessagerieSysteme", FausseMessagerie)
    monkeypatch.delenv("LIBROUBLI_DONNEES", raising=False)
    monkeypatch.delenv("LIBROUBLI_REGISTRE", raising=False)
    monkeypatch.setenv("LIBROUBLI_MAILTO_MAX", "1800")


@pytest.fixture
def donnees(tmp_path):
    d = tmp_path / "donnees"
    d.mkdir()
    return d


def ecrire_profil(donnees, **kw):
    base = dict(prenom="Ada", nom="Lovelace", emails=["ada@moi.example"],
                pays_residence="FR", consentement_categories=["people_search"])
    base.update(kw)
    sauver_profil(Profil(**base), donnees / "profil.json")


def lancer(registre_test, donnees, *args):
    return cli.main(["--registre", str(registre_test), "--donnees", str(donnees), *args])


def demandes(donnees):
    with Stockage(donnees / "libroubli.sqlite") as st:
        return st.demandes()


def test_apercu_sans_envoi(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    assert lancer(registre_test, donnees, "apercu") == 0
    assert "article 17" in capsys.readouterr().out
    assert all(not m.ouverts for m in FausseMessagerie.instances)


def test_apercu_courtier_formulaire(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    fiche = registre_test / "courtiers" / "form-exemple.yaml"
    fiche.write_text(
        "id: form-exemple\nnom: Form Exemple\ndomaines: [form.example]\npays: US\n"
        "categorie: people_search\nmethode: formulaire\n"
        "formulaire_url: https://form.example/optout\n"
        "source_url: https://exemple.invalid/x\nverifie_le: '2026-12-15'\n",
        encoding="utf-8")
    assert lancer(registre_test, donnees, "apercu", "--courtier", "form-exemple") == 0
    sortie = capsys.readouterr().out
    assert "https://form.example/optout" in sortie
    assert "Form Exemple" in sortie


def test_envoyer_simulation_par_defaut(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    assert lancer(registre_test, donnees, "envoyer") == 0
    sortie = capsys.readouterr().out
    assert "Simulation : ajoutez --confirmer pour ouvrir les brouillons." in sortie
    assert "dpo@fr.example" in sortie
    assert demandes(donnees) == []
    assert all(not m.ouverts for m in FausseMessagerie.instances)


def test_envoyer_confirmer(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    questions = []

    def faux_input(invite=""):
        questions.append(invite)
        return "t"

    monkeypatch.setattr(builtins, "input", faux_input)
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    sortie = capsys.readouterr().out
    assert "Envoyez depuis ada@moi.example" in sortie
    assert sorted(d["courtier_id"] for d in demandes(donnees)) == [
        "fr-exemple", "us-exemple", "us-reseau-a", "us-reseau-b"]
    assert any("Lettres envoyées ?" in q for q in questions)
    assert "dpo@fr.example" in sortie


def test_confirmer_numeros_et_invalides(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    # Les lettres longues sont ouvertes une à une : seul le numéro 1 existe à chaque fois.
    reponses = iter(["1", "zz, 99", "", "1"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    err = capsys.readouterr().err
    assert "zz" in err and "99" in err
    assert sorted(d["courtier_id"] for d in demandes(donnees)) == [
        "fr-exemple", "us-reseau-a", "us-reseau-b"]


@pytest.mark.parametrize("faute", ["toutes", "oui", "1-3", "1 2", "1, zz"])
def test_confirmer_repose_la_question(registre_test, donnees, monkeypatch, faute):
    ecrire_profil(donnees)
    reponses = iter([faute, "t", "t", "t"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    assert len(demandes(donnees)) == 4


def test_confirmer_vide_rien(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    assert demandes(donnees) == []


def test_envoyer_ignore_deja_demande(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    lancer(registre_test, donnees, "envoyer", "--confirmer")
    FausseMessagerie.instances.clear()
    lancer(registre_test, donnees, "envoyer", "--confirmer")
    assert all(not m.ouverts for m in FausseMessagerie.instances)


def test_categorie_filtre(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    lancer(registre_test, donnees, "envoyer", "--categorie", "marketing")
    sortie = capsys.readouterr().out
    assert "dpo@fr.example" not in sortie


def test_liste_blanche_respectee(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees, conserver_domaines=["fr.example"])
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    sortie = capsys.readouterr().out
    assert "Conservé : FR Exemple" in sortie
    assert "fr-exemple" not in [d["courtier_id"] for d in demandes(donnees)]
    assert len(demandes(donnees)) == 3


def test_sans_consentement_rien(registre_test, donnees, capsys):
    ecrire_profil(donnees, consentement_categories=[])
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    sortie = capsys.readouterr().out
    assert "libroubli init" in sortie
    assert "consentement_categories" in sortie
    assert demandes(donnees) == []
    assert all(not m.ouverts for m in FausseMessagerie.instances)


def test_profil_absent(registre_test, donnees, capsys):
    assert lancer(registre_test, donnees, "envoyer") == 2
    assert "libroubli init" in capsys.readouterr().err


def test_profil_invalide(registre_test, donnees, capsys):
    (donnees / "profil.json").write_text("{pas du json", encoding="utf-8")
    assert lancer(registre_test, donnees, "envoyer") == 2
    assert "Profil invalide" in capsys.readouterr().err


def test_registre_absent(tmp_path, donnees, capsys):
    ecrire_profil(donnees)
    assert cli.main(["--registre", str(tmp_path / "nulle-part"),
                     "--donnees", str(donnees), "envoyer"]) == 2


def test_presse_papiers_code_1(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees, adresses=[f"{i} rue de la Très Longue Adresse, 75000 Paris"
                                     for i in range(60)])
    FausseMessagerie.copie_indisponible = True
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 1
    assert demandes(donnees) == []
    assert "presse-papiers" in capsys.readouterr().err.lower()


def test_interruption_130(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)

    def interrompre(invite=""):
        raise KeyboardInterrupt

    monkeypatch.setattr(builtins, "input", interrompre)
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 130


def test_fin_de_saisie_130(registre_test, donnees, monkeypatch, capsys):
    ecrire_profil(donnees)

    def fin(invite=""):
        raise EOFError

    monkeypatch.setattr(builtins, "input", fin)
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 130
    assert "Interrompu" in capsys.readouterr().err


def test_historique_abime(registre_test, donnees, capsys):
    (donnees / "libroubli.sqlite").write_bytes(b"x" * 5000)
    assert lancer(registre_test, donnees, "statut") == 1
    assert "libroubli.sqlite" in capsys.readouterr().err


def test_avertit_si_identifiant_exige_absent(registre_test, donnees, capsys):
    import yaml
    fiche = registre_test / "courtiers" / "fr-exemple.yaml"
    d = yaml.safe_load(fiche.read_text(encoding="utf-8")) | {
        "identifiants_requis": ["adresse", "telephone"]}
    fiche.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    ecrire_profil(donnees, telephones=["0102030405"])
    for commande in (("envoyer",), ("apercu", "--courtier", "fr-exemple")):
        lancer(registre_test, donnees, *commande)
        ligne = next(l for l in capsys.readouterr().out.splitlines() if "absentes" in l)
        assert "FR Exemple" in ligne and "adresses" in ligne and "telephones" not in ligne
    ecrire_profil(donnees, telephones=["0102030405"], adresses=["1 rue X"])
    lancer(registre_test, donnees, "envoyer")
    assert "absentes" not in capsys.readouterr().out


def test_demarrage_sans_tldextract():
    # Seule la migration du prototype a besoin de tldextract, lent à charger.
    import subprocess
    import sys
    subprocess.run([sys.executable, "-c", "import sys, libroubli.cli; "
                    "sys.exit('tldextract' in sys.modules)"], check=True)


def test_marquer_et_statut(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    lancer(registre_test, donnees, "envoyer", "--confirmer")
    assert lancer(registre_test, donnees, "marquer", "fr-exemple", "confirmee") == 0
    capsys.readouterr()
    assert lancer(registre_test, donnees, "statut") == 0
    sortie = capsys.readouterr().out
    assert "fr-exemple" in sortie and "confirmee" in sortie and "rgpd" in sortie
    assert lancer(registre_test, donnees, "marquer", "inconnu", "confirmee") == 2
    with pytest.raises(SystemExit) as e:
        lancer(registre_test, donnees, "marquer", "fr-exemple", "bidon")
    assert e.value.code == 2


def test_marquer_par_reference(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    lancer(registre_test, donnees, "envoyer", "--confirmer")
    ref = demandes(donnees)[0]["ref"]
    capsys.readouterr()
    assert lancer(registre_test, donnees, "marquer", ref, "action_requise") == 0
    assert "fr-exemple" in capsys.readouterr().out
    assert demandes(donnees)[0]["statut"] == "action_requise"
    assert lancer(registre_test, donnees, "marquer", f"[ref {ref}]", "confirmee") == 0
    assert demandes(donnees)[0]["statut"] == "confirmee"


def test_relancer(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        st._cx.execute(
            "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
            " ref, maj_le) VALUES ('fr-exemple','rgpd','envoyee','2026-10-01',"
            "'2026-10-31','abc','2026-10-01')")
        st._cx.commit()
    assert lancer(registre_test, donnees, "relancer") == 0
    sortie = capsys.readouterr().out
    assert "Simulation" in sortie and "dpo@fr.example" in sortie
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    lien = FausseMessagerie.instances[-1].ouverts[0]
    assert "REMINDER" in lien or "RELANCE" in lien
    assert demandes(donnees)[0]["statut"] == "relancee"


def test_init_ecrit_profil(registre_test, donnees, monkeypatch):
    reponses = iter(["Ada", "Lovelace", "ada@moi.example, ada2@moi.example", "",
                     "FR", "o"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "init") == 0
    d = json.loads((donnees / "profil.json").read_text(encoding="utf-8"))
    assert d["emails"] == ["ada@moi.example", "ada2@moi.example"]
    assert d["email_contact"] == "ada@moi.example"
    assert d["consentement_categories"] == ["people_search"]
    assert (donnees / "profil.json").stat().st_mode & 0o777 == 0o600


def test_init_redemande_une_reponse_invalide(registre_test, donnees, monkeypatch, capsys):
    reponses = iter(["Ada", "Lovelace", "", "ada@moi.example",
                     "12 rue des Lilas 75011 Paris", "ada@moi.example",
                     "France", "FR", "o"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "init") == 0
    d = json.loads((donnees / "profil.json").read_text(encoding="utf-8"))
    assert d["emails"] == ["ada@moi.example"]
    assert d["email_contact"] == "ada@moi.example"
    assert d["pays_residence"] == "FR"
    assert "12 rue" not in capsys.readouterr().err


def test_init_redemande_nom_vide_et_email_invalide(registre_test, donnees, monkeypatch):
    reponses = iter(["", "Ada", " ", "Lovelace", "pas-un-email", "ada@moi.example", "",
                     "FR", "o"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "init") == 0
    d = json.loads((donnees / "profil.json").read_text(encoding="utf-8"))
    assert (d["prenom"], d["nom"], d["emails"]) == ("Ada", "Lovelace", ["ada@moi.example"])


def test_init_refuse_ecrasement(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "")
    assert lancer(registre_test, donnees, "init") == 2
    assert json.loads((donnees / "profil.json").read_text())["prenom"] == "Ada"


def test_init_us_demande_etat(registre_test, donnees, monkeypatch):
    reponses = iter(["Bob", "Martin", "bob@moi.example", "", "US", "ca", "n"])
    monkeypatch.setattr(builtins, "input", lambda invite="": next(reponses))
    assert lancer(registre_test, donnees, "init") == 0
    d = json.loads((donnees / "profil.json").read_text(encoding="utf-8"))
    assert d["etat_residence"] == "CA" and d["consentement_categories"] == []


def test_donnees_par_variable(registre_test, tmp_path, monkeypatch, capsys):
    ecrire_profil(tmp_path)
    Stockage(tmp_path / "libroubli.sqlite").fermer()
    monkeypatch.setenv("LIBROUBLI_DONNEES", str(tmp_path))
    monkeypatch.setenv("LIBROUBLI_REGISTRE", str(registre_test))
    assert cli.main(["statut"]) == 0


def _demande_en_retard(donnees, courtier="fr-exemple"):
    with Stockage(donnees / "libroubli.sqlite") as st:
        st._cx.execute(
            "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
            " ref, maj_le) VALUES (?,'rgpd','envoyee','2026-10-01','2026-10-31','abc',"
            "'2026-10-01')", (courtier,))
        st._cx.commit()


def test_relancer_respecte_liste_blanche(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees, conserver_domaines=["fr.example"])
    _demande_en_retard(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    assert "Conservé : FR Exemple" in capsys.readouterr().out
    assert all(not m.ouverts for m in FausseMessagerie.instances)
    assert demandes(donnees)[0]["statut"] == "envoyee"


def test_relancer_courtier_disparu(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    _demande_en_retard(donnees, "disparu")
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    assert "Ignoré : disparu" in capsys.readouterr().out
    assert all(not m.ouverts for m in FausseMessagerie.instances)


def test_statut_sans_donnees(registre_test, tmp_path, capsys):
    absent = tmp_path / "pas-la"
    assert lancer(registre_test, absent, "statut") == 2
    assert "libroubli init" in capsys.readouterr().err
    assert lancer(registre_test, absent, "marquer", "fr-exemple", "confirmee") == 2
    assert not absent.exists()


def _prototype(tmp_path):
    d = tmp_path / "proto"
    d.mkdir()
    (d / "identite.json").write_text(json.dumps(
        {"prenom": "Ada", "nom": "Lovelace", "email": "ada@secret.example",
         "conserver_domaines": []}), encoding="utf-8")
    (d / "sites.json").write_text(json.dumps(
        [{"nom": "FR Exemple", "email": "dpo@fr.example"},
         {"nom": "Absent", "email": "x@absent.example"}]), encoding="utf-8")
    (d / "suivi.json").write_text(json.dumps(
        {"FR Exemple": {"statut": "envoyé", "envoi": "2026-10-01"},
         "Absent": {"statut": "envoyé", "envoi": "2026-10-01"}}), encoding="utf-8")
    return d


def test_migrer(registre_test, donnees, tmp_path, capsys):
    proto = _prototype(tmp_path)
    assert lancer(registre_test, donnees, "migrer", "--depuis", str(proto), "--pays", "FR") == 0
    sortie = capsys.readouterr().out
    assert "1 demande(s)" in sortie and "Absent" in sortie
    assert "init --force" not in sortie
    assert str(donnees / "profil.json") in sortie and "people_search" in sortie
    assert "secret.example" not in sortie and "Lovelace" not in sortie
    assert [d["courtier_id"] for d in demandes(donnees)] == ["fr-exemple"]


def test_migrer_refuse_ecrasement(registre_test, donnees, tmp_path, capsys):
    ecrire_profil(donnees)
    proto = _prototype(tmp_path)
    args = ("migrer", "--depuis", str(proto), "--pays", "FR")
    assert lancer(registre_test, donnees, *args) == 2
    assert "--force" in capsys.readouterr().err
    assert lancer(registre_test, donnees, *args, "--force") == 0


def test_migrer_dossier_incomplet(registre_test, donnees, tmp_path, capsys):
    assert lancer(registre_test, donnees, "migrer", "--depuis", str(tmp_path), "--pays", "FR") == 2
    assert "introuvable" in capsys.readouterr().err


def test_migrer_us_demande_etat(registre_test, donnees, tmp_path, capsys):
    proto = _prototype(tmp_path)
    args = ("migrer", "--depuis", str(proto), "--pays", "US")
    assert lancer(registre_test, donnees, *args) == 2
    assert "--etat" in capsys.readouterr().err
    assert lancer(registre_test, donnees, *args, "--etat", "ca") == 0


def test_migrer_json_mal_forme_sans_fuite(registre_test, donnees, tmp_path, capsys):
    proto = _prototype(tmp_path)
    (proto / "suivi.json").write_text('{"FR Exemple": {"statut": "envoyé", "envoi": "SECRET"}}',
                                      encoding="utf-8")
    assert lancer(registre_test, donnees, "migrer", "--depuis", str(proto), "--pays", "FR") == 2
    assert "SECRET" not in capsys.readouterr().err


def _objets(donnees_msg):
    from urllib.parse import parse_qs, unquote, urlsplit
    return [parse_qs(urlsplit(l).query)["subject"][0] for l in donnees_msg.ouverts]


def test_relancer_cite_la_reference_d_origine(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    _demande_en_retard(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    assert _objets(FausseMessagerie.instances[-1])[0].endswith("[ref abc]")
    assert demandes(donnees)[0]["ref"] == "abc"


def test_relancer_groupe_meme_reference_une_seule_lettre(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        for cid in ("us-reseau-a", "us-reseau-b"):
            st._cx.execute(
                "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
                " ref, maj_le) VALUES (?,'rgpd','envoyee','2026-10-01','2026-10-31','commune',"
                "'2026-10-01')", (cid,))
        st._cx.commit()
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    objets = _objets(FausseMessagerie.instances[-1])
    assert len(objets) == 1 and objets[0].endswith("[ref commune]")


def test_categorie_non_consentie_aucune_lettre(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees, consentement_categories=["autre_categorie"])
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer") == 0
    assert all(not m.ouverts for m in FausseMessagerie.instances)
    assert not (donnees / "libroubli.sqlite").exists() or demandes(donnees) == []


def _demande_confirmee(donnees, courtier="fr-exemple"):
    with Stockage(donnees / "libroubli.sqlite") as st:
        st._cx.execute(
            "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
            " ref, maj_le) VALUES (?,'rgpd','confirmee','2026-10-01','2026-10-31','abc',"
            "'2026-10-20')", (courtier,))
        st._cx.commit()


def test_verifier_simulation_puis_confirmer(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    _demande_confirmee(donnees)
    assert lancer(registre_test, donnees, "verifier") == 0
    sortie = capsys.readouterr().out
    assert "Simulation" in sortie and "article 15" in sortie
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "verifier", "--confirmer") == 0
    objet = _objets(FausseMessagerie.instances[-1])[0]
    assert objet.startswith("Demande d'accès") and objet.endswith("[ref abc]")
    d = demandes(donnees)[0]
    assert d["acces_le"] and d["statut"] == "confirmee"
    capsys.readouterr()
    assert lancer(registre_test, donnees, "verifier") == 0
    assert "Aucune lettre" in capsys.readouterr().out


def test_verifier_ignore_demande_en_cours(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _demande_en_retard(donnees)
    assert lancer(registre_test, donnees, "verifier") == 0
    assert "Aucune lettre" in capsys.readouterr().out


def test_statut_affiche_date_acces(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    _demande_confirmee(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    lancer(registre_test, donnees, "verifier", "--confirmer")
    capsys.readouterr()
    lancer(registre_test, donnees, "statut")
    assert "accès demandé le" in capsys.readouterr().out


def test_verifier_separe_les_demandes_du_groupe(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        for cid, jour, ref in (("us-reseau-a", "2026-10-01", "aaa"),
                               ("us-reseau-b", "2026-10-05", "bbb")):
            st._cx.execute(
                "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
                " ref, maj_le) VALUES (?,'rgpd','confirmee',?,'2026-10-31',?,'2026-10-20')",
                (cid, jour, ref))
        st._cx.commit()
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "verifier", "--confirmer") == 0
    objets = _objets(FausseMessagerie.instances[-1])
    assert sorted(o[-9:] for o in objets) == ["[ref aaa]", "[ref bbb]"]
    assert all(d["acces_le"] for d in demandes(donnees))


def test_relancer_separe_les_demandes_du_groupe(registre_test, donnees, monkeypatch):
    ecrire_profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        for cid, jour, ref in (("us-reseau-a", "2026-10-01", "aaa"),
                               ("us-reseau-b", "2026-10-05", "bbb")):
            st._cx.execute(
                "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance,"
                " ref, maj_le) VALUES (?,'rgpd','envoyee',?,'2026-10-31',?,?)",
                (cid, jour, ref, jour))
        st._cx.commit()
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "relancer", "--confirmer") == 0
    objets = _objets(FausseMessagerie.instances[-1])
    assert sorted(o[-9:] for o in objets) == ["[ref aaa]", "[ref bbb]"]


def test_avertit_si_adresses_non_citees(registre_test, donnees, capsys):
    ecrire_profil(donnees, emails=["ada@moi.example", "ada@autre.example"])
    lancer(registre_test, donnees, "envoyer")
    assert "citer_tous_emails" in capsys.readouterr().out
    ecrire_profil(donnees, emails=["ada@moi.example", "ada@autre.example"],
                  citer_tous_emails=True)
    lancer(registre_test, donnees, "envoyer")
    assert "citer_tous_emails" not in capsys.readouterr().out


def _marquer_ferme(registre_test, cid="fr-exemple", sante="dead"):
    import yaml
    fiche = registre_test / "courtiers" / f"{cid}.yaml"
    d = yaml.safe_load(fiche.read_text(encoding="utf-8")) | {"sante": sante, "notes": "Fermé."}
    fiche.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")


def test_envoyer_ignore_courtier_ferme(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _marquer_ferme(registre_test)
    assert lancer(registre_test, donnees, "envoyer") == 0
    sortie = capsys.readouterr().out
    assert "Ignoré : FR Exemple (courtier fermé" in sortie
    assert "dpo@fr.example" not in sortie


def test_relancer_et_verifier_ignorent_courtier_injoignable(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _demande_en_retard(donnees)
    _marquer_ferme(registre_test, sante="blocked")
    assert lancer(registre_test, donnees, "relancer") == 0
    sortie = capsys.readouterr().out
    assert "contact injoignable" in sortie and "Aucune lettre" in sortie
    _demande_confirmee(donnees, "us-exemple")
    _marquer_ferme(registre_test, cid="us-exemple")
    assert lancer(registre_test, donnees, "verifier") == 0
    sortie = capsys.readouterr().out
    assert "Ignoré : US Exemple (courtier fermé" in sortie and "Aucune lettre" in sortie


def test_envoyer_plafond_horaire(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer", "--max-heure", "1") == 0
    sortie = capsys.readouterr().out
    assert "1 au plus par heure" in sortie
    assert "Plafond horaire atteint : relancez la commande après" in sortie
    assert len(demandes(donnees)) == 1


def test_lancement_python_m():
    # Sous Windows, Smart App Control peut bloquer libroubli.exe : « python -m » le remplace.
    import subprocess
    import sys
    sortie = subprocess.run([sys.executable, "-m", "libroubli", "--help"],
                            capture_output=True, text=True, check=True).stdout
    assert sortie.startswith("usage: libroubli")


def _demande(donnees, courtier, statut="envoyee", echeance="2026-10-31", destinataire=None):
    with Stockage(donnees / "libroubli.sqlite") as st:
        st._cx.execute(
            "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance, ref,"
            " maj_le, destinataire) VALUES (?, 'rgpd', ?, '2026-10-01', ?, 'abc',"
            " '2026-10-01', ?)", (courtier, statut, echeance, destinataire))
        st._cx.commit()


def test_adresse_corrigee_pas_de_relance_mais_nouvelle_demande(registre_test, donnees, capsys,
                                                               monkeypatch):
    ecrire_profil(donnees)
    _demande(donnees, "fr-exemple", destinataire="ancienne@fr.example")
    assert lancer(registre_test, donnees, "relancer") == 0
    sortie = capsys.readouterr().out
    assert "a corrigé son adresse" in sortie and "Aucune lettre à envoyer" in sortie
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    assert lancer(registre_test, donnees, "envoyer", "--confirmer", "--max", "1") == 0
    lien = FausseMessagerie.instances[-1].ouverts[0]
    assert lien.startswith("mailto:dpo@fr.example") and "RELANCE" not in lien
    d = demandes(donnees)[0]
    assert d["statut"] == "envoyee" and d["destinataire"] == "dpo@fr.example"
    assert d["envoyee_le"] != "2026-10-01"


def test_marquer_non_envoyee_rouvre_la_lettre(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setattr(builtins, "input", lambda invite="": "t")
    lancer(registre_test, donnees, "envoyer", "--confirmer")
    ref = next(d["ref"] for d in demandes(donnees) if d["courtier_id"] == "us-reseau-a")
    assert lancer(registre_test, donnees, "marquer", f"[ref {ref}]", "non_envoyee") == 0
    assert {d["courtier_id"] for d in demandes(donnees)} == {"fr-exemple", "us-exemple"}
    capsys.readouterr()
    lancer(registre_test, donnees, "envoyer")
    assert "privacy@reseau.example" in capsys.readouterr().out
    assert lancer(registre_test, donnees, "marquer", "inconnu", "non_envoyee") == 2


def _courtier_formulaire(registre_test):
    (registre_test / "courtiers" / "us-formulaire.yaml").write_text(
        "id: us-formulaire\nnom: US Formulaire\ndomaines: [form.example]\npays: US\n"
        "categorie: people_search\nmethode: formulaire\n"
        "formulaire_url: https://form.example/optout\n"
        "source_url: https://form.example/optout\nverifie_le: '2026-12-15'\n",
        encoding="utf-8")


def test_marquer_envoyee_ouvre_le_suivi_d_un_formulaire(registre_test, donnees, capsys):
    _courtier_formulaire(registre_test)
    ecrire_profil(donnees)
    assert lancer(registre_test, donnees, "marquer", "us-formulaire", "envoyee") == 0
    assert "démarche par formulaire notée" in capsys.readouterr().out
    d = demandes(donnees)[0]
    assert (d["courtier_id"], d["loi_id"], d["statut"]) == ("us-formulaire", "rgpd", "envoyee")
    # Un courtier joignable par email passe par `envoyer`, pas par `marquer`.
    assert lancer(registre_test, donnees, "marquer", "fr-exemple", "envoyee") == 2
    assert lancer(registre_test, donnees, "marquer", "us-formulaire", "confirmee") == 0


def test_relancer_renvoie_au_formulaire(registre_test, donnees, capsys):
    _courtier_formulaire(registre_test)
    ecrire_profil(donnees)
    _demande(donnees, "us-formulaire")
    assert lancer(registre_test, donnees, "relancer") == 0
    assert "https://form.example/optout" in capsys.readouterr().out


def test_statut_liste_ce_qu_il_reste_a_faire(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _demande(donnees, "fr-exemple", statut="relancee")
    _demande(donnees, "us-exemple", statut="action_requise")
    _demande(donnees, "us-reseau-a", statut="envoyee", echeance="2999-01-01")
    assert lancer(registre_test, donnees, "statut") == 0
    sortie = capsys.readouterr().out
    assert "À faire :" in sortie
    assert "fr-exemple : relance sans réponse" in sortie and "cnil.fr/fr/plaintes" in sortie
    assert "us-exemple : le courtier attend une action" in sortie
    assert "us-reseau-a :" not in sortie


def test_statut_sans_registre_ni_profil(tmp_path, donnees, capsys):
    _demande(donnees, "fr-exemple", statut="relancee")
    assert cli.main(["--registre", str(tmp_path / "absent"), "--donnees", str(donnees),
                     "statut"]) == 0
    sortie = capsys.readouterr().out
    assert "relance sans réponse" in sortie and "Plainte" not in sortie


def test_envoyer_avertit_des_fiches_de_plus_d_un_an(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    lancer(registre_test, donnees, "envoyer")
    assert "datent de plus d'un an" not in capsys.readouterr().out
    fiche = registre_test / "courtiers" / "fr-exemple.yaml"
    # Date nue : YAML la lit comme une date, pas comme un texte.
    fiche.write_text(fiche.read_text(encoding="utf-8").replace("'2026-12-15'", "2020-01-01"),
                     encoding="utf-8")
    lancer(registre_test, donnees, "envoyer")
    assert "1 fiche(s) du registre datent de plus d'un an" in capsys.readouterr().out


def test_lettre_longue_rappelle_de_coller(registre_test, donnees, capsys, monkeypatch):
    ecrire_profil(donnees)
    monkeypatch.setenv("LIBROUBLI_MAILTO_MAX", "200")
    monkeypatch.setattr(builtins, "input", lambda invite="": "")
    lancer(registre_test, donnees, "envoyer", "--confirmer", "--max", "1")
    assert "Collez-le dans le message" in capsys.readouterr().out


def test_envoyer_json_sans_identite_ni_corps(registre_test, donnees, capsys):
    ecrire_profil(donnees, conserver_domaines=["us.example"])
    assert lancer(registre_test, donnees, "envoyer", "--json") == 0
    sortie = capsys.readouterr()
    resultat = json.loads(sortie.out)  # rien d'autre que du JSON sur la sortie standard
    assert resultat["simulation"] is True
    assert {l["destinataire"] for l in resultat["lettres"]} == {
        "dpo@fr.example", "privacy@reseau.example"}
    assert resultat["lettres"][0].keys() == {"destinataire", "objet", "loi", "langue", "courtiers"}
    assert "Lovelace" not in sortie.out and "ada@moi.example" not in sortie.out
    assert "Conservé : US Exemple" in sortie.err
    assert FausseMessagerie.instances == [] and demandes(donnees) == []


def test_json_refuse_avec_confirmer(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    assert lancer(registre_test, donnees, "envoyer", "--json", "--confirmer") == 2
    assert FausseMessagerie.instances == [] and demandes(donnees) == []
    assert capsys.readouterr().out == ""


def test_statut_json(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _demande(donnees, "fr-exemple", statut="relancee")
    assert lancer(registre_test, donnees, "statut", "--json") == 0
    resultat = json.loads(capsys.readouterr().out)
    assert resultat["demandes"][0]["courtier_id"] == "fr-exemple"
    assert "cnil.fr/fr/plaintes" in resultat["a_faire"][0]


def test_marquer_prolongee_repousse_l_echeance(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    _demande(donnees, "fr-exemple", echeance="2026-10-31")
    assert lancer(registre_test, donnees, "marquer", "abc", "prolongee") == 0
    assert "échéance repoussée au 2026-12-30" in capsys.readouterr().out  # 60 jours, RGPD
    d = demandes(donnees)[0]
    assert d["echeance"] == "2026-12-30" and d["statut"] == "envoyee"
    assert lancer(registre_test, donnees, "marquer", "inconnu", "prolongee") == 2


def test_prolongee_sans_effet_pour_une_demande_volontaire(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    with Stockage(donnees / "libroubli.sqlite") as st:
        st.importer_demande("us-exemple", "volontaire", "envoyee",
                            cli.date(2026, 10, 1), cli.date(2026, 10, 31))
    assert lancer(registre_test, donnees, "marquer", "us-exemple", "prolongee") == 0
    assert "ne prévoit pas de prolongation" in capsys.readouterr().out
    assert demandes(donnees)[0]["echeance"] == "2026-10-31"


def test_vise_ue_ecarte_les_courtiers_sans_lien_avec_l_europe(registre_test, donnees, capsys):
    ecrire_profil(donnees)
    lancer(registre_test, donnees, "envoyer")
    sortie = capsys.readouterr().out
    assert "3 courtier(s) retenu(s) sont installés hors de l'EEE" in sortie
    assert "privacy@us.example" in sortie
    fiche = registre_test / "courtiers" / "us-reseau-a.yaml"
    fiche.write_text(fiche.read_text(encoding="utf-8") + "vise_ue: true\n", encoding="utf-8")
    lancer(registre_test, donnees, "envoyer", "--vise-ue")
    sortie = capsys.readouterr().out
    assert "dpo@fr.example" in sortie and "us-reseau-a" in sortie
    assert "privacy@us.example" not in sortie and "us-reseau-b" not in sortie
    assert "hors de l'EEE" not in sortie


def test_registre_introuvable_dit_quoi_faire(tmp_path, donnees, capsys):
    ecrire_profil(donnees)
    assert cli.main(["--registre", str(tmp_path / "absent"), "--donnees", str(donnees),
                     "envoyer"]) == 2
    assert "Lancez la commande depuis le dossier libroubli" in capsys.readouterr().err
