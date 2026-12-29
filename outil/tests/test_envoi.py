import shutil
from dataclasses import replace
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

from libroubli import envoi
from libroubli.envoi import (Bilan, MessagerieIndisponible,
                             MessagerieSysteme, PressePapiersIndisponible,
                             lien_mailto, preparer, traiter_lot)
from libroubli.juridiction import Choix
from libroubli.lettres import Lettre
from libroubli.stockage import Stockage

J0 = date(2026, 12, 15)


def lettre(i=0, corps="Bonjour,\nEfface-moi.", ids=None, objet="Objet"):
    choix = Choix(loi_id="rgpd", langue="fr", delai_jours=30,
                  autorite_id=None, retrait_volontaire=False)
    return Lettre(destinataire=f"dpo{i}@ex.example", objet=objet, corps=corps,
                  courtier_ids=tuple(ids or (f"c{i}",)), choix=choix, ref=f"R{i}")


class FausseMessagerie:
    def __init__(self):
        self.evenements = []

    def ouvrir(self, lien):
        self.evenements.append(("ouvrir", lien))

    def copier(self, texte):
        self.evenements.append(("copier", texte))

    def liens(self):
        return [v for k, v in self.evenements if k == "ouvrir"]


@pytest.fixture(autouse=True)
def _limite_fixe(monkeypatch):
    monkeypatch.setenv("LIBROUBLI_MAILTO_MAX", "1800")


@pytest.fixture
def st(tmp_path):
    with Stockage(tmp_path / "h.db") as s:
        yield s


def tout(batch):
    return set(range(len(batch)))


def test_lien_mailto_encode():
    corps = "Moi : Élodie O'Brien\nLigne 2 & suite = ok"
    lien = lien_mailto(lettre(corps=corps, objet="Demande é"))
    assert lien.startswith("mailto:dpo0@ex.example?subject=Demande%20%C3%A9&body=")
    assert "%C3%89lodie" in lien and "%0D%0A" in lien
    q = parse_qs(urlsplit(lien).query, keep_blank_values=True)
    assert q["body"][0].replace("\r\n", "\n") == corps
    assert q["subject"][0] == "Demande é"


def test_lien_sans_corps():
    assert "body=" not in lien_mailto(lettre(), avec_corps=False)


def test_lettre_courte_pas_copiee():
    o = preparer(lettre())
    assert o.corps_copie is False and len(o.lien) <= 1800


def test_lettre_longue_copiee(st):
    long = lettre(corps="x" * 3000)
    m = FausseMessagerie()
    traiter_lot([long], st, m, lambda b: tout(b), J0)
    o = preparer(long)
    assert o.corps_copie is True and "body=" not in o.lien
    assert m.evenements == [("copier", "x" * 3000), ("ouvrir", o.lien)]


def test_seules_confirmees_enregistrees(st):
    lettres = [lettre(i) for i in range(3)]
    m = FausseMessagerie()
    bilan = traiter_lot(lettres, st, m, lambda b: {0, 2}, J0)
    assert bilan == Bilan(2, 1, 0)
    assert {d["courtier_id"] for d in st.demandes()} == {"c0", "c2"}
    m2 = FausseMessagerie()
    traiter_lot(lettres, st, m2, lambda b: tout(b), J0)
    assert len(m2.liens()) == 1 and "dpo1%40" not in m2.liens()[0]
    assert m2.liens()[0].startswith("mailto:dpo1@ex.example")


def test_plafond_et_lots(st):
    appels = []

    def confirmer(batch):
        appels.append(len(batch))
        return tout(batch)

    bilan = traiter_lot([lettre(i) for i in range(25)], st, FausseMessagerie(),
                        confirmer, J0, max_par_jour=20, taille_lot=10)
    assert appels == [10, 10]
    assert bilan == Bilan(20, 0, 5)
    assert st.envois_du_jour(J0) == 20


def test_plafond_tient_compte_des_envois_existants(st):
    traiter_lot([lettre(i) for i in range(5)], st, FausseMessagerie(), tout, J0)
    bilan = traiter_lot([lettre(i) for i in range(5, 10)], st, FausseMessagerie(),
                        tout, J0, max_par_jour=7)
    assert bilan == Bilan(2, 0, 3)


def test_interruption(st):
    def boom(batch):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        traiter_lot([lettre(i) for i in range(3)], st, FausseMessagerie(), boom, J0)
    assert st.demandes() == []


def test_lot_deja_confirme_reste_enregistre_si_interruption(st):
    n = []

    def confirmer(batch):
        n.append(1)
        if len(n) == 2:
            raise KeyboardInterrupt
        return tout(batch)

    with pytest.raises(KeyboardInterrupt):
        traiter_lot([lettre(i) for i in range(4)], st, FausseMessagerie(),
                    confirmer, J0, taille_lot=2)
    assert {d["courtier_id"] for d in st.demandes()} == {"c0", "c1"}


