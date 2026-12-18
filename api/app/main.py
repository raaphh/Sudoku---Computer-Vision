"""API d'inférence (FastAPI). Le front ne parle qu'à cette API.

Branche : feature/api

Routes prévues :
    GET  /health        état de l'API
    GET  /models        algos disponibles (lus dans les registres)
    POST /solve         image -> grilles lues, résolues, image superposée
                        ?detector=yolo&classifier=cnn&solver=constraint_prop
    POST /solve/grid    grille 9x9 en JSON -> solution (sans vision)
    POST /compare       image -> résultat des 3 détecteurs côte à côte
"""

from __future__ import annotations

from fastapi import FastAPI

from sudoku_cv import __version__
from sudoku_cv.core.registry import CLASSIFIERS, DETECTORS, SOLVERS, load_all

app = FastAPI(title="Sudoku CV API", version=__version__)


@app.on_event("startup")
def startup() -> None:
    # Charge les algos une seule fois (et plus tard les poids des modèles).
    load_all()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/models")
def models() -> dict:
    return {
        "detectors": DETECTORS.names(),
        "classifiers": CLASSIFIERS.names(),
        "solvers": SOLVERS.names(),
    }


# TODO (feature/api) : /solve, /solve/grid, /compare, gestion des erreurs, mesure de latence.
