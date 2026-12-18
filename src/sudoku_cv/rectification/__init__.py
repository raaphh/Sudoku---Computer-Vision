"""Remise à plat des grilles et découpe en 81 cases (partagé par tous les détecteurs)."""

from .warp import order_corners, rectify

__all__ = ["order_corners", "rectify"]
