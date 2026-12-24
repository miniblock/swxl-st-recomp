"""Small private fixture, not a distributable game package."""
from pathlib import Path
import shutil, zipfile, subprocess, time, json

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"recomp_tex/work/launcher/split-fixture"
OUT.mkdir(exist_ok=True)
exe=OUT/"Samurai Warriors Setup.exe"
shutil.copyfile(ROOT/"recomp_tex/work/launcher/bin/Samurai Warriors.exe",exe)
with zipfile.ZipFile(OUT/"Samurai Warriors.data","w") as z:
    z.writestr("README.txt","Private setup-opening fixture only. Not a game package.")
ms=OUT/"startup-ms.txt"
clock=time.perf_counter()
r=subprocess.run([str(exe),"--startup-test",str(ms),"--root",str(OUT/"preview")],creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
result={"fixture_only":True,"exit":r.returncode,"wall_ms":round((time.perf_counter()-clock)*1000,2),
        "managed_ms":float(ms.read_text()),"exe_bytes":exe.stat().st_size,
        "data_bytes":(OUT/"Samurai Warriors.data").stat().st_size}
assert r.returncode==0
(OUT/"result.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result))
