"""Base interface and plugin registry for visual task domains."""

from __future__ import annotations

import hashlib
import random
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Type

from src.schema import Difficulty, VisualTask


class DomainGenerator(ABC):
    """Abstract base class for pluggable visual task generators."""

    domain_name: str = ""
    display_name: str = ""
    description: str = ""

    @abstractmethod
    def generate(
        self,
        seed: int,
        difficulty: Difficulty,
        output_dir: Path,
        task_index: int = 0,
    ) -> VisualTask:
        """Generate one visual task (PNG + exact ground truth + scene graph)."""

    @staticmethod
    def make_rng(seed: int, domain: str, difficulty: str, task_index: int) -> random.Random:
        """Create a deterministic, collision-free RNG for a specific task slot."""
        key = f"{seed}:{domain}:{difficulty}:{task_index}".encode("utf-8")
        digest = int(hashlib.sha256(key).hexdigest()[:16], 16)
        return random.Random(digest)

    @staticmethod
    def make_task_id(domain: str, difficulty: str, seed: int, task_index: int) -> str:
        return f"{domain}_{difficulty}_s{seed}_i{task_index:02d}"


_REGISTRY: dict[str, Type[DomainGenerator]] = {}


def register_domain(cls: Type[DomainGenerator]) -> Type[DomainGenerator]:
    """Class decorator to register a domain plugin."""
    if not cls.domain_name:
        raise ValueError(f"{cls.__name__} must define a non-empty domain_name")
    _REGISTRY[cls.domain_name] = cls
    return cls


def get_domain(name: str) -> DomainGenerator:
    if name not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY))
        raise KeyError(f"Unknown domain '{name}'. Available domains: {available}")
    return _REGISTRY[name]()


def list_domains() -> list[str]:
    return sorted(_REGISTRY.keys())
