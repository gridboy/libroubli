import os
import stat
from datetime import date

import pytest

from libroubli.juridiction import Choix
from libroubli.lettres import Lettre
from libroubli.stockage import Stockage

J0 = date(2026, 12, 15)


def lettre(ids=("a", "b"), dest="Privacy@Example.com", ref="REF-1", delai=30):
    choix = Choix(loi_id="rgpd", langue="fr", delai_jours=delai,
                  autorite_id=None, retrait_volontaire=False)
    return Lettre(destinataire=dest, objet="o", corps="c",
                  courtier_ids=tuple(ids), choix=choix, ref=ref)


@pytest.fixture
def st(tmp_path):
    with Stockage(tmp_path / "h.db") as s:
        yield s


def par_id(st):
    return {d["courtier_id"]: d for d in st.demandes()}


def test_envoi_cree_demandes_du_groupe(st):
    st.enregistrer_envoi(lettre(), J0)
    d = par_id(st)
    assert set(d) == {"a", "b"}
    assert all(x["statut"] == "envoyee" for x in d.values())
    assert d["a"]["loi_id"] == "rgpd" and d["a"]["ref"] == "REF-1"
    assert d["a"]["envoyee_le"] == "2026-12-15"
    assert st.deja_demande("a") and not st.deja_demande("z")


def test_echeance_rgpd(st):
    st.enregistrer_envoi(lettre(), J0)
    assert par_id(st)["a"]["echeance"] == "2027-01-14"


def test_envois_du_jour_compte_les_lettres(st):
    st.enregistrer_envoi(lettre(), J0)
    st.enregistrer_envoi(lettre(ids=("c",), dest="x@y.fr"), J0)
    st.enregistrer_envoi(lettre(ids=("d",), dest="z@y.fr"), date(2026, 12, 16))
    assert st.envois_du_jour(J0) == 2
    assert st.envois_du_jour(date(2026, 12, 16)) == 1
    assert st.envois_du_jour(date(2026, 12, 17)) == 0


def test_a_relancer(st):
    st.enregistrer_envoi(lettre(), J0)
    assert st.a_relancer(date(2027, 1, 14)) == []
    assert st.a_relancer(date(2027, 1, 15)) == ["a", "b"]
    st.changer_statut("a", "confirmee")
    assert st.a_relancer(date(2027, 1, 15)) == ["b"]


def test_relance_change_statut(st):
    st.enregistrer_envoi(lettre(), J0)
    j1 = date(2027, 1, 20)
    st.enregistrer_envoi(lettre(ref="REF-2", delai=15), j1)
    a = par_id(st)["a"]
    assert a["statut"] == "relancee"
    assert a["envoyee_le"] == "2026-12-15"
    assert a["relancee_le"] == "2027-01-20"
    assert a["echeance"] == "2027-02-03"  # 14 jours après la relance, pas un nouveau délai légal
    assert a["ref"] == "REF-1"
    assert st.a_relancer(date(2027, 3, 1)) == []


def test_statut_invalide(st):
    st.enregistrer_envoi(lettre(), J0)
    with pytest.raises(ValueError):
        st.changer_statut("a", "inconnu")


def test_changer_statut_par_ref_marque_tout_le_groupe(st):
    st.enregistrer_envoi(lettre(ids=("a", "b"), ref="REF-1"), J0)
    st.enregistrer_envoi(lettre(ids=("c",), dest="x@y.fr", ref="REF-2"), J0)
    assert st.changer_statut_par_ref("REF-1", "refusee") == ["a", "b"]
    d = par_id(st)
    assert d["a"]["statut"] == d["b"]["statut"] == "refusee"
    assert d["c"]["statut"] == "envoyee"


def test_changer_statut_par_ref_inconnue(st):
    st.enregistrer_envoi(lettre(), J0)
    assert st.changer_statut_par_ref("absente", "refusee") == []
    with pytest.raises(ValueError):
        st.changer_statut_par_ref("REF-1", "inconnu")


def test_changer_statut_courtier_inconnu(st):
    with pytest.raises(KeyError):
        st.changer_statut("zz", "refusee")


def test_destinataire_note_en_minuscules(st):
    st.enregistrer_envoi(lettre(), J0)
    assert par_id(st)["a"]["destinataire"] == "privacy@example.com"


def test_deja_demande_faux_si_l_adresse_a_change_sans_reponse(st):
    st.enregistrer_envoi(lettre(), J0)
    assert st.deja_demande("a") and st.deja_demande("a", "PRIVACY@example.com")
    assert not st.deja_demande("a", "dpo@autre.example")
    st.changer_statut("a", "confirmee")  # le courtier a répondu : l'ancienne adresse marchait
    assert st.deja_demande("a", "dpo@autre.example")


