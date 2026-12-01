import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

binary = Path(sys.argv[1]).resolve()
binary.chmod(0o755)
source = Path("example.heic")
url = "https://raw.githubusercontent.com/strukturag/libheif/12a259a5882dd99d45ec5fc77e296a3b620d1e2e/examples/example.heic"
with urlopen(url, timeout=60) as response:
    source.write_bytes(response.read())
assert hashlib.sha256(source.read_bytes()).hexdigest() == "7f8b363e4936c0666a25f64f3a92fda10bd8e5453be4592530b65a55dd98f3f2"

results = Path("results")
results.mkdir()
def vips(*args):
    return subprocess.check_output([binary, *map(str, args)], text=True).strip()

def check_jpeg(path, width, height):
    assert path.read_bytes().startswith(b"\xff\xd8")
    raw = Path("decoded.rgb")
    vips("rawsave", path, raw)
    assert raw.stat().st_size == width * height * 3
    assert float(vips("deviate", path)) > 1
    vips("getpoint", path, width - 1, height - 1)

full = results / "converted.jpg"
vips("copy", source, full)
check_jpeg(full, 1280, 854)
for x, y, expected in [(100, 100, (147, 159, 181)), (300, 300, (252, 254, 254)), (600, 400, (55, 41, 46))]:
    pixel = [float(v) for v in vips("getpoint", full, x, y).split()]
    assert len(pixel) == 3 and max(abs(a - b) for a, b in zip(pixel, expected)) < 28, pixel

thumb = results / "thumbnail.jpg"
vips("thumbnail", source, f"{thumb}[Q=70]", 720, "--size", "down")
check_jpeg(thumb, 720, 480)
data = binary.read_bytes()
report = dict(binary=binary.name, size=len(data), sha256=hashlib.sha256(data).hexdigest(), vips=vips("--version"))
print(json.dumps(report))
(results / "report.json").write_text(json.dumps(report, indent=2))
