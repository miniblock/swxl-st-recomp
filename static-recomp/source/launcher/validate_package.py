from pathlib import Path
import zipfile, hashlib, json, struct

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"recomp_tex/work/launcher"
setup=(Path(__import__("sys").argv[1]) if len(__import__("sys").argv)>1 else OUT/"dist")/"Samurai Warriors Setup.exe"
archive=setup.parent/"Samurai Warriors.data"
if not archive.exists():archive=setup
def digest(data): return "-".join(f"{b:02X}" for b in hashlib.sha256(data).digest())
with zipfile.ZipFile(archive) as z:
    names=set(z.namelist())
    forbidden={"datos","discos","texturas","fuente","capturas","memcards-respaldo",
               "programa-16x9","programa-4x3","programa-purgatory","botones_xbox","botones_ps5","buttons_ps5","memcard"}
    for name in names:
        assert not any(p in forbidden or p.endswith(".bak") for p in name.split("/")),name
        assert not name.endswith((".ps2",".sav",".log")) and Path(name).name not in {
            "progreso.txt","progress.txt","keys.ini","tarjeta.ps2","parches.txt","ultimo.log","LEEME.txt","import-sw1.dat"},name
        assert not any(w in name.lower() for w in ("ps2","ps5","playstation")),name
        assert not name.startswith(("discs/","saves/","memcard/","Jugar-")),name
    checks=dict(line.split("\t") for line in z.read("package-sha256.tsv").decode().splitlines())
    assert set(checks)==names-{"package-sha256.tsv"},"Checksum list covers every file"
    for name,expected in checks.items(): assert digest(z.read(name))==expected,name
    assert z.read("Samurai Warriors.exe")== (OUT/"bin/Samurai Warriors.exe").read_bytes(),"Packaged launcher is current build"
    assert b"\r\n" in z.read("config.ini") and b"INTERNAL_RESOLUTION=2" in z.read("config.ini")
    assert b"RESOLUCION_INTERNA" not in z.read("config.ini")
    references=0
    for name in names:
        if name.startswith("textures/") and name.endswith(".tsv"):
            text=z.read(name).decode("utf-8-sig")
            assert "botones_" not in text,name
            for line in text.splitlines():
                if not line or line.startswith("#"):continue
                last=line.split("\t")[-1].replace("\\","/")
                if last.endswith(".png"):
                    assert __import__('posixpath').normpath(name.rsplit('/',1)[0]+'/'+last) in names,(name,last)
                    references+=1
    result={"pass":True,"setup_bytes":setup.stat().st_size,"data_bytes":archive.stat().st_size if archive!=setup else 0,"files":len(names),
            "verified_sha256":len(checks),"verified_texture_references":references,
            "launcher_current":True,"english_paths":True,"discs_and_saves_excluded":True}
(OUT/"package-validation.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result))
