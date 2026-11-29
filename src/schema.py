"""Core data schemas for the Visual Task Factory."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Difficulty = Literal["easy", "medium", "hard"]
AnswerType = Literal["number", "integer", "string", "yes_no", "choice"]


@dataclass
class VisualTask:
    """A single programmatically generated visual benchmark task."""

    task_id: str
    seed: int
    domain: str
    difficulty: Difficulty
    variant: str
    reasoning_skill: str
    image_path: str
    question: str
    answer_type: AnswerType
    ground_truth: str
    answer_format_hint: str
    numeric_tolerance: float = 0.0
    choices: list[str] = field(default_factory=list)
    scene_graph: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    perturbation: str = "clean"
    base_task_id: str = ""
    probe_type: str = "standard"
    pair_id: str = ""

    def __post_init__(self) -> None:
        if not self.base_task_id:
            self.base_task_id = self.task_id

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VisualTask":
        return cls(**data)


@dataclass
class SanityCheckResult:
    """Result of automated quality gates on a generated task."""

    task_id: str
    passed: bool
    checks: dict[str, bool]
    errors: list[str] = field(default_factory=list)
    image_width: int = 0
    image_height: int = 0
    pixel_std: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ModelPrediction:
    """Raw output returned by a VLM adapter for a single task."""

    task_id: str
    model_name: str
    raw_response: str
    parsed_answer: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str = "stop"
    max_tokens: int = 4096
    cached: bool = False
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GradeResult:
    """Deterministic grading and failure-mode classification for one prediction."""

    task_id: str
    model_name: str
    domain: str
    difficulty: Difficulty
    variant: str
    reasoning_skill: str
    ground_truth: str
    parsed_answer: str
    raw_response: str
    is_correct: bool
    failure_mode: str
    perturbation: str = "clean"
    base_task_id: str = ""
    probe_type: str = "standard"
    pair_id: str = ""
    numeric_error: float | None = None
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str = "stop"
    format_compliant: bool = True
    process_status: str = "not_applicable"
    process_note: str = ""
    estimated_cost_usd: float = 0.0
    cached: bool = False
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
