"""Schémas des requêtes et réponses de l'API.

Ils génèrent la documentation Swagger (http://localhost:8000/docs) : c'est le
contrat entre l'API et le front.
"""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from sudoku_cv.solver.validator import check_shape

GridType = List[List[int]]


# --- infos ----------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    version: str


class AlgorithmInfo(BaseModel):
    name: str
    available: bool = Field(description="False si l'algo n'a pas pu être chargé (poids absents…)")
    error: Optional[str] = None


class ModelsResponse(BaseModel):
    detectors: List[AlgorithmInfo]
    classifiers: List[AlgorithmInfo]
    solvers: List[AlgorithmInfo]
    defaults: Dict[str, str] = Field(description="Algos utilisés quand la requête n'en précise pas")


class ErrorResponse(BaseModel):
    error: str = Field(description="Type d'erreur, ex. NoGridFoundError")
    message: str


# --- /solve/grid ---------------------------------------------------------------


class GridSolveRequest(BaseModel):
    grid: GridType = Field(description="Grille 9x9, 0 = case vide", examples=[[[0] * 9] * 9])
    solver: Optional[str] = Field(default=None, description="Solveur à utiliser (défaut : celui de la config)")

    @field_validator("grid")
    @classmethod
    def _check_grid(cls, grid: GridType) -> GridType:
        check_shape(grid)  # ValueError -> réponse 422 avec le message
        return grid


class GridSolveResponse(BaseModel):
    status: str = Field(description="solved | invalid | unsolvable | multiple_solutions")
    solution: Optional[GridType] = None
    conflicts: List[List[int]] = Field(default_factory=list, description="Cases [ligne, colonne] en conflit")
    stats: Dict[str, float] = Field(default_factory=dict)
    latency_ms: float


# --- /solve -----------------------------------------------------------------------


class RepairedCell(BaseModel):
    row: int
    col: int
    old: int = Field(description="Chiffre lu par le CNN")
    new: int = Field(description="Chiffre retenu après réparation")


class GridOut(BaseModel):
    corners: List[List[float]] = Field(description="4 coins [x, y] : haut-gauche, haut-droit, bas-droit, bas-gauche")
    detection_confidence: float
    read_grid: GridType = Field(description="Grille lue (après réparation éventuelle)")
    cell_confidences: List[List[float]] = Field(description="Confiance du CNN pour chaque case, 9x9")
    status: str = Field(description="solved | invalid | unsolvable | multiple_solutions")
    solution: Optional[GridType] = None
    conflicts: List[List[int]] = Field(default_factory=list)
    repaired_cells: List[RepairedCell] = Field(default_factory=list)


class SolveResponse(BaseModel):
    grids: List[GridOut]
    overlay_png_base64: Optional[str] = Field(
        default=None, description="Image d'origine avec les solutions superposées (PNG en base64)"
    )
    timings_ms: Dict[str, float] = Field(description="Latence de chaque étape, dont decode et total")
    algorithms: Dict[str, str]


# --- /compare -----------------------------------------------------------------------


class DetectedGrid(BaseModel):
    corners: List[List[float]]
    confidence: float


class CompareItem(BaseModel):
    detector: str
    available: bool
    error: Optional[str] = None
    grids: List[DetectedGrid] = Field(default_factory=list)
    latency_ms: Optional[float] = None


class CompareResponse(BaseModel):
    results: List[CompareItem]
