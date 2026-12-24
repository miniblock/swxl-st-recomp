"""Mide pausas en la misma secuencia, con memory card y caches privados.

  python perf_pauses.py --tag x                          escena de batalla corta
  python perf_pauses.py --tag x --escena oficiales       anuncios de enfrentamientos entre oficiales
  python perf_pauses.py --tag x --replay run_....inputs  partida grabada (usa su .inputs.ps2 como memory card)
  python perf_pauses.py --self-test
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TEMP = Path(r"%USERPROFILE%\AppData\Local\Temp\2\opencode")
STATES = ROOT / "recomp_tex/run/states"
WARMUP = 120  # cuadros tras cargar el estado: se informan aparte, no se ocultan

# escena: (ultimo cuadro, cuadros que se capturan, pulsaciones); todas parten de battle.state (cuadro 5800)
ESCENAS = {
    "batalla": (6801, [6300, 6800], ["5950:lup:200", "6200:square:5", "6220:square:5"]),
    "oficiales": (7301, [6300, 6800, 7300], [
        "5850:lup:300", "6200:square:4", "6220:square:4", "6240:square:4", "6260:square:4", "6280:square:4",
        "6320:lup+lright:200", "6550:triangle:6", "6600:triangle:6", "6700:lup:400", "7100:circle:6"]),
}


def stats(rows):
    if not rows:
        raise ValueError("No hay suficientes cuadros medidos")
    times = sorted(float(r[1]) for r in rows)
    return {
        "frames": len(rows),
        "median_ms": times[len(times) // 2],
        "p99_ms": times[min(len(times) - 1, int(len(times) * .99))],
        "max_ms": times[-1],
        "over_33ms": sum(t > 33.4 for t in times),
        "over_50ms": sum(t > 50 for t in times),
        "over_100ms": sum(t > 100 for t in times),
        "slowest": [{"frame": int(r[0]), "ms": float(r[1]), "interpreted": int(r[6])}
                    for r in sorted(rows, key=lambda r: -float(r[1]))[:15]],
    }


def summary(path):
    rows = [line.split() for line in path.read_text().splitlines()[1:]]
    rows = [r for r in rows if len(r) == 8]
    return {"arranque": stats(rows[:WARMUP]), "juego": stats(rows[WARMUP:])}


def log_facts(text):
    loads = re.findall(r"loaded live .*?([0-9a-f]{16})\.png", text)
    return {
        "texture_loads": len(loads), "texture_unique": len(set(loads)),
        "ee_live_stops": len(re.findall(r"the game waits", text)),
        "sound_ran_dry": len(re.findall(r"the sound ran dry at frame", text)),
        "messages": [l for l in text.splitlines() if l.startswith(("[replay]", "[audio] the device")) or "preload" in l][:12],
    }


def self_test():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "f.txt"
        ms = [500.0] + [10.0] * (WARMUP - 1) + [16.0] * 97 + [33.4, 50.0, 101.0]
        f.write_text("cabecera\n" + "".join(f"{i} {t} 0 0 0 0 0 0\n" for i, t in enumerate(ms)) + "cortada 1\n")
        s = summary(f)
        assert s["arranque"]["max_ms"] == 500 and s["arranque"]["frames"] == WARMUP
        j = s["juego"]
        assert (j["frames"], j["median_ms"], j["p99_ms"], j["max_ms"]) == (100, 16, 101, 101)
        assert (j["over_33ms"], j["over_50ms"], j["over_100ms"]) == (2, 1, 1)
        assert j["slowest"][0]["frame"] == len(ms) - 1
    line = "[gpu] loaded live 2x .png texture override: C:\\x\\72a069182ce3bb2e.png (8x8)\n"
    assert log_facts(line * 3)["texture_loads"] == 3 and log_facts(line * 3)["texture_unique"] == 1
    print("self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", type=Path, default=ROOT / "static-recomp/bin/SamuraiWarriorsXL.exe")
    ap.add_argument("--programa", type=Path, default=ROOT / "static-recomp/datos/xl/programa-16x9",
                    help="carpeta con SLUS_210.80 y parches.txt")
    ap.add_argument("--tag")
    ap.add_argument("--escena", choices=ESCENAS, default="batalla")
    ap.add_argument("--replay", type=Path)
    ap.add_argument("--frames", type=int, help="ultimo cuadro (con --replay)")
    ap.add_argument("--sin-texturas", action="store_true")
    ap.add_argument("--diagnostico", action="store_true", help="PS2_HITCH_LOG: dice la causa, pero altera un poco los tiempos")
    ap.add_argument("--capturar-vu", action="store_true", help="cache VU vacio: graba todos los programas VU (no sirve para medir)")
    ap.add_argument("--env", action="append", default=[], metavar="NOMBRE=VALOR")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.tag:
        ap.error("falta --tag")
    # Una carpeta nueva evita mezclar caches o sobrescribir evidencia anterior.
    work = TEMP / ("swxl-pausas-" + args.tag)
    work.mkdir()
    (work / "captures").mkdir()  # el runner no la crea y entonces no guarda nada
    package = ROOT / "static-recomp"
    shutil.copytree(package / "datos/xl", work / "xl")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PS2_")}
    env.update({
        "PS2_SCALE": "2", "PS2_HUD_43": "1", "PS2_AUTO_IMPORT": "1",
        "PS2_DISC2": str(package / "discos/SW1.iso"),
        "PS2_FRAME_LOG": str(work / "frames.txt"),
    })
    if args.diagnostico:
        env.update({"PS2_HITCH_LOG": "50", "PS2_HITCH_PICTURES": str(work / "pictures.txt")})
    if args.capturar_vu:
        for name in ("vu-live-vacio", "vu1", "vu0"):
            (work / name).mkdir()
        env.update({"PS2_VU_LIVE": str(work / "vu-live-vacio"), "PS2_VU_RECORD": str(work / "vu1"),
                    "PS2_VU0_RECORD": str(work / "vu0")})
    if not args.sin_texturas:
        env["PS2_TEX_OVERRIDES"] = str(package / "texturas")
    for item in args.env:
        key, value = item.split("=", 1)
        env[key] = value
    cmd = [
        str(args.exe.resolve()), str((args.programa / "SLUS_210.80").resolve()),
        "--disc", str(package / "discos/SW-XL.iso"),
        "--game-dir", str(work / "xl"), "--memcard", str(work / "card.ps2"),
        "--quick-dir", str(work / "quick"),
        "--patches", str((args.programa / "parches.txt").resolve()),
        "--widescreen", "--window", "--no-record", "--frames-dir", str(work / "captures"),
    ]
    if args.replay:
        shutil.copy2(args.replay, work / "partida.inputs")
        shutil.copy2(str(args.replay) + ".ps2", work / "card.ps2")
        last = args.frames or 38000
        cmd += ["--replay", str(work / "partida.inputs"), "--frames", str(last), "--frame-every", "3000"]
    else:
        shutil.copy2(package / "memcard/Mcd001.ps2", work / "card.ps2")
        last, shots, presses = ESCENAS[args.escena]
        cmd += ["--load-state", str(STATES / "battle.state"), "--frames", str(last)]
        cmd += [a for s in shots for a in ("--frame-at", str(s))] + [a for p in presses for a in ("--press", p)]
    (work / "command.json").write_text(json.dumps({"cmd": cmd, "env": {
        k: v for k, v in env.items() if k.startswith("PS2_")}}, indent=2))
    start = time.perf_counter()
    with (work / "run.log").open("wb") as log:
        code = subprocess.run(cmd, cwd=package, env=env, stdout=log, stderr=subprocess.STDOUT,
                              timeout=240 + last / 20).returncode
    text = (work / "run.log").read_text(encoding="utf-8", errors="replace")
    report = {"exit_code": code, "wall_seconds": round(time.perf_counter() - start, 1),
              **log_facts(text), **summary(work / "frames.txt")}
    (work / "summary.json").write_text(json.dumps(report, indent=2))
    print(work)
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
