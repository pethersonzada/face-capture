"""Copia avisos de terceiros e registra versões; não certifica licenças."""
import importlib.metadata as metadata
from pathlib import Path
import re
import sys


def collect(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    rows = ["# Dependências do executável", "", "Inventário de build; requer revisão humana.", ""]
    for name in ("numpy", "opencv-contrib-python", "Pillow", "pyinstaller"):
        dist = metadata.distribution(name)
        label = re.sub(r"[^a-zA-Z0-9_.-]", "_", name)
        folder = target / label
        folder.mkdir(exist_ok=True)
        copied = []
        for index, entry in enumerate(dist.files or ()):
            filename = entry.name.lower()
            if not any(token in filename for token in ("license", "licence", "notice", "copying")):
                continue
            source = dist.locate_file(entry)
            if source.is_file():
                output = folder / f"{index:04d}-{entry.name}"
                output.write_bytes(source.read_bytes())
                copied.append(output.name)
        rows.append(f"- {name} {dist.version}: {len(copied)} arquivos de avisos/licenças")
        if not copied:
            rows.append("  - Nenhum aviso encontrado automaticamente: revisão obrigatória.")
    rows.extend(["", "Inclui código e bibliotecas nativas empacotadas. Revise também Tcl/Tk, Python,",
                 "bibliotecas do sistema e demais componentes transitivos antes de distribuir."])
    (target / "INVENTARIO.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