def test_adresse_corrigee_remet_la_demande_a_zero(st):
    st.enregistrer_envoi(lettre(), J0)
    st.enregistrer_envoi(lettre(ref="REF-2"), date(2027, 1, 20))  # relance, même adresse
    st.enregistrer_acces(lettre(), date(2027, 2, 10))
    st.enregistrer_envoi(lettre(dest="dpo@autre.example", ref="REF-3"), date(2027, 2, 20))
    a = par_id(st)["a"]
    assert (a["statut"], a["envoyee_le"], a["echeance"], a["ref"]) == (
        "envoyee", "2027-02-20", "2027-03-22", "REF-3")
    assert a["relancee_le"] is None and a["acces_le"] is None
    assert a["destinataire"] == "dpo@autre.example"


def test_base_ancienne_recoit_la_colonne_destinataire(tmp_path):
    import sqlite3
    chemin = tmp_path / "h.db"
    cx = sqlite3.connect(chemin)
    cx.execute("CREATE TABLE demandes (id INTEGER PRIMARY KEY, courtier_id TEXT NOT NULL UNIQUE,"
               " loi_id TEXT NOT NULL, statut TEXT NOT NULL, envoyee_le TEXT NOT NULL,"
               " echeance TEXT NOT NULL, relancee_le TEXT, ref TEXT, maj_le TEXT NOT NULL)")
    cx.execute("INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance, maj_le)"
               " VALUES ('a','rgpd','envoyee','2026-10-01','2026-10-31','2026-10-01')")
    cx.commit()
    cx.close()
    with Stockage(chemin) as s:
        # Adresse d'origine inconnue : on ne peut pas conclure qu'elle a changé.
        assert s.deja_demande("a", "dpo@autre.example")
        assert s.demandes()[0]["destinataire"] is None


def test_supprimer_par_id_ou_par_reference(st):
    st.enregistrer_envoi(lettre(), J0)
    assert st.supprimer("a") == ["a"]
    assert st.supprimer("REF-1") == ["b"]
    assert st.supprimer("REF-1") == [] and st.demandes() == []


def test_fichier_cree_en_0600(tmp_path):
    chemin = tmp_path / "h.db"
    Stockage(chemin).fermer()
    assert stat.S_IMODE(os.stat(chemin).st_mode) == 0o600


def test_persistance(tmp_path):
    chemin = tmp_path / "h.db"
    with Stockage(chemin) as s:
        s.enregistrer_envoi(lettre(), J0)
    with Stockage(chemin) as s:
        assert s.deja_demande("a")


@pytest.mark.parametrize("statut", ["relancee", "confirmee", "refusee", "action_requise"])
def test_autre_statut_laisse_intact(st, statut):
    st.enregistrer_envoi(lettre(ids=("a",)), J0)
    if statut == "relancee":
        st.enregistrer_envoi(lettre(ids=("a",), ref="REF-2"), date(2027, 1, 20))
    else:
        st.changer_statut("a", statut)
    avant = par_id(st)["a"]
    st.enregistrer_envoi(lettre(ids=("a", "n"), ref="REF-3", delai=7), date(2027, 3, 1))
    assert par_id(st)["a"] == avant
    assert par_id(st)["n"]["statut"] == "envoyee"


def test_ids_dupliques_dans_une_lettre(st):
    st.enregistrer_envoi(lettre(ids=("a", "a")), J0)
    assert par_id(st)["a"]["statut"] == "envoyee"
    assert len(st.demandes()) == 1


def test_aucune_empreinte_du_destinataire(st):
    st.enregistrer_envoi(lettre(), J0)
    assert st._cx.execute("SELECT destinataire_hash FROM envois").fetchone()[0] == ""


def test_importer_demande_historique(st):
    st.importer_demande("a", "rgpd", "relancee", date(2026, 10, 1), date(2026, 10, 31),
                        date(2026, 11, 5))
    d = par_id(st)["a"]
    assert (d["statut"], d["loi_id"], d["envoyee_le"], d["echeance"], d["relancee_le"]) == (
        "relancee", "rgpd", "2026-10-01", "2026-10-31", "2026-11-05")
    assert st.deja_demande("a")
    with pytest.raises(ValueError):
        st.importer_demande("b", "rgpd", "inconnu", date(2026, 10, 1), date(2026, 10, 31))
    # une demande existante n'est pas écrasée
    st.importer_demande("a", "ccpa", "envoyee", date(2026, 1, 1), date(2026, 2, 1))
    assert par_id(st)["a"]["loi_id"] == "rgpd"


