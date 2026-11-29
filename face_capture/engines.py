"""Adaptadores de visão para comparação local de uma única referência.

Os limiares são apenas parâmetros históricos de demonstração, não medidas
de desempenho. Nenhum adaptador identifica pessoas em uma galeria.
"""
from .session import CaptureError


def _validate_frame(frame):
    if frame is None or getattr(frame, "ndim", 0) != 3:
        raise CaptureError("Imagem inválida.")
    height, width, channels = frame.shape
    if height <= 0 or width <= 0 or channels != 3:
        raise CaptureError("Imagem inválida.")


class DeepEngine:
    name = "Face Recognition"
    threshold = 0.55

    def sample(self, frame):
        import cv2
        import face_recognition

        _validate_frame(frame)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        locations = face_recognition.face_locations(rgb)
        if len(locations) != 1:
            raise CaptureError("O quadro precisa conter exatamente um rosto.")
        encodings = face_recognition.face_encodings(rgb, locations)
        if len(encodings) != 1:
            raise CaptureError("Não foi possível extrair a amostra.")
        return encodings[0]

    def distance(self, reference, candidate) -> float:
        import face_recognition

        return float(face_recognition.face_distance([reference], candidate)[0])


class ClassicEngine:
    name = "OpenCV LBPH"
    threshold = 70.0

    def sample(self, frame):
        import cv2

        _validate_frame(frame)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        detector = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        if detector.empty():
            raise CaptureError("O detector clássico não está disponível.")
        boxes = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        if len(boxes) != 1:
            raise CaptureError("O quadro precisa conter exatamente um rosto.")
        x, y, width, height = (int(value) for value in boxes[0])
        if (x < 0 or y < 0 or width <= 0 or height <= 0
                or x + width > gray.shape[1] or y + height > gray.shape[0]):
            raise CaptureError("O recorte do rosto é inválido.")
        crop = gray[y:y + height, x:x + width]
        return cv2.resize(crop, (200, 200))

    def distance(self, reference, candidate) -> float:
        import cv2
        import numpy as np

        model = cv2.face.LBPHFaceRecognizer_create()
        model.train([reference], np.array([0], dtype=np.int32))
        _, distance = model.predict(candidate)
        return float(distance)


class DemoEngine:
    """Valores artificiais para testar a interface sem câmera ou biometria."""

    name = "Simulação"
    threshold = 0.5

    def sample(self, frame: float) -> float:
        value = float(frame)
        if value not in (0.0, 0.2, 0.8):
            raise CaptureError("Amostra sintética inválida.")
        return value

    def distance(self, reference: float, candidate: float) -> float:
        return abs(reference - candidate)


def make_engine(name: str):
    engines = {"deep": DeepEngine, "lbph": ClassicEngine, "demo": DemoEngine}
    try:
        return engines[name]()
    except KeyError as exc:
        raise ValueError("Método desconhecido.") from exc
