"""내보낸 .glb에서 면의 방향과 색을 작은 숫자로 변환. 보이는 모양은 그대로 유지, 파일 크기는 4분의 1쯤 감소. build.sh에서 실행.

glTF 확장 KHR_mesh_quantization 사용. three.js는 별도 설정 없이 읽기 가능.
"""
import json
import struct
import sys
from array import array
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
size = struct.unpack("<I", raw[12:16])[0]
doc, body = json.loads(raw[20:20 + size]), raw[28 + size:]
views, out = [], bytearray()


def read(a, width):
    """이 자리(accessor)에 담긴 바이트."""
    view = doc["bufferViews"][a["bufferView"]]
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    return body[start:start + a["count"] * width]


# 조각이 아니라 자리(accessor)마다 한 번씩 변환 (여러 조각이 같은 자리를 함께 쓰는 경우 있음)
role = {i: name for mesh in doc["meshes"] for part in mesh["primitives"] for name, i in [*part["attributes"].items(), ("index", part["indices"])]}
for i, a in enumerate(doc["accessors"]):
    name, stride = role[i], None
    if name in ("NORMAL", "COLOR_0"):
        assert (a["componentType"], a["type"]) == (5126, "VEC3"), (name, a)
        f = array("f", read(a, 12))
        low, top, kind, code, stride = (-1, 127, "b", 5120, 4) if name == "NORMAL" else (0, 65535, "H", 5123, 8)
        small = array(kind, bytes(a["count"] * stride))
        for k in range(3):
            small[k::4] = array(kind, (round(max(low, min(1, v)) * top) for v in f[k::3]))
        a.update(componentType=code, normalized=True)
        data = small.tobytes()
    else:
        data = read(a, 12 if name == "POSITION" else {5123: 2, 5125: 4}[a["componentType"]])
    out.extend(b"\0" * (-len(out) % 4))
    views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data)} | ({"byteStride": stride} if stride else {}))
    out.extend(data)
    a["bufferView"] = i
    a.pop("byteOffset", None)
doc["bufferViews"], doc["buffers"] = views, [{"byteLength": len(out)}]
for key in ("extensionsUsed", "extensionsRequired"):
    doc[key] = sorted({*doc.get(key, []), "KHR_mesh_quantization"})
text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
text += b" " * (-len(text) % 4)
out.extend(b"\0" * (-len(out) % 4))
path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(out), b"BIN\0") + out)
print("작게 담음:", len(raw), "->", path.stat().st_size, "바이트")
