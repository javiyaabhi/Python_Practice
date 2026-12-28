#!/usr/bin/env bash
# Reproduce the Blender environment used for the Greek Queen Project.
#
# The sandbox this project was produced in had no Blender application and no
# GPU. Blender's official Python module (`bpy`) plus headless Cycles CPU was
# used instead. This script recreates exactly that environment.
#
#   bash scripts/bootstrap_blender.sh
#
# Result: .venv/bin/python can `import bpy` and render with CYCLES on CPU.

set -euo pipefail

VERSION="${BPY_VERSION:-4.5.18}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/../.venv"
STUBS="$VENV/xstubs"

echo "== 1/4 python venv =="
if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install -q --upgrade pip

echo "== 2/4 bpy $VERSION =="
"$VENV/bin/pip" install -q --no-cache-dir "bpy==$VERSION"

echo "== 3/4 headless GL/X shims =="
# bpy links against X11/GL libraries that are absent on a bare container and the
# distro mirrors may be unreachable. We provide minimal stub shared objects and
# let a loop converge on the symbols the loader asks for. Cycles never calls
# them: rendering happens entirely on the CPU.
mkdir -p "$STUBS"
cat >/tmp/gq_build_stubs.py <<'PY'
import os, re, subprocess, pathlib
VENV = os.environ["GQ_VENV"]
STUB = os.path.join(VENV, "xstubs")
LIBS = ["libXrender.so.1","libXfixes.so.3","libXi.so.6","libxkbcommon.so.0","libSM.so.6",
        "libICE.so.6","libGL.so.1","libXt.so.6","libGLX.so.0","libOpenGL.so.0"]
syms = set()
def build():
    src = "".join(f"void {s}(void){{}}\n" for s in sorted(syms)) + "void _x_stub(void){}\n"
    pathlib.Path("/tmp/gq_stub.c").write_text(src)
    for L in LIBS:
        subprocess.run(["gcc","-shared","-fPIC","-o",f"{STUB}/{L}","/tmp/gq_stub.c",
                        f"-Wl,-soname,{L}"], check=True)
env = dict(os.environ, LD_LIBRARY_PATH=STUB)
build()
for i in range(200):
    p = subprocess.run([f"{VENV}/bin/python","-c","import bpy; print('IMPORT_OK')"],
                       capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    if "IMPORT_OK" in out:
        print(f"[stubs] import ok after {i} iterations, {len(syms)} symbols"); break
    m = re.search(r"undefined symbol: (\w+)", out)
    if not m:
        raise SystemExit("could not converge:\n" + out[-2000:])
    syms.add(m.group(1))
else:
    raise SystemExit("stub build did not converge")
PY
GQ_VENV="$VENV" "$VENV/bin/python" /tmp/gq_build_stubs.py

echo "== 4/4 verify a Cycles render =="
LD_LIBRARY_PATH="$STUBS" "$VENV/bin/python" - <<'PY'
import bpy, os, tempfile
sc = bpy.context.scene
bpy.ops.mesh.primitive_monkey_add()
bpy.ops.object.camera_add(location=(0, -5, 0), rotation=(1.5708, 0, 0))
sc.camera = bpy.context.object
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 4
sc.render.resolution_x = sc.render.resolution_y = 128
out = os.path.join(tempfile.gettempdir(), "gq_bootstrap_check.png")
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("[verify] cycles ok:", os.path.exists(out))
PY

cat <<EOF

Environment ready.

  export LD_LIBRARY_PATH="$STUBS"
  "$VENV/bin/python" scripts/character_creation.py   # rebuild the character
  "$VENV/bin/python" scripts/render_pipeline.py      # render inspection views
  "$VENV/bin/python" scripts/quality_check.py        # run the QA audit
EOF
