"""Le moteur de l'API : charge tous les algos UNE fois au démarrage et les réutilise.

Le chargement (poids des modèles) ne compte donc jamais dans la latence mesurée.
Un algo qui ne se charge pas (poids absents…) est marqué indisponible au lieu de
faire planter l'API : /models le signale, et une requête qui le demande reçoit
une erreur claire.
"""

import base64
import logging
import threading
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from sudoku_cv.core.config import load_config
from sudoku_cv.core.errors import AlgorithmNotFoundError, InvalidImageError, ModelNotLoadedError
from sudoku_cv.core.interfaces import Algorithm
from sudoku_cv.core.registry import CLASSIFIERS, DETECTORS, SOLVERS, Registry, load_all
from sudoku_cv.pipeline import SudokuPipeline

logger = logging.getLogger("sudoku_api")

KINDS: Dict[str, Registry] = {"detector": DETECTORS, "classifier": CLASSIFIERS, "solver": SOLVERS}


class Engine:
    def __init__(self, config_path: str) -> None:
        cfg = load_config(config_path)
        self.defaults = {kind: cfg[kind] for kind in KINDS}
        self.params: Dict[str, dict] = cfg.get("params", {})
        self.use_repair: bool = cfg.get("use_repair", True)
        # kind -> nom -> (instance chargée ou None, message d'erreur ou None)
        self.algorithms: Dict[str, Dict[str, Tuple[Optional[Algorithm], Optional[str]]]] = {}
        # Les algos gardent un état pendant un appel (ex. compteurs du solveur) : on traite
        # une requête à la fois. Le travail est surtout du calcul CPU, le parallélisme
        # n'apporterait presque rien à cause du GIL.
        self.lock = threading.Lock()

    def load(self) -> None:
        load_all()
        for kind, registry in KINDS.items():
            self.algorithms[kind] = {}
            for name in registry.names():
                try:
                    algo = registry.create(name, **self.params.get(name, {})).load()
                    self.algorithms[kind][name] = (algo, None)
                except Exception as exc:  # un algo cassé ne doit pas empêcher l'API de démarrer
                    logger.warning("%s '%s' indisponible : %s", kind, name, exc)
                    self.algorithms[kind][name] = (None, f"{type(exc).__name__}: {exc}")

    def info(self, kind: str) -> List[dict]:
        return [
            {"name": name, "available": algo is not None, "error": error}
            for name, (algo, error) in sorted(self.algorithms[kind].items())
        ]

    def get(self, kind: str, name: Optional[str]) -> Algorithm:
        name = name or self.defaults[kind]
        if name not in self.algorithms[kind]:
            raise AlgorithmNotFoundError(
                f"{kind} inconnu : '{name}'. Disponibles : {sorted(self.algorithms[kind])}"
            )
        algo, error = self.algorithms[kind][name]
        if algo is None:
            raise ModelNotLoadedError(f"{kind} '{name}' indisponible : {error}")
        return algo

    def pipeline(
        self,
        detector: Optional[str],
        classifier: Optional[str],
        solver: Optional[str],
        use_repair: Optional[bool],
    ) -> SudokuPipeline:
        return SudokuPipeline(
            self.get("detector", detector),
            self.get("classifier", classifier),
            self.get("solver", solver),
            use_repair=self.use_repair if use_repair is None else use_repair,
        )


def decode_image(data: bytes) -> np.ndarray:
    """Octets reçus (jpg, png, webp, bmp…) -> image BGR. Lève InvalidImageError sinon."""
    if not data:
        raise InvalidImageError("Fichier vide")
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise InvalidImageError("Image illisible : formats acceptés jpg, png, webp, bmp")
    return image


def encode_png_base64(image: np.ndarray) -> str:
    ok, buffer = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("Encodage PNG impossible")
    return base64.b64encode(buffer.tobytes()).decode("ascii")
