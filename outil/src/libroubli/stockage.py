"""Historique local des demandes (SQLite). Les adresses des destinataires ne
sont stockées que sous forme de hachage SHA-256."""
from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from libroubli.lettres import Lettre

STATUTS = ("envoyee", "relancee", "confirmee", "refusee", "action_requise")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS demandes (
    id INTEGER PRIMARY KEY,
    courtier_id TEXT NOT NULL UNIQUE,
    loi_id TEXT NOT NULL,
    statut TEXT NOT NULL,
    envoyee_le TEXT NOT NULL,
    echeance TEXT NOT NULL,
    relancee_le TEXT,
    ref TEXT,
    maj_le TEXT NOT NULL,
    acces_le TEXT
);
CREATE TABLE IF NOT EXISTS envois (
    id INTEGER PRIMARY KEY,
    jour TEXT NOT NULL,
    destinataire_hash TEXT NOT NULL,
    horodatage TEXT
);
"""


class Stockage:
    def __init__(self, chemin: Path) -> None:
        chemin = Path(chemin)
        if not chemin.exists():
            # Crée le fichier en 0600 avant que SQLite ne l'ouvre ; os.close suit
            # aussitôt os.open, sans opération intermédiaire qui pourrait échouer.
            os.close(os.open(chemin, os.O_WRONLY | os.O_CREAT, 0o600))
        self._cx = sqlite3.connect(chemin)
        self._cx.row_factory = sqlite3.Row
        with self._cx:
            self._cx.executescript(_SCHEMA)
            colonnes = {r[1] for r in self._cx.execute("PRAGMA table_info(demandes)")}
            if "acces_le" not in colonnes:  # base créée avant l'ajout de cette colonne
                self._cx.execute("ALTER TABLE demandes ADD COLUMN acces_le TEXT")
            colonnes = {r[1] for r in self._cx.execute("PRAGMA table_info(envois)")}
            if "horodatage" not in colonnes:  # idem ; les anciens envois restent sans heure
                self._cx.execute("ALTER TABLE envois ADD COLUMN horodatage TEXT")

    def fermer(self) -> None:
        self._cx.close()

    def __enter__(self) -> "Stockage":
        return self

    def __exit__(self, *_exc) -> None:
        self.fermer()

    def _noter_envoi(self, lettre: Lettre, jour: date, instant: datetime | None) -> None:
        h = hashlib.sha256(lettre.destinataire.strip().lower().encode()).hexdigest()
        instant = instant or datetime.now()
        self._cx.execute(
            "INSERT INTO envois (jour, destinataire_hash, horodatage) VALUES (?, ?, ?)",
            (jour.isoformat(), h, instant.isoformat(timespec="seconds")))

    def enregistrer_envoi(self, lettre: Lettre, jour: date,
                          instant: datetime | None = None) -> None:
        j = jour.isoformat()
        echeance = (jour + timedelta(days=lettre.choix.delai_jours)).isoformat()
        with self._cx:
            self._noter_envoi(lettre, jour, instant)
            for cid in dict.fromkeys(lettre.courtier_ids):
                existe = self._cx.execute(
                    "SELECT statut FROM demandes WHERE courtier_id = ?", (cid,)).fetchone()
                if existe is None:
                    self._cx.execute(
                        "INSERT INTO demandes (courtier_id, loi_id, statut, envoyee_le,"
                        " echeance, ref, maj_le) VALUES (?, ?, 'envoyee', ?, ?, ?, ?)",
                        (cid, lettre.choix.loi_id, j, echeance, lettre.ref, j))
                elif existe["statut"] == "envoyee":
                    self._cx.execute(
                        "UPDATE demandes SET statut='relancee', loi_id=?, echeance=?,"
                        " relancee_le=?, ref=COALESCE(ref, ?), maj_le=? WHERE courtier_id=?",
                        (lettre.choix.loi_id, echeance, j, lettre.ref, j, cid))

    def enregistrer_acces(self, lettre: Lettre, jour: date,
                          instant: datetime | None = None) -> None:
        """Note la demande d'accès envoyée ; elle compte dans les plafonds."""
        j = jour.isoformat()
        with self._cx:
            self._noter_envoi(lettre, jour, instant)
            for cid in dict.fromkeys(lettre.courtier_ids):
                self._cx.execute(
                    "UPDATE demandes SET acces_le = ?, maj_le = ? WHERE courtier_id = ?",
                    (j, j, cid))

    def importer_demande(self, courtier_id: str, loi_id: str, statut: str, envoyee_le: date,
                         echeance: date, relancee_le: date | None = None) -> None:
        """Ajoute une demande historique (migration). Une demande existante reste intacte."""
        if statut not in STATUTS:
            raise ValueError(f"statut inconnu : {statut!r} (attendu : {', '.join(STATUTS)})")
        j = envoyee_le.isoformat()
        with self._cx:
            self._cx.execute(
                "INSERT OR IGNORE INTO demandes (courtier_id, loi_id, statut, envoyee_le,"
                " echeance, relancee_le, maj_le) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (courtier_id, loi_id, statut, j, echeance.isoformat(),
                 relancee_le.isoformat() if relancee_le else None, j))

    def envois_du_jour(self, jour: date) -> int:
        return self._cx.execute(
            "SELECT COUNT(*) FROM envois WHERE jour = ?", (jour.isoformat(),)
        ).fetchone()[0]

    def envois_depuis(self, instant: datetime) -> list[datetime]:
        """Heures des envois confirmés depuis `instant`, du plus ancien au plus récent."""
        lignes = self._cx.execute(
            "SELECT horodatage FROM envois WHERE horodatage >= ? ORDER BY horodatage",
            (instant.isoformat(timespec="seconds"),))
        return [datetime.fromisoformat(r[0]) for r in lignes]

    def deja_demande(self, courtier_id: str) -> bool:
        return self._cx.execute(
            "SELECT 1 FROM demandes WHERE courtier_id = ?", (courtier_id,)
        ).fetchone() is not None

    def a_relancer(self, aujourdhui: date) -> list[str]:
        lignes = self._cx.execute(
            "SELECT courtier_id FROM demandes WHERE statut = 'envoyee' AND echeance < ?"
            " ORDER BY id", (aujourdhui.isoformat(),))
        return [r[0] for r in lignes]

    def a_verifier(self, aujourdhui: date) -> list[str]:
        """Demandes sans demande d'accès : effacement confirmé, ou relance restée
        sans réponse après son échéance."""
        lignes = self._cx.execute(
            "SELECT courtier_id FROM demandes WHERE acces_le IS NULL AND"
            " (statut = 'confirmee' OR (statut = 'relancee' AND echeance < ?))"
            " ORDER BY id", (aujourdhui.isoformat(),))
        return [r[0] for r in lignes]

    def changer_statut(self, courtier_id: str, statut: str) -> None:
        if statut not in STATUTS:
            raise ValueError(f"statut inconnu : {statut!r} (attendu : {', '.join(STATUTS)})")
        with self._cx:
            n = self._cx.execute(
                "UPDATE demandes SET statut = ?, maj_le = ? WHERE courtier_id = ?",
                (statut, date.today().isoformat(), courtier_id)).rowcount
        if n == 0:
            raise KeyError(courtier_id)

    def changer_statut_par_ref(self, ref: str, statut: str) -> list[str]:
        """Change le statut de tous les courtiers d'une même lettre ; renvoie leurs id."""
        if statut not in STATUTS:
            raise ValueError(f"statut inconnu : {statut!r} (attendu : {', '.join(STATUTS)})")
        with self._cx:
            ids = [r[0] for r in self._cx.execute(
                "SELECT courtier_id FROM demandes WHERE ref = ? ORDER BY id", (ref,))]
            self._cx.execute(
                "UPDATE demandes SET statut = ?, maj_le = ? WHERE ref = ?",
                (statut, date.today().isoformat(), ref))
        return ids

    def demandes(self) -> list[dict]:
        lignes = self._cx.execute(
            "SELECT courtier_id, loi_id, statut, envoyee_le, echeance, relancee_le,"
            " ref, maj_le, acces_le FROM demandes ORDER BY id")
        return [dict(r) for r in lignes]
