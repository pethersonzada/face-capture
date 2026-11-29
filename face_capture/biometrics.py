"""Descritores locais versionados; distâncias experimentais, não probabilidades."""
from dataclasses import dataclass
from .session import CaptureError


@dataclass(frozen=True)
class Quality:
    brightness: float
    sharpness: float

    @property
    def message(self) -> str:
        return f"Luminosidade: {self.brightness:.0f}/255 | Nitidez: {self.sharpness:.0f}"


class DescriptorEngine:
    """Backend clássico disponível no executável e backend profundo opcional."""

    def __init__(self, method="lbph"):
        if method not in ("lbph", "deep"):
            raise ValueError("Método desconhecido.")
        self.method = method
        self.key = "lbph-hist-v1" if method == "lbph" else "dlib-128-v1"
        self.threshold = 70.0 if method == "lbph" else 0.55
        self.size = 16384 if method == "lbph" else 128
        self._detector = None

    def extract(self, frame):
        import cv2
        import numpy as np
        from .engines import _validate_frame

        _validate_frame(frame)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.method == "deep":
            import face_recognition
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locations = face_recognition.face_locations(rgb)
            if len(locations) != 1:
                raise CaptureError("Posicione exatamente um rosto no quadro.")
            top, right, bottom, left = locations[0]
            x, y, width, height = left, top, right-left, bottom-top
        else:
            if self._detector is None:
                self._detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
                if self._detector.empty():
                    self._detector = None
                    raise CaptureError("Detector indisponível.")
            boxes = self._detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            if len(boxes) != 1:
                raise CaptureError("Posicione exatamente um rosto no quadro.")
            x, y, width, height = map(int, boxes[0])
        if x < 0 or y < 0 or min(width, height) < 80 or x+width > gray.shape[1] or y+height > gray.shape[0]:
            raise CaptureError("Aproxime o rosto e mantenha-o inteiro no quadro.")
        crop = gray[y:y+height, x:x+width]
        quality = Quality(float(crop.mean()), float(cv2.Laplacian(crop, cv2.CV_64F).var()))
        if not 45 <= quality.brightness <= 210:
            raise CaptureError("Ajuste a iluminação. " + quality.message)
        if quality.sharpness < 30:
            raise CaptureError("Mantenha o rosto imóvel. " + quality.message)
        if self.method == "deep":
            vectors = face_recognition.face_encodings(rgb, locations)
            if len(vectors) != 1:
                raise CaptureError("Não foi possível extrair a amostra.")
            descriptor = vectors[0]
        else:
            model = cv2.face.LBPHFaceRecognizer_create()
            model.train([cv2.resize(crop, (200, 200))], np.array([0], dtype=np.int32))
            descriptor = model.getHistograms()[0]
        vector = np.asarray(descriptor, dtype="<f4").reshape(-1)
        if vector.size != self.size or not np.isfinite(vector).all():
            raise CaptureError("Descritor inválido.")
        return vector.tobytes(), quality

    def decode(self, descriptor):
        import numpy as np
        if len(descriptor) != self.size * 4:
            raise CaptureError("Descritor incompatível; refaça o cadastro.")
        vector = np.frombuffer(descriptor, dtype="<f4")
        if not np.isfinite(vector).all():
            raise CaptureError("Descritor inválido.")
        return vector

    def distance(self, reference, candidate):
        import cv2
        import numpy as np
        a, b = self.decode(reference), self.decode(candidate)
        if self.method == "deep":
            return float(np.linalg.norm(a - b))
        return float(cv2.compareHist(a, b, cv2.HISTCMP_CHISQR_ALT))


@dataclass(frozen=True)
class Match:
    person_id: int
    code: str
    name: str
    distance: float
    enrollment_revision: int


class Gallery:
    """Índice em memória por pessoa, reconstruído ao iniciar a operação."""
    def __init__(self, engine, records):
        self.engine = engine
        self.people = {}
        for row in records:
            engine.decode(row["descriptor"])
            self.people.setdefault(row["id"], (row["code"], row["name"], row["consent_at"], []))[3].append(row["descriptor"])

    def match(self, candidate):
        import math
        scores = []
        for person_id, (code, name, revision, samples) in self.people.items():
            distance = min(self.engine.distance(sample, candidate) for sample in samples)
            if math.isfinite(distance) and distance >= 0:
                scores.append(Match(person_id, code, name, distance, revision))
        scores.sort(key=lambda item: item.distance)
        if not scores or scores[0].distance >= self.engine.threshold:
            return None
        if len(scores) > 1 and math.isclose(scores[0].distance, scores[1].distance, rel_tol=0.05, abs_tol=1e-8):
            return None
        return scores[0]
