"""Tests de l'API (FastAPI TestClient : pas besoin de lancer le serveur)."""

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.app.main import app
from sudoku_cv.core.interfaces import DigitClassifier
from sudoku_cv.core.registry import CLASSIFIERS
from sudoku_cv.core.types import CellPrediction

EASY = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"
EASY_SOLUTION = "534678912672195348198342567859761423426853791713924856961537284287419635345286179"


def grid(text: str) -> list[list[int]]:
    return [[int(ch) for ch in text[r * 9 : (r + 1) * 9]] for r in range(9)]


# Faux classifieur pour tester /solve de bout en bout avant que le vrai CNN existe :
# il lit toutes les cases comme vides (la grille a alors plusieurs solutions).
@CLASSIFIERS.register("test_all_empty")
class AllEmptyClassifier(DigitClassifier):
    def predict(self, cells):
        return [CellPrediction(0, 1.0, [(0, 1.0)]) for _ in cells]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # "with" déclenche le chargement des modèles au démarrage
        yield c


def png(image: np.ndarray) -> bytes:
    return cv2.imencode(".png", image)[1].tobytes()


def sudoku_image() -> bytes:
    """Une grille dessinée sur un fond, comme une capture d'écran."""
    canvas = np.full((600, 800), 235, np.uint8)
    x0, y0, size = 200, 100, 360
    step = size / 9
    for i in range(10):
        p = round(i * step)
        thickness = 4 if i % 3 == 0 else 1
        cv2.line(canvas, (x0 + p, y0), (x0 + p, y0 + size), 0, thickness)
        cv2.line(canvas, (x0, y0 + p), (x0 + size, y0 + p), 0, thickness)
    cv2.putText(canvas, "5", (x0 + 12, y0 + 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    return png(canvas)


def upload(data: bytes, name: str = "grille.png"):
    return {"file": (name, data, "image/png")}


# --- infos -------------------------------------------------------------------------------


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "X-Process-Time-Ms" in response.headers


def test_models(client):
    data = client.get("/models").json()
    names = {a["name"]: a for a in data["detectors"]}
    assert {"opencv", "unet", "yolo"} <= set(names)
    assert names["opencv"]["available"]
    assert data["defaults"] == {"detector": "opencv", "classifier": "cnn", "solver": "constraint_prop"}


# --- /solve/grid ----------------------------------------------------------------------------


def test_solve_grid(client):
    response = client.post("/solve/grid", json={"grid": grid(EASY)})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "solved"
    assert data["solution"] == grid(EASY_SOLUTION)
    assert data["latency_ms"] >= 0


def test_solve_grid_invalid(client):
    bad = grid(EASY)
    bad[0][1] = 5  # deux 5 sur la première ligne
    data = client.post("/solve/grid", json={"grid": bad}).json()
    assert data["status"] == "invalid"
    assert [0, 0] in data["conflicts"] and [0, 1] in data["conflicts"]


@pytest.mark.parametrize("payload", [{"grid": [[0] * 9] * 8}, {"grid": [[10] * 9] * 9}, {}])
def test_solve_grid_bad_request(client, payload):
    assert client.post("/solve/grid", json=payload).status_code == 422


def test_solve_grid_unknown_solver(client):
    response = client.post("/solve/grid", json={"grid": grid(EASY), "solver": "nope"})
    assert response.status_code == 400
    assert response.json()["error"] == "AlgorithmNotFoundError"


# --- /solve ---------------------------------------------------------------------------------


def test_solve_without_file(client):
    assert client.post("/solve").status_code == 422


def test_solve_unreadable_image(client):
    response = client.post("/solve", files=upload(b"pas une image"))
    assert response.status_code == 400
    assert response.json()["error"] == "InvalidImageError"


def test_solve_no_grid(client):
    response = client.post("/solve", files=upload(png(np.full((300, 400), 255, np.uint8))))
    assert response.status_code == 422
    assert response.json()["error"] == "NoGridFoundError"


def test_solve_not_implemented_cnn(client):
    """Tant que le CNN n'est pas codé, /solve le dit clairement (501)."""
    response = client.post("/solve", files=upload(sudoku_image()))
    assert response.status_code == 501
    assert "recog-cnn" in response.json()["message"]


def test_solve_end_to_end_with_fake_classifier(client):
    response = client.post("/solve?classifier=test_all_empty", files=upload(sudoku_image()))
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data["grids"]) == 1
    g = data["grids"][0]
    assert g["status"] == "multiple_solutions"
    assert len(g["corners"]) == 4 and len(g["cell_confidences"]) == 9
    assert {"decode", "detection", "rectification", "recognition", "solving", "total"} <= set(
        data["timings_ms"]
    )
    assert data["algorithms"] == {
        "detector": "opencv",
        "classifier": "test_all_empty",
        "solver": "constraint_prop",
    }


def test_solve_unknown_detector(client):
    response = client.post("/solve?detector=nope", files=upload(sudoku_image()))
    assert response.status_code == 400


# --- /compare --------------------------------------------------------------------------------


def test_compare(client):
    response = client.post("/compare", files=upload(sudoku_image()))
    assert response.status_code == 200
    results = {item["detector"]: item for item in response.json()["results"]}
    assert len(results["opencv"]["grids"]) == 1
    assert results["opencv"]["latency_ms"] is not None
    # U-Net et YOLO ne sont pas encore codés : signalés sans faire échouer la requête
    for name in ("unet", "yolo"):
        assert results[name]["grids"] == []
        assert "NotImplementedError" in results[name]["error"]
