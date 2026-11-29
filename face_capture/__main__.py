"""Ponto de entrada do Face Capture."""
import argparse
import importlib
import sys

from . import __version__
from .engines import make_engine
from .session import Session


def main(argv=None, default_engine="demo") -> int:
    parser = argparse.ArgumentParser(description="Face Capture | Demonstração local")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--engine", choices=("demo", "deep", "lbph"), default=default_engine)
    parser.add_argument("--camera", type=int, default=0, help="Índice da câmera (padrão: 0)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--operations", action="store_true", help="Central de presença local")
    modes.add_argument("--check-cloud", action="store_true", help="Verificar conexão com a API de produção")
    modes.add_argument("--check-mvp", action="store_true", help="Validar fluxo de presença com dados artificiais")
    modes.add_argument("--headless-demo", action="store_true", help="Simulação sem GUI ou câmera")
    modes.add_argument("--check-runtime", action="store_true", help="Verificar bibliotecas clássicas sem câmera")
    args = parser.parse_args(argv)
    if args.camera < 0:
        parser.error("--camera deve ser maior ou igual a zero")

    if args.check_cloud:
        from .cloud import check_cloud
        online = check_cloud()
        print('API conectada.' if online else 'API indisponível; modo local preservado.')
        return 0 if online else 1

    if args.check_mvp:
        try:
            from .selfcheck import check_mvp
            check_mvp()
            print("Fluxo de presença, SQLite e exportação validado com dados artificiais.")
        except Exception as exc:
            print(f"Falha de validação: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.operations:
        try:
            from .operations import run_operations
            run_operations("deep" if args.engine == "deep" else "lbph", args.camera)
        except Exception as exc:
            print(f"Falha ao iniciar a central: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.check_runtime:
        try:
            import cv2
            import numpy as np
            from PIL import ImageTk
            import tkinter
            detector = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            )
            if detector.empty():
                raise RuntimeError("Detector clássico ausente.")
            model = cv2.face.LBPHFaceRecognizer_create()
            sample = np.zeros((200, 200), dtype=np.uint8)
            model.train([sample], np.array([0], dtype=np.int32))
            _, distance = model.predict(sample)
            if distance != 0.0:
                raise RuntimeError("Falha no teste de matriz artificial.")
            print("Bibliotecas clássicas disponíveis; nenhuma câmera foi aberta.")
        except Exception as exc:
            print(f"Falha de ambiente: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.headless_demo:
        session = Session(make_engine("demo"))
        session.enroll(0.0)
        for sample in (0.2, 0.8):
            result = session.compare(sample)
            print(f"Simulação: distância {result.distance:.2f}; compatível={result.compatible}")
        session.clear()
        return 0

    try:
        importlib.import_module("tkinter")
        if args.engine != "demo":
            cv2 = importlib.import_module("cv2")
            importlib.import_module("PIL.ImageTk")
            if args.engine == "deep":
                importlib.import_module("face_recognition")
            elif not hasattr(cv2, "face"):
                raise RuntimeError("Instale opencv-contrib-python; remova outras distribuições OpenCV.")
        from .ui import run
        run(make_engine(args.engine), args.camera, simulated=args.engine == "demo")
    except (ImportError, OSError, RuntimeError) as exc:
        print(f"Não foi possível iniciar: {exc}. Consulte o README.", file=sys.stderr)
        return 1
    except Exception as exc:
        # Tk pode estar instalado mesmo em ambientes sem servidor gráfico.
        print(f"Falha ao iniciar a interface: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
