"""Verifica recursos do ícone PE e dimensões reais, sem abrir a GUI."""
import struct
import sys
import pefile


def check(path):
    pe = pefile.PE(path)
    try:
        resources = pe.DIRECTORY_ENTRY_RESOURCE.entries
        group = next(x for x in resources if x.id == 14)
        data = group.directory.entries[0].directory.entries[0].data.struct
        raw = pe.get_data(data.OffsetToData, data.Size)
        reserved, kind, count = struct.unpack_from("<HHH", raw)
        assert (reserved, kind, count) == (0, 1, 4)
        icons = set()
        for index in range(count):
            width, height = struct.unpack_from("<BB", raw, 6 + index * 14)
            icons.add((width or 256, height or 256))
        assert icons == {(256, 256), (64, 64), (32, 32), (16, 16)}, icons
        print("Recurso PE RT_GROUP_ICON contém 256, 64, 32 e 16 px.")
    finally:
        pe.close()


if __name__ == "__main__":
    check(sys.argv[1])
