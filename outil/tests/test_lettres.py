import re
from dataclasses import replace
from datetime import date

import pytest

from libroubli.lettres import OBJETS, Lettre, regrouper, rediger
from libroubli.profil import Profil
from libroubli.registre import charger_registre


@pytest.fixture
def registre(registre_test):
    return charger_registre(registre_test)


def _profil(**kw):
    base = dict(prenom="Jean", nom="Dupont", emails=["jean@x.fr"], pays_residence="FR")
    return Profil(**{**base, **kw})


def _groupe(registre, *ids):
    return [registre.courtiers[i] for i in ids]


def test_regrouper_email_partage(registre):
    groupes = regrouper(registre.courtiers.values())
    tailles = {tuple(c.id for c in g) for g in groupes}
    assert ("us-reseau-a", "us-reseau-b") in tailles
    assert len(groupes) == 3


def test_regrouper_insensible_casse_et_exclut_sans_email(registre):
    a, b = registre.courtiers["us-reseau-a"], registre.courtiers["us-reseau-b"]
    b = replace(b, email="PRIVACY@Reseau.example")
    sans = replace(registre.courtiers["us-exemple"], email=None)
    assert [[c.id for c in g] for g in regrouper([a, sans, b])] == [["us-reseau-a", "us-reseau-b"]]


