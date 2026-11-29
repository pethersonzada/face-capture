"""Consulta de disponibilidade sem transmissão de dados de presença."""
import json
import os
from urllib.request import Request, urlopen

API_URL = "https://face-recognition-backend-dt95.onrender.com"


def check_cloud(timeout: float = 5.0) -> bool:
    if os.environ.get("FACE_RECOGNITION_OFFLINE", "").lower() in {"1", "true", "yes"}:
        return False
    try:
        request = Request(API_URL + "/health", headers={"Accept": "application/json", "User-Agent": "FaceRecognitionStudio/0.3.2"})
        with urlopen(request, timeout=timeout) as response:
            if response.status != 200 or response.geturl() != API_URL + "/health":
                return False
            payload = json.loads(response.read(1024))
            return isinstance(payload, dict) and payload.get("status") == "ok"
    except Exception:
        return False