def test_relance_garde_la_reference_d_origine(st):
    st.enregistrer_envoi(lettre(ids=("a",), ref="ORIGINE"), J0)
    st.enregistrer_envoi(lettre(ids=("a",), ref="NOUVELLE"), date(2027, 2, 1))
    d = par_id(st)["a"]
    assert d["statut"] == "relancee" and d["ref"] == "ORIGINE"


def test_relance_renseigne_une_reference_absente(st):
    st.importer_demande("a", "rgpd", "envoyee", J0, date(2027, 1, 14))
    assert par_id(st)["a"]["ref"] is None
    st.enregistrer_envoi(lettre(ids=("a",), ref="NOUVELLE"), date(2027, 2, 1))
    assert par_id(st)["a"]["ref"] == "NOUVELLE"


def test_a_verifier_confirmee_ou_relance_expiree(st):
    st.enregistrer_envoi(lettre(ids=("a",)), J0)
    st.enregistrer_envoi(lettre(ids=("b",), dest="b@y.fr"), J0)
    st.enregistrer_envoi(lettre(ids=("c",), dest="c@y.fr"), J0)
    st.changer_statut("a", "confirmee")
    st.enregistrer_envoi(lettre(ids=("b",), dest="b@y.fr"), date(2027, 1, 20))  # relance
    assert st.a_verifier(date(2027, 1, 20)) == ["a"]
    assert st.a_verifier(date(2027, 3, 1)) == ["a", "b"]


def test_enregistrer_acces(st):
    st.enregistrer_envoi(lettre(), J0)
    st.changer_statut("a", "confirmee")
    st.changer_statut("b", "confirmee")
    st.enregistrer_acces(lettre(), date(2027, 2, 1))
    d = par_id(st)
    assert d["a"]["acces_le"] == "2027-02-01" and d["a"]["statut"] == "confirmee"
    assert st.a_verifier(date(2027, 2, 2)) == []
    assert st.envois_du_jour(date(2027, 2, 1)) == 1


def test_acces_renseigne_une_reference_absente(st):
    st.importer_demande("a", "rgpd", "confirmee", J0, date(2027, 1, 14))
    st.enregistrer_acces(lettre(ids=("a",), ref="NOUVELLE"), date(2027, 2, 1))
    assert st.changer_statut_par_ref("NOUVELLE", "refusee") == ["a"]


def test_base_ancienne_recoit_la_colonne_acces(tmp_path):
    import sqlite3
    chemin = tmp_path / "ancienne.db"
    cx = sqlite3.connect(chemin)
    cx.executescript("""
        CREATE TABLE demandes (id INTEGER PRIMARY KEY, courtier_id TEXT NOT NULL UNIQUE,
            loi_id TEXT NOT NULL, statut TEXT NOT NULL, envoyee_le TEXT NOT NULL,
            echeance TEXT NOT NULL, relancee_le TEXT, ref TEXT, maj_le TEXT NOT NULL);
        INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le, echeance, maj_le)
            VALUES ('a', 'rgpd', 'confirmee', '2026-12-15', '2027-01-14', '2026-12-20');
    """)
    cx.close()
    with Stockage(chemin) as s:
        assert s.demandes()[0]["acces_le"] is None
        assert s.a_verifier(J0) == ["a"]


def test_envois_depuis_horodatage(st):
    from datetime import datetime
    st.enregistrer_envoi(lettre(ids=("a",)), J0, datetime(2026, 12, 15, 9, 0))
    st.enregistrer_envoi(lettre(ids=("b",), dest="b@y.fr"), J0, datetime(2026, 12, 15, 10, 30))
    st.enregistrer_acces(lettre(ids=("a",)), J0, datetime(2026, 12, 15, 10, 45))
    assert st.envois_depuis(datetime(2026, 12, 15, 10, 0)) == [
        datetime(2026, 12, 15, 10, 30), datetime(2026, 12, 15, 10, 45)]


def test_base_ancienne_recoit_l_horodatage(tmp_path):
    import sqlite3
    from datetime import datetime
    chemin = tmp_path / "ancienne.db"
    cx = sqlite3.connect(chemin)
    cx.executescript("""
        CREATE TABLE envois (id INTEGER PRIMARY KEY, jour TEXT NOT NULL,
            destinataire_hash TEXT NOT NULL);
        INSERT INTO envois (jour, destinataire_hash) VALUES ('2026-12-15', 'x');
    """)
    cx.close()
    with Stockage(chemin) as s:
        assert s.envois_du_jour(J0) == 1
        assert s.envois_depuis(datetime(2000, 1, 1)) == []
        s.enregistrer_envoi(lettre(), J0)
        assert s.envois_du_jour(J0) == 2