def test_rgpd_fr_cite_articles(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    assert isinstance(lettre, Lettre)
    assert lettre.destinataire == "dpo@fr.example"
    for mot in ("article 17", "article 21", "CNIL"):
        assert mot in lettre.corps
    assert "Jean Dupont" in lettre.corps
    assert lettre.objet.startswith("Demande d'effacement de données personnelles (article 17 RGPD)")


def test_fr_vers_us_retrait_volontaire(registre):
    lettre = rediger(_profil(), _groupe(registre, "us-exemple"), registre)
    assert lettre.choix.langue == "en"
    assert "Article 3.2" in lettre.corps
    assert "remove all listings" in lettre.corps
    assert lettre.objet.startswith("GDPR Article 17 erasure request")


def test_groupe_nomme_tous(registre):
    lettre = rediger(_profil(), _groupe(registre, "us-reseau-a", "us-reseau-b"), registre)
    assert "Réseau A" in lettre.corps and "Réseau B" in lettre.corps
    assert lettre.courtier_ids == ("us-reseau-a", "us-reseau-b")
    assert lettre.destinataire == "privacy@reseau.example"


def test_groupe_sans_nom_en_double(registre):
    a, b = _groupe(registre, "us-reseau-a", "us-reseau-b")
    b = replace(b, nom=a.nom)
    seul = rediger(_profil(), [a], registre)
    lettre = rediger(_profil(), [a, b], registre)
    assert lettre.corps.count(a.nom) == seul.corps.count(a.nom)
    assert lettre.courtier_ids == ("us-reseau-a", "us-reseau-b")


def test_nom_accentue(registre):
    lettre = rediger(_profil(prenom="Élodie", nom="O'Brien"), _groupe(registre, "fr-exemple"), registre)
    assert "Élodie O'Brien" in lettre.corps


def test_objet_porte_ref(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    m = re.search(r" \[ref ([0-9a-f]{8})\]$", lettre.objet)
    assert m and m.group(1) == lettre.ref


def test_relance_cite_date(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre,
                     type_="relance", date_envoi=date(2026, 10, 1))
    assert "01/10/2026" in lettre.corps
    assert lettre.objet.startswith("RELANCE : ")
    assert lettre.ref in lettre.corps


def test_relance_en_date_iso(registre):
    lettre = rediger(_profil(), _groupe(registre, "us-exemple"), registre,
                     type_="relance", date_envoi=date(2026, 10, 1))
    assert "2026-10-01" in lettre.corps
    assert lettre.objet.startswith("REMINDER: ")


def test_pas_de_ligne_vide_identite(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    assert "Téléphone" not in lettre.corps


def test_plusieurs_emails_et_contact(registre):
    p = _profil(emails=["a@x.fr", "b@y.fr"], email_contact="b@y.fr")
    fr = rediger(p, _groupe(registre, "fr-exemple"), registre)
    assert "a@x.fr" not in fr.corps
    assert "Merci de répondre à b@y.fr" in fr.corps
    en = rediger(p, _groupe(registre, "us-exemple"), registre)
    assert "a@x.fr" not in en.corps
    assert "Please reply to b@y.fr" in en.corps


def test_citer_tous_emails(registre):
    p = _profil(emails=["a@x.fr", "b@y.fr"], email_contact="b@y.fr", citer_tous_emails=True)
    for cid in ("fr-exemple", "us-exemple"):
        corps = rediger(p, _groupe(registre, cid), registre).corps
        assert "a@x.fr" in corps and "b@y.fr" in corps


def test_minimum_de_donnees(registre):
    p = _profil(adresses=["12 rue Secrète, Paris"], telephones=["+33 6 99 88 77 66"])
    c = registre.courtiers["fr-exemple"]
    corps = rediger(p, [c], registre).corps
    assert "rue Secrète" not in corps and "+33 6 99" not in corps
    corps = rediger(p, [replace(c, identifiants_requis=("telephone",))], registre).corps
    assert "+33 6 99" in corps and "rue Secrète" not in corps


@pytest.mark.parametrize("type_", ["demande", "relance"])
@pytest.mark.parametrize("courtier", ["fr-exemple", "us-exemple"])
@pytest.mark.parametrize("pays,etat", [("FR", None), ("US", "CA"), ("GB", None)])
def test_pas_de_triple_saut_de_ligne(registre, type_, courtier, pays, etat):
    p = _profil(pays_residence=pays, etat_residence=etat, ville="Paris",
                adresses=["1 rue A"], telephones=["+33 1"], alias=["JD"])
    c = replace(registre.courtiers[courtier], identifiants_requis=("adresse", "telephone", "alias", "ville"))
    corps = rediger(p, [c], registre, type_=type_, date_envoi=date(2026, 10, 1)).corps
    assert "\n\n\n" not in corps
    assert not corps.startswith("\n")


def test_ccpa_et_volontaire_se_rendent(registre):
    ca = rediger(_profil(pays_residence="US", etat_residence="CA"), _groupe(registre, "us-exemple"), registre)
    assert ca.choix.loi_id == "ccpa"
    assert ca.objet.startswith("CCPA request to delete and opt out of sale/sharing")
    tx = rediger(_profil(pays_residence="US", etat_residence="TX"), _groupe(registre, "us-exemple"), registre)
    assert tx.objet.startswith("Request to remove my personal information")


def test_objets_couvrent_tous_les_modeles(registre):
    for loi_id in registre.lois:
        for langue in registre.lois[loi_id].langues:
            for t in ("demande", "relance"):
                assert (loi_id, langue, t) in OBJETS


def test_refs_distinctes_par_appel(registre):
    g = _groupe(registre, "fr-exemple")
    assert rediger(_profil(), g, registre).ref != rediger(_profil(), g, registre).ref


def test_groupe_vide_ou_sans_email(registre):
    with pytest.raises(ValueError):
        rediger(_profil(), [], registre)
    with pytest.raises(ValueError, match="fr-exemple"):
        rediger(_profil(), [replace(registre.courtiers["fr-exemple"], email=None)], registre)


def test_autorite_cnil_pour_residents_francais(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    assert "CNIL" in lettre.corps


def test_autorite_generique_hors_france_fr(registre):
    for type_ in ("demande", "relance"):
        lettre = rediger(_profil(pays_residence="DE"), _groupe(registre, "fr-exemple"),
                         registre, type_=type_, date_envoi=date(2026, 10, 1))
        assert "CNIL" not in lettre.corps
        assert "l'autorité de protection des données de mon pays de résidence" in lettre.corps


def test_relance_en_generique_hors_france(registre):
    c = replace(registre.courtiers["us-exemple"], vise_ue="true")
    lettre = rediger(_profil(pays_residence="DE"), [c], registre, type_="relance",
                     date_envoi=date(2026, 10, 1))
    assert "the data protection authority of my country of residence" in lettre.corps
    assert "CNIL" not in lettre.corps and "CNIL" not in lettre.objet


def test_relance_plainte_si_rgpd_proprement_dit(registre):
    fr = rediger(_profil(), _groupe(registre, "fr-exemple"), registre, type_="relance",
                 date_envoi=date(2026, 10, 1))
    assert "plainte" in fr.corps and "CNIL" in fr.corps
    c = replace(registre.courtiers["us-exemple"], vise_ue="true")
    en = rediger(_profil(), [c], registre, type_="relance", date_envoi=date(2026, 10, 1))
    assert "complaint" in en.corps


def test_relance_sans_menace_pour_retrait_volontaire(registre):
    for vise in ("inconnu", "false"):
        c = replace(registre.courtiers["us-exemple"], vise_ue=vise)
        en = rediger(_profil(), [c], registre, type_="relance", date_envoi=date(2026, 10, 1))
        assert en.choix.retrait_volontaire
        assert "complaint" not in en.corps and "CNIL" not in en.corps
        assert "without further delay" in en.corps


def test_volontaire_gb_ne_renonce_pas_aux_droits(registre):
    lettre = rediger(_profil(pays_residence="GB"), _groupe(registre, "us-exemple"), registre)
    assert lettre.choix.loi_id == "volontaire"
    assert "do not rely on any statutory right" not in lettre.corps
    assert "data-protection law that applies to you" in lettre.corps
    assert "courtesy" in lettre.corps


def test_relance_cite_la_reference_d_origine(registre):
    for courtier in ("fr-exemple", "us-exemple"):
        lettre = rediger(_profil(), _groupe(registre, courtier), registre, type_="relance",
                         date_envoi=date(2026, 10, 1), ref="deadbeef")
        assert lettre.ref == "deadbeef"
        assert lettre.objet.endswith("[ref deadbeef]")
        assert "deadbeef" in lettre.corps


def test_ref_absente_tire_un_jeton(registre):
    a = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    b = rediger(_profil(), _groupe(registre, "fr-exemple"), registre)
    assert re.fullmatch(r"[0-9a-f]{8}", a.ref) and a.ref != b.ref


def test_ccpa_relance_cite_la_reference(registre):
    c = replace(registre.courtiers["us-exemple"], pays="US")
    lettre = rediger(_profil(pays_residence="US", etat_residence="CA"), [c], registre,
                     type_="relance", date_envoi=date(2026, 10, 1), ref="cafe0001")
    assert lettre.corps.count("cafe0001") == 2


def test_modele_rendu_en_bac_a_sable(registre, registre_test):
    from jinja2.exceptions import SecurityError
    profil = Profil(prenom="A", nom="B", emails=["a@b.example"], pays_residence="FR")
    modele = registre_test / "modeles" / "rgpd" / "fr" / "demande.txt.j2"
    modele.write_text("{{ ''.__class__.__mro__[1].__subclasses__() }}", encoding="utf-8")
    groupe = [registre.courtiers["fr-exemple"]]
    with pytest.raises(SecurityError):
        rediger(profil, groupe, registre)


def test_acces_rgpd_fr(registre):
    lettre = rediger(_profil(), _groupe(registre, "fr-exemple"), registre,
                     type_="acces", date_envoi=date(2026, 10, 1), ref="abc")
    assert "article 15" in lettre.corps and "01/10/2026" in lettre.corps
    assert "Référence : abc" in lettre.corps
    assert lettre.objet == "Demande d'accès aux données personnelles (article 15 RGPD) [ref abc]"


def test_acces_volontaire_n_invoque_aucun_droit(registre):
    p = _profil(pays_residence="US", etat_residence="TX")
    lettre = rediger(p, _groupe(registre, "us-exemple"), registre, type_="acces")
    assert lettre.choix.loi_id == "volontaire"
    assert "Article" not in lettre.corps and "§" not in lettre.corps


def test_regrouper_separe_les_pays_et_vise_ue(registre):
    a, b = _groupe(registre, "us-reseau-a", "us-reseau-b")
    assert len(regrouper([a, replace(b, pays="FR")])) == 2
    assert len(regrouper([a, replace(b, vise_ue="true")])) == 2
    assert len(regrouper([a, replace(b, pays="US-CA")])) == 1


def test_pages_citees_pour_leur_seul_courtier(registre):
    profil = _profil(pages={"us-reseau-a": ["https://reseau-a.example/jean-dupont"]})
    groupe = rediger(profil, _groupe(registre, "us-reseau-a", "us-reseau-b"), registre)
    assert "https://reseau-a.example/jean-dupont" in groupe.corps
    assert "Pages concerning me" in groupe.corps
    autre = rediger(profil, _groupe(registre, "us-exemple"), registre)
    assert "reseau-a.example" not in autre.corps and "Pages concerning me" not in autre.corps