def test_indices_hors_bornes_ignores(st):
    bilan = traiter_lot([lettre(0), lettre(1)], st, FausseMessagerie(),
                        lambda b: {0, 5, -1}, J0)
    assert bilan == Bilan(1, 1, 0)


def test_lettres_longues_une_par_une(st):
    m = FausseMessagerie()
    tailles = []

    def confirmer(batch):
        tailles.append(len(batch))
        return tout(batch)

    lettres = [lettre(0), lettre(1, corps="y" * 3000), lettre(2, corps="z" * 3000), lettre(3)]
    bilan = traiter_lot(lettres, st, m, confirmer, J0)
    assert tailles == [1, 1, 1, 1]
    copies = [v for k, v in m.evenements if k == "copier"]
    assert copies == ["y" * 3000, "z" * 3000]
    assert bilan == Bilan(4, 0, 0)


def test_premiere_demande_saute_courtiers_deja_demandes(st):
    traiter_lot([lettre(0, ids=("a", "b"))], st, FausseMessagerie(), tout, J0)
    m = FausseMessagerie()
    meme_adresse = replace(lettre(1, ids=("a", "b")), destinataire="dpo0@ex.example")
    bilan = traiter_lot([meme_adresse, lettre(2, ids=("b", "c"))],
                        st, m, tout, date(2026, 12, 16))
    assert len(m.liens()) == 1 and m.liens()[0].startswith("mailto:dpo2@")
    assert bilan == Bilan(1, 0, 0)


def test_relance_ne_saute_pas(st):
    traiter_lot([lettre(0, ids=("a",))], st, FausseMessagerie(), tout, J0)
    m = FausseMessagerie()
    bilan = traiter_lot([lettre(0, ids=("a",))], st, m, tout, date(2026, 12, 20),
                        relance=True)
    assert len(m.liens()) == 1 and bilan == Bilan(1, 0, 0)
    assert st.demandes()[0]["statut"] == "relancee"
    assert st.envois_du_jour(date(2026, 12, 20)) == 1


