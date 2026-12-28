import gzip
import struct
import zlib
from pathlib import Path

NUMBERS = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}
LISTS = {7: "b", 11: "i", 12: "q"}


class Reader:
    def __init__(self, raw):
        self.raw, self.at = raw, 0

    def one(self, form):
        value = struct.unpack_from(form, self.raw, self.at)[0]
        self.at += struct.calcsize(form)
        return value

    def text(self):
        size = self.one(">H")
        self.at += size
        return self.raw[self.at - size:self.at].decode("utf-8", "replace")

    def value(self, kind):
        if kind in NUMBERS:
            return self.one(NUMBERS[kind])
        if kind == 8:
            return self.text()
        if kind in LISTS:
            size = self.one(">i")
            found = struct.unpack_from(f">{size}{LISTS[kind]}", self.raw, self.at)
            self.at += struct.calcsize(f">{size}{LISTS[kind]}")
            return found
        if kind == 9:
            inner, size = self.one(">B"), self.one(">i")
            found = [self.value(inner) for _ in range(size)]
            return [one[""] if inner == 10 and list(one) == [""] else one for one in found]
        found = {}
        while inner := self.one(">B"):
            name = self.text()
            found[name] = self.value(inner)
        return found


def tags(raw):
    reader = Reader(raw)
    kind = reader.one(">B")
    reader.text()
    return reader.value(kind)


def short(name):
    return name.replace("minecraft:", "")


class World:
    """A saved world, read from its files after the game closed it."""

    def __init__(self, folder):
        self.folder, self.chunks = Path(folder), {}

    def chunk(self, cx, cz):
        if (cx, cz) not in self.chunks:
            self.chunks[cx, cz] = self.read(cx, cz)
        return self.chunks[cx, cz]

    def region_data(self, kind, cx, cz):
        file = self.folder / f"dimensions/minecraft/overworld/{kind}/r.{cx >> 5}.{cz >> 5}.mca"
        if not file.exists():
            return None
        with file.open("rb") as raw:
            raw.seek(((cx & 31) + (cz & 31) * 32) * 4)
            place = struct.unpack(">I", raw.read(4))[0]
            if place == 0:
                return None
            raw.seek((place >> 8) * 4096)
            size, packing = struct.unpack(">IB", raw.read(5))
            data = raw.read(size - 1)
        return tags({1: gzip.decompress, 2: zlib.decompress, 3: bytes}[packing](data))

    def read(self, cx, cz):
        chunk = self.region_data("region", cx, cz)
        if chunk is None:
            return None
        chunk["by_height"] = {part["Y"]: self.unpack(part["block_states"]) for part in chunk["sections"] if "block_states" in part}
        return chunk

    def unpack(self, states, size=4096, minimum=4):
        names = [short(entry if isinstance(entry, str) else entry.get("Name") or entry.get("name") or entry["id"]) for entry in states["palette"]]
        if len(names) == 1:
            return names * size
        bits = max(minimum, (len(names) - 1).bit_length())
        each, mask = 64 // bits, (1 << bits) - 1
        found = [names[(word >> (slot * bits)) & mask] for word in states["data"] for slot in range(each)]
        return found[:size]

    def biome(self, x, y, z):
        section = next(s for s in self.chunk(x >> 4, z >> 4)["sections"] if s["Y"] == y >> 4)
        biomes = self.unpack(section["biomes"], size=64, minimum=1)
        return biomes[(y & 12) << 2 | (z & 12) | (x & 12) >> 2]

    def block(self, x, y, z):
        chunk = self.chunk(x >> 4, z >> 4)
        part = chunk and chunk["by_height"].get(y >> 4)
        return part[(y & 15) << 8 | (z & 15) << 4 | (x & 15)] if part else "unsaved" if chunk is None else "air"

    def find(self, end, middle, reach):
        """Every block around a place whose name ends like this."""
        found = []
        for cx in range((middle[0] - reach) >> 4, ((middle[0] + reach) >> 4) + 1):
            for cz in range((middle[2] - reach) >> 4, ((middle[2] + reach) >> 4) + 1):
                chunk = self.chunk(cx, cz) or {"by_height": {}}
                for height, part in chunk["by_height"].items():
                    if not any(name.endswith(end) for name in set(part)):
                        continue
                    for i, name in enumerate(part):
                        spot = (cx * 16 + (i & 15), height * 16 + (i >> 8), cz * 16 + (i >> 4 & 15))
                        if name.endswith(end) and all(abs(spot[k] - middle[k]) <= reach for k in range(3)):
                            found.append(spot)
        return found

    def items(self, spot):
        """What the container at a place holds, as numbers by item name."""
        chunk = self.chunk(spot[0] >> 4, spot[2] >> 4) or {}
        for entity in chunk.get("block_entities", []):
            if (entity["x"], entity["y"], entity["z"]) == tuple(spot):
                return count(entity.get("Items", []))
        return {}


def count(stacks):
    found = {}
    for stack in stacks:
        name = short(stack["id"])
        found[name] = found.get(name, 0) + stack.get("count", 1)
    return found
