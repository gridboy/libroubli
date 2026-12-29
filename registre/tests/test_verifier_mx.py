import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))
from verifier_mx import domaines, sans_mx

FICHE = "id: {id}\nmethode: {methode}\nemail: dpo@{domaine}\n{extra}"


def _registre(tmp_path):
    (tmp_path / "courtiers").mkdir()
    for id_, methode, domaine, extra in (
            ("a", "email", "ok.example", ""), ("b", "email", "mort.example", ""),
            ("c", "email", "mort.example", ""), ("d", "email", "panne.example", ""),
            ("e", "email", "ferme.example", "sante: dead\n"),
            ("f", "formulaire", "form.example", "")):
        (tmp_path / "courtiers" / f"{id_}.yaml").write_text(
            FICHE.format(id=id_, methode=methode, domaine=domaine, extra=extra), encoding="utf-8")
    return tmp_path


def test_domaines_des_fiches_actives_par_email(tmp_path):
    assert domaines(_registre(tmp_path)) == {
        "ok.example": ["a"], "mort.example": ["b", "c"], "panne.example": ["d"]}


def test_sans_mx_exige_l_accord_des_deux_resolveurs(tmp_path):
    def interroger(domaine, resolveur):
        if domaine == "ok.example":
            return ["10 mx.ok.example."]
        if domaine == "panne.example":  # un résolveur muet : on ne conclut pas
            return [] if resolveur == "1.1.1.1" else None
        return []
    assert sans_mx(_registre(tmp_path), interroger) == {"mort.example": ["b", "c"]}
