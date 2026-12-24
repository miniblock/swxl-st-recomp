"""Fresh-card acceptance using only newly generated cards and private runtime data."""
from pathlib import Path
import os, shutil, subprocess, json, gzip, hashlib
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
P=ROOT/"static-recomp"
O=ROOT/"recomp_tex/work/launcher/card-acceptance"
O.mkdir(parents=True,exist_ok=True)
seed=gzip.decompress((Path(__file__).parent/"resources/empty-card.gz").read_bytes())
assert len(seed)==8650752 and seed.startswith(b"Sony PS2 Memory Card Format ")
results=[]
for game,exe,program,disc in [
    ("xl","SamuraiWarriorsXL.exe","programa-16x9","SW-XL.iso"),
    ("sw1","SamuraiWarriors.exe","programa-16x9","SW1.iso"),
    ("purgatory","PurgatoryCastle.exe","programa-purgatory","SW-XL.iso"),
]:
    w=O/game
    w.mkdir(exist_ok=True)
    data=w/"game-data"
    if not data.exists():shutil.copytree(P/"datos"/("sw1" if game=="sw1" else "xl"),data)
    card=w/"new-empty-card.ps2"
    assert not card.exists(),"Refusing to overwrite even a private test card"
    card.write_bytes(seed)
    cap=w/"frames";cap.mkdir(exist_ok=True)
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("PS2_")}
    env.update(PS2_SCALE="1",PS2_DIRECT_PICTURE="1",PS2_AUTO_IMPORT="1",PS2_DISC2=str(P/"discos/SW1.iso"),
               PS2_IMPORT_CACHE=str(w/"import-sw1.dat"))
    if game=="purgatory":env.update(PS2_PURGATORY="1",PS2_PURGATORY_POOL=str(P/"datos/purgatory/torre.bin"),PS2_PURGATORY_RECORD=str(w/"progress.txt"))
    cmd=[str(P/"bin"/exe),str(data/program/("SLUS_208.78" if game=="sw1" else "SLUS_210.80")),
         "--patches",str(data/program/"parches.txt"),"--widescreen","--disc",str(P/"discos"/disc),
         "--game-dir",str(data),"--memcard",str(card),"--no-record","--frames","2602","--frames-dir",str(cap),"--frame-every","10000000"]
    for frame in [900,1500,2100,2600]:cmd+=["--frame-at",str(frame)]
    for frame in [600,900,1200,1500,1800,2100]:cmd+=["--press",f"{frame}:start:6"]
    with (w/"runner.log").open("wb") as log:
        r=subprocess.run(cmd,cwd=w,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
    for ppm in cap.glob("*.ppm"):
        Image.open(ppm).save(ppm.with_suffix(".png"));ppm.unlink()
    text=(w/"runner.log").read_text(errors="replace")
    results.append({"game":game,"exit":r.returncode,"card_sha256_before":hashlib.sha256(seed).hexdigest(),
                    "card_sha256_after":hashlib.sha256(card.read_bytes()).hexdigest(),
                    "card_log":[line for line in text.splitlines() if "[mc]" in line],
                    "screenshots":[str(p.relative_to(O)) for p in cap.glob("*.png")]})
    print(game,r.returncode,flush=True)
(O/"results.json").write_text(json.dumps(results,indent=2))
