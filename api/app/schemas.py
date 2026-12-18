"""Schémas des requêtes et réponses de l'API.

Ils génèrent la documentation Swagger (http://localhost:8000/docs) : c'est le
contrat entre l'API et le front.
"""

from pydantic import BaseModel, Field, field_validator

from sudoku_cv.solver.validator import check_shape

GridType = list[list[int]]


# --- infos ----------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    version: str


class AlgorithmInfo(BaseModel):
    name: str
    available: bool = Field(description="False si l'algo n'a pas pu être chargé (poids absents…)")
    error: str | None = None


class ModelsResponse(BaseModel):
    detectors: list[AlgorithmInfo]
    classifiers: list[AlgorithmInfo]
    solvers: list[AlgorithmInfo]
    defaults: dict[str, str] = Field(description="Algos utilisés quand la requête n'en précise pas")


class ErrorResponse(BaseModel):
    error: str = Field(description="Type d'erreur, ex. NoGridFoundError")
    message: str


# --- /solve/grid ---------------------------------------------------------------


class GridSolveRequest(BaseModel):
    grid: GridType = Field(description="Grille 9x9, 0 = case vide", examples=[[[0] * 9] * 9])
    solver: str | None = Field(default=None, description="Solveur à utiliser (défaut : celui de la config)")

    @field_validator("grid")
    @classmethod
    def _check_grid(cls, grid: GridType) -> GridType:
        check_shape(grid)  # ValueError -> réponse 422 avec le message
        return grid


class GridSolveResponse(BaseModel):
    status: str = Field(description="solved | invalid | unsolvable | multiple_solutions")
    solution: GridType | None = None
    conflicts: list[list[int]] = Field(default_factory=list, description="Cases [ligne, colonne] en conflit")
    stats: dict[str, float] = Field(default_factory=dict)
    latency_ms: float


# --- /solve -----------------------------------------------------------------------


class RepairedCell(BaseModel):
    row: int
    col: int
    old: int = Field(description="Chiffre lu par le CNN")
    new: int = Field(description="Chiffre retenu après réparation")


class GridOut(BaseModel):
    corners: list[list[float]] = Field(
        description="4 coins [x, y] : haut-gauche, haut-droit, bas-droit, bas-gauche"
    )
    detection_confidence: float
    read_grid: GridType = Field(description="Grille lue (après réparation éventuelle)")
    cell_confidences: list[list[float]] = Field(description="Confiance du CNN pour chaque case, 9x9")
    status: str = Field(description="solved | invalid | unsolvable | multiple_solutions")
    solution: GridType | None = None
    conflicts: list[list[int]] = Field(default_factory=list)
    repaired_cells: list[RepairedCell] = Field(default_factory=list)


class SolveResponse(BaseModel):
    grids: list[GridOut]
    overlay_png_base64: str | None = Field(
        default=None, description="Image d'origine avec les solutions superposées (PNG en base64)"
    )
    timings_ms: dict[str, float] = Field(description="Latence de chaque étape, dont decode et total")
    algorithms: dict[str, str]


# --- /compare -----------------------------------------------------------------------


class DetectedGrid(BaseModel):
    corners: list[list[float]]
    confidence: float


class CompareItem(BaseModel):
    detector: str
    available: bool
    error: str | None = None
    grids: list[DetectedGrid] = Field(default_factory=list)
    latency_ms: float | None = None


class CompareResponse(BaseModel):
    results: list[CompareItem]