def test_presse_papiers_absent(monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(shutil, "which", lambda *_: None, raising=False)
    with pytest.raises(PressePapiersIndisponible) as e:
        MessagerieSysteme().copier("texte secret a@b.example")
    assert "secret" not in str(e.value) and "b.example" not in str(e.value)


def test_copier_essaie_la_commande_suivante(monkeypatch):
    appels = []

    def faux_run(cmd, **kw):
        appels.append((cmd[0], kw["input"]))
        if cmd[0] != "wl-copy":
            raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(envoi.subprocess, "run", faux_run)
    MessagerieSysteme().copier("é")
    assert [a[0] for a in appels] == ["pbcopy", "clip", "wl-copy"]
    assert appels[-1][1] == "é".encode("utf-8")


def test_clip_recoit_de_l_utf16le(monkeypatch):
    appels = {}

    def faux_run(cmd, **kw):
        appels[cmd[0]] = kw["input"]
        if cmd[0] != "clip":
            raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(envoi.subprocess, "run", faux_run)
    MessagerieSysteme().copier("Éloïse")
    assert appels["pbcopy"] == "Éloïse".encode("utf-8")
    assert appels["clip"] == "Éloïse".encode("utf-16-le")
    assert not appels["clip"].startswith(b"\xff\xfe")


def test_longueur_max_par_plateforme(monkeypatch):
    monkeypatch.delenv("LIBROUBLI_MAILTO_MAX", raising=False)
    monkeypatch.setattr(envoi.sys, "platform", "win32")
    assert envoi.longueur_max_mailto() == 1800
    monkeypatch.setattr(envoi.sys, "platform", "darwin")
    assert envoi.longueur_max_mailto() == 8000
    monkeypatch.setattr(envoi.sys, "platform", "linux")
    assert envoi.longueur_max_mailto() == 8000


@pytest.mark.parametrize("valeur,attendu", [("2500", 2500), ("0", 8000), ("-5", 8000),
                                            ("abc", 8000), ("", 8000)])
def test_longueur_max_variable(monkeypatch, valeur, attendu):
    monkeypatch.setattr(envoi.sys, "platform", "linux")
    monkeypatch.setenv("LIBROUBLI_MAILTO_MAX", valeur)
    assert envoi.longueur_max_mailto() == attendu


def test_traiter_lot_utilise_la_limite_de_la_plateforme(st, monkeypatch):
    monkeypatch.delenv("LIBROUBLI_MAILTO_MAX", raising=False)
    moyenne = lettre(corps="x" * 3000)
    monkeypatch.setattr(envoi.sys, "platform", "linux")
    m = FausseMessagerie()
    traiter_lot([moyenne], st, m, tout, J0)
    assert not any(k == "copier" for k, _ in m.evenements)
    monkeypatch.setattr(envoi.sys, "platform", "win32")
    m = FausseMessagerie()
    traiter_lot([lettre(1, corps="x" * 3000)], st, m, tout, J0)
    assert any(k == "copier" for k, _ in m.evenements)


def test_traiter_lot_parametre_longueur(st):
    m = FausseMessagerie()
    traiter_lot([lettre(corps="x" * 300)], st, m, tout, J0, longueur_max=100)
    assert any(k == "copier" for k, _ in m.evenements)


def test_ouvrir_echec(monkeypatch):
    monkeypatch.setattr(envoi.webbrowser, "open", lambda lien: False)
    with pytest.raises(MessagerieIndisponible) as e:
        MessagerieSysteme().ouvrir("mailto:a@b.example?subject=x")
    assert "b.example" not in str(e.value)


def test_ouvrir_ok(monkeypatch):
    vus = []
    monkeypatch.setattr(envoi.webbrowser, "open", lambda lien: vus.append(lien) or True)
    MessagerieSysteme().ouvrir("mailto:a@b.example")
    assert vus == ["mailto:a@b.example"]


class Horloge:
    """Horloge réglable : chaque lecture avance d'une minute."""
    def __init__(self, debut):
        self.t = debut

    def __call__(self):
        self.t += timedelta(minutes=1)
        return self.t


def test_plafond_horaire_arrete_et_donne_l_heure_de_reprise(st):
    h = Horloge(datetime(2026, 12, 15, 10, 0))
    bilan = traiter_lot([lettre(i) for i in range(30)], st, FausseMessagerie(), tout, J0,
                        max_par_heure=20, horloge=h)
    assert (bilan.confirmees, bilan.restantes) == (20, 10)
    assert bilan.reprise is not None
    premier = st.envois_depuis(datetime(2026, 12, 15, 9, 0))[0]
    assert bilan.reprise == premier + timedelta(hours=1)


def test_plafond_horaire_compte_les_envois_de_l_heure_passee(st):
    h = Horloge(datetime(2026, 12, 15, 10, 0))
    traiter_lot([lettre(i) for i in range(15)], st, FausseMessagerie(), tout, J0,
                max_par_heure=20, horloge=h)
    bilan = traiter_lot([lettre(i) for i in range(15, 30)], st, FausseMessagerie(), tout, J0,
                        max_par_heure=20, horloge=h)
    assert (bilan.confirmees, bilan.restantes) == (5, 10)
    h.t = datetime(2026, 12, 15, 12, 0)  # une heure plus tard, la fenêtre est vide
    bilan = traiter_lot([lettre(i) for i in range(20, 30)], st, FausseMessagerie(), tout, J0,
                        max_par_heure=20, horloge=h)
    assert (bilan.confirmees, bilan.restantes, bilan.reprise) == (10, 0, None)


def test_plafond_journalier_reste_prioritaire_sans_heure_de_reprise(st):
    h = Horloge(datetime(2026, 12, 15, 10, 0))
    bilan = traiter_lot([lettre(i) for i in range(30)], st, FausseMessagerie(), tout, J0,
                        max_par_jour=10, max_par_heure=20, horloge=h)
    assert (bilan.confirmees, bilan.restantes, bilan.reprise) == (10, 20, None)


def test_plafond_horaire_non_confirmees_ne_comptent_pas(st):
    h = Horloge(datetime(2026, 12, 15, 10, 0))
    traiter_lot([lettre(i) for i in range(5)], st, FausseMessagerie(), lambda b: set(), J0,
                max_par_heure=5, horloge=h)
    bilan = traiter_lot([lettre(i) for i in range(5)], st, FausseMessagerie(), tout, J0,
                        max_par_heure=5, horloge=h)
    assert bilan.confirmees == 5


def test_adresse_corrigee_la_demande_repart(st):
    traiter_lot([lettre(0, ids=("a",))], st, FausseMessagerie(), tout, J0)
    m = FausseMessagerie()
    bilan = traiter_lot([lettre(1, ids=("a",))], st, m, tout, date(2026, 12, 20))
    assert m.liens()[0].startswith("mailto:dpo1@") and bilan == Bilan(1, 0, 0)
    d = st.demandes()[0]
    assert (d["statut"], d["envoyee_le"], d["ref"], d["destinataire"]) == (
        "envoyee", "2026-12-20", "R1", "dpo1@ex.example")
