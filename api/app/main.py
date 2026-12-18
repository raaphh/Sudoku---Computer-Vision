"""API d'inférence (FastAPI). Le front ne parle qu'à cette API : il n'embarque aucun modèle.

Branche : feature/api

    GET  /health        état de l'API
    GET  /models        algos disponibles, et ceux utilisés par défaut
    POST /solve         image -> grilles lues, résolues, image superposée, latence par étape
                        ?detector=opencv&classifier=cnn&solver=constraint_prop
    POST /solve/grid    grille 9x9 en JSON -> solution (sans vision)
    POST /compare       image -> résultat de chaque détecteur côte à côte

Documentation interactive : http://localhost:8000/docs
"""

import logging
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sudoku_cv import __version__
from sudoku_cv.core.errors import NoGridFoundError, SudokuCVError
from sudoku_cv.core.types import SolveResult, SolveStatus
from sudoku_cv.solver import validator

from .engine import Engine, decode_image, encode_png_base64
from .schemas import (
    CompareItem,
    CompareResponse,
    DetectedGrid,
    ErrorResponse,
    GridOut,
    GridSolveRequest,
    GridSolveResponse,
    HealthResponse,
    ModelsResponse,
    RepairedCell,
    SolveResponse,
)
from .settings import get_settings

logger = logging.getLogger("sudoku_api")
settings = get_settings()
engine = Engine(settings.pipeline_config)


@asynccontextmanager
async def lifespan(_: FastAPI):
    engine.load()  # tous les modèles sont chargés ici, une seule fois
    yield


app = FastAPI(
    title="Sudoku CV API",
    version=__version__,
    description="Détecte, lit et résout les grilles de Sudoku d'une image.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

ERRORS = {400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
          501: {"model": ErrorResponse}, 503: {"model": ErrorResponse}}


# --- erreurs -------------------------------------------------------------------------


def _error(status: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": error, "message": message})


@app.exception_handler(SudokuCVError)
async def sudoku_error(_: Request, exc: SudokuCVError) -> JSONResponse:
    """Erreurs du projet (core/errors.py) : chacune porte son code HTTP."""
    return _error(exc.http_status, type(exc).__name__, str(exc))


@app.exception_handler(NotImplementedError)
async def not_implemented(_: Request, exc: NotImplementedError) -> JSONResponse:
    """Une étape du pipeline n'est pas encore codée (ex. le CNN sur feature/recog-cnn)."""
    return _error(501, "NotImplemented", f"Étape pas encore disponible : {exc}")


@app.exception_handler(Exception)
async def unexpected(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Erreur inattendue")
    return _error(500, "InternalError", "Erreur interne, voir les logs de l'API")


@app.middleware("http")
async def process_time(request: Request, call_next):
    """Durée totale de traitement, renvoyée dans l'en-tête X-Process-Time-Ms."""
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - start) * 1000:.1f}"
    return response


# --- routes --------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/models", response_model=ModelsResponse)
def models() -> dict:
    return {
        "detectors": engine.info("detector"),
        "classifiers": engine.info("classifier"),
        "solvers": engine.info("solver"),
        "defaults": engine.defaults,
    }


@app.post("/solve/grid", response_model=GridSolveResponse, responses=ERRORS)
def solve_grid(request: GridSolveRequest) -> dict:
    """Résout une grille saisie à la main (pas de vision)."""
    solver = engine.get("solver", request.solver)
    start = time.perf_counter()
    validation = validator.validate(request.grid)
    if validation.is_valid:
        with engine.lock:
            result = solver.solve(request.grid)
    else:
        result = SolveResult(SolveStatus.INVALID, conflicts=validation.conflicts)
    return {
        "status": result.status.value,
        "solution": result.solution,
        "conflicts": [list(cell) for cell in result.conflicts],
        "stats": result.stats,
        "latency_ms": (time.perf_counter() - start) * 1000,
    }


async def _read_image(file: UploadFile):
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        return None, _error(413, "PayloadTooLarge", f"Image trop lourde (max {settings.max_upload_mb:g} Mo)")
    start = time.perf_counter()
    image = decode_image(data)
    return (image, (time.perf_counter() - start) * 1000), None


@app.post("/solve", response_model=SolveResponse, responses=ERRORS)
async def solve(
    file: UploadFile = File(description="Photo ou capture d'écran (jpg, png, webp, bmp)"),
    detector: Optional[str] = Query(None, description="opencv | unet | yolo"),
    classifier: Optional[str] = Query(None, description="cnn"),
    solver: Optional[str] = Query(None, description="constraint_prop"),
    use_repair: Optional[bool] = Query(None, description="Corriger les erreurs de lecture"),
    render: bool = Query(True, description="Renvoyer l'image avec la solution superposée"),
):
    loaded, error = await _read_image(file)
    if error:
        return error
    image, decode_ms = loaded

    pipeline = engine.pipeline(detector, classifier, solver, use_repair)
    with engine.lock:
        result = pipeline.run(image, render=render)
    if not result.grids:
        raise NoGridFoundError("Aucune grille de Sudoku détectée dans l'image")

    timings = {"decode": decode_ms, **result.timings_ms}
    timings["total"] = timings.get("total", 0.0) + decode_ms
    return {
        "grids": [_grid_out(grid) for grid in result.grids],
        "overlay_png_base64": encode_png_base64(result.overlay) if result.overlay is not None else None,
        "timings_ms": timings,
        "algorithms": result.algorithms,
    }


@app.post("/compare", response_model=CompareResponse, responses=ERRORS)
async def compare(file: UploadFile = File(description="Photo ou capture d'écran")):
    """Lance chaque détecteur sur la même image : grilles trouvées et latence de chacun."""
    loaded, error = await _read_image(file)
    if error:
        return error
    image, _ = loaded

    results = []
    for info in engine.info("detector"):
        item = CompareItem(detector=info["name"], available=info["available"], error=info["error"])
        if info["available"]:
            algo = engine.get("detector", info["name"])
            try:
                with engine.lock:
                    start = time.perf_counter()
                    detections = algo.detect(image)
                    item.latency_ms = (time.perf_counter() - start) * 1000
                item.grids = [
                    DetectedGrid(corners=d.corners.tolist(), confidence=float(d.confidence)) for d in detections
                ]
            except Exception as exc:  # un détecteur en échec ne doit pas masquer les autres
                item.available = isinstance(exc, SudokuCVError)
                item.error = f"{type(exc).__name__}: {exc}"
        results.append(item)
    return {"results": results}


def _grid_out(grid) -> GridOut:
    confidences = [p.confidence for p in grid.predictions]
    return GridOut(
        corners=grid.detection.corners.tolist(),
        detection_confidence=float(grid.detection.confidence),
        read_grid=grid.read_grid,
        cell_confidences=[[float(c) for c in confidences[r * 9 : (r + 1) * 9]] for r in range(9)],
        status=grid.solve.status.value,
        solution=grid.solve.solution,
        conflicts=[list(cell) for cell in grid.solve.conflicts],
        repaired_cells=[RepairedCell(row=r, col=c, old=o, new=n) for r, c, o, n in grid.repaired_cells],
    )
