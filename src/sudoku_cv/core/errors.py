"""Erreurs communes du projet.

Tous les algos lèvent ces erreurs plutôt que des erreurs génériques : l'API les
traduit en réponses HTTP claires (code + message) sans connaître chaque algo.
"""

from __future__ import annotations


class SudokuCVError(Exception):
    """Base de toutes les erreurs du projet. `http_status` sert à l'API."""

    http_status: int = 500


class InvalidImageError(SudokuCVError):
    """Image illisible, vide, ou dans un format non supporté."""

    http_status = 400


class NoGridFoundError(SudokuCVError):
    """Aucune grille détectée dans l'image."""

    http_status = 422


class InvalidDetectionError(SudokuCVError):
    """Un détecteur a renvoyé des coins qui ne respectent pas le contrat
    (forme, ordre, quadrilatère non convexe). C'est un bug de l'algo, pas de l'image."""

    http_status = 500


class ModelNotLoadedError(SudokuCVError):
    """Un algo est utilisé avant que ses poids soient chargés (appeler load())."""

    http_status = 503


class AlgorithmNotFoundError(SudokuCVError, KeyError):
    """Nom d'algo absent du registre (faute de frappe dans la config ou l'API)."""

    http_status = 400

    def __str__(self) -> str:  # KeyError met le message entre guillemets sinon
        return str(self.args[0]) if self.args else ""


class ConfigError(SudokuCVError):
    """Fichier de configuration manquant ou incomplet."""

    http_status = 500
