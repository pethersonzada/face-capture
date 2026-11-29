"""Regras de sessão independentes de câmera, GUI e bibliotecas nativas."""
from dataclasses import dataclass
from math import isfinite
from typing import Protocol, TypeVar, Generic

Frame = TypeVar("Frame")
Template = TypeVar("Template")


class CaptureError(ValueError):
    """Amostra ausente, ambígua ou inválida."""


class Engine(Protocol[Frame, Template]):
    name: str
    threshold: float

    def sample(self, frame: Frame) -> Template: ...
    def distance(self, reference: Template, candidate: Template) -> float: ...


@dataclass(frozen=True)
class Comparison:
    distance: float
    threshold: float

    @property
    def compatible(self) -> bool:
        return self.distance < self.threshold


class Session(Generic[Frame, Template]):
    """Uma referência voluntária por sessão; nada é gravado em disco."""

    def __init__(self, engine: Engine[Frame, Template]):
        if not isfinite(engine.threshold) or engine.threshold <= 0:
            raise ValueError("Limiar inválido.")
        self.engine = engine
        self._reference: Template | None = None
        self.attempts = 0

    @property
    def ready(self) -> bool:
        return self._reference is not None

    def enroll(self, frame: Frame) -> None:
        if self.ready:
            raise CaptureError("Limpe a sessão antes de criar outra referência.")
        self._reference = self.engine.sample(frame)

    def compare(self, frame: Frame) -> Comparison:
        reference = self._reference
        if reference is None:
            raise CaptureError("Capture uma referência primeiro.")
        candidate = self.engine.sample(frame)
        distance = float(self.engine.distance(reference, candidate))
        if not isfinite(distance) or distance < 0:
            raise CaptureError("O método retornou uma distância inválida.")
        self.attempts += 1
        return Comparison(distance, self.engine.threshold)

    def clear(self) -> None:
        self._reference = None
        self.attempts = 0
