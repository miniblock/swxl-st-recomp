"""Ejecuta XL con datos privados y convierte las capturas a PNG."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
PK = ROOT / "static-recomp"
RUN = ROOT / "recomp_tex/run"
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("nombre")
    parser.add_argument("cuadros", type=int)
    parser.add_argument("--variante", default="purgatory")
    parser.add_argument("--desde", type=Path)
    parser.add_argument("--captura", type=int, action="append", default=[])
    parser.add_argument("--pulsa", action="append", default=[])
    parser.add_argument("--env", action="append", default=[])
    args = parser.parse_args()
    out = HERE / args.nombre
    cap = out / "cap"
    cap.mkdir(parents=True, exist_ok=True)
    datos = out / "datos"
    if not datos.exists():
        shutil.copytree(PK / "datos/xl", datos)
    shutil.copy2(RUN / "memcard/Mcd002.ps2", out / "card.ps2")
    build = ROOT / "recomp_tex/output" / args.variante
    env = {key: value for key, value in os.environ.items() if not key.startswith("PS2_")}
    env.update(PS2_AUTO_IMPORT="1", PS2_DISC2=str(PK / "discos/SW1.iso"))
    env.update(item.split("=", 1) for item in args.env)
    cmd = [build / "ps2run.exe", build / "SLUS_210.80", "--disc", PK / "discos/SW-XL.iso",
           "--game-dir", datos, "--memcard", out / "card.ps2", "--quick-dir", out / "quick",
           "--patches", build / "parches.txt", "--widescreen", "--window", "--no-record",
           "--frames", args.cuadros, "--frames-dir", cap,
           "--save-state", f"{args.cuadros - 1}:{out / 'final.state'}"]
    if args.desde:
        cmd += ["--load-state", args.desde.resolve()]
    for frame in args.captura:
        cmd += ["--frame-at", frame]
        for suffix in (".ppm", ".png"):
            (cap / f"frame_{frame:05d}{suffix}").unlink(missing_ok=True)
    for press in args.pulsa:
        cmd += ["--press", press]
    with (out / "run.log").open("wb") as log:
        result = subprocess.run(list(map(str, cmd)), env=env, cwd=out, stdout=log,
                                stderr=subprocess.STDOUT, timeout=1500)
    for frame in args.captura:
        path = cap / f"frame_{frame:05d}.ppm"
        if path.exists():
            with Image.open(path) as image:
                image.save(path.with_suffix(".png"))
            path.unlink()
    result.check_returncode()
    if "[ee] halted: frame limit reached" not in (out / "run.log").read_text(errors="replace"):
        raise SystemExit(f"El juego no llegó al cuadro final: {out / 'run.log'}")
    for frame in args.captura:
        if not (cap / f"frame_{frame:05d}.png").exists():
            raise SystemExit(f"Falta captura del cuadro {frame}: {out / 'run.log'}")
    print(f"{out}: cuadro final alcanzado")


if __name__ == "__main__":
    main()

