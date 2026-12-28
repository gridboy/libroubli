"""Liste blanche : les sites auxquels Libroubli n'écrit jamais."""
from __future__ import annotations

from collections.abc import Iterable

from libroubli.profil import normaliser_hote
from libroubli.registre import Courtier

LISTE_BLANCHE_DEFAUT: frozenset[str] = frozenset({
    "linkedin.com", "github.com", "githubusercontent.com", "github.io",
    "wikipedia.org", "wikidata.org", "google.com", "youtube.com",
})


def _sous_ensemble(hote: str, entrees: Iterable[str]) -> bool:
    return any(hote == e or hote.endswith("." + e) for e in entrees)


def est_conserve(courtier: Courtier, conserver: Iterable[str]) -> bool:
    """Vrai si un domaine du courtier est en liste blanche ou dans `conserver`."""
    entrees = {normaliser_hote(e) for e in (*LISTE_BLANCHE_DEFAUT, *conserver)}
    return any(_sous_ensemble(normaliser_hote(d), entrees) for d in courtier.domaines)
