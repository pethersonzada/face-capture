"""Acesso à câmera com ciclo de vida explícito e injeção para testes."""
from collections.abc import Callable
from typing import Any


class CameraError(RuntimeError):
    pass


class Camera:
    def __init__(self, index: int = 0, factory: Callable[[int], Any] | None = None):
        if index < 0:
            raise ValueError("O índice da câmera deve ser não negativo.")
        self.index = index
        self._factory = factory
        self._device = None

    @property
    def opened(self) -> bool:
        return self._device is not None

    def open(self) -> None:
        if self.opened:
            return
        if self._factory is None:
            import cv2
            factory = cv2.VideoCapture
        else:
            factory = self._factory
        device = factory(self.index)
        try:
            if not device.isOpened():
                raise CameraError("Não foi possível abrir a câmera.")
        except BaseException:
            device.release()
            raise
        self._device = device

    def read(self):
        if self._device is None:
            raise CameraError("A câmera está desligada.")
        try:
            ok, frame = self._device.read()
            if not ok or frame is None or frame.size == 0:
                raise CameraError("Não foi possível obter uma imagem da câmera.")
            return frame
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        device, self._device = self._device, None
        if device is not None:
            device.release()

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *_):
        self.close()
