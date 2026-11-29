"""Atalho compatível para a demonstração clássica."""
from face_capture.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main(default_engine="lbph"))
