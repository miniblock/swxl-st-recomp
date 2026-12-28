"""Run original BATs against a harmless recorder, compare with launcher commands."""
from pathlib import Path
import subprocess, os, json, ctypes, itertools

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "recomp_tex/work/launcher/command-tests"
OUT.mkdir(parents=True, exist_ok=True)
MAP = dict(line.split("\t") for line in (Path(__file__).parent/"resources/names.tsv").read_text().splitlines() if line and not line.startswith("#"))
LAUNCHER = ROOT/"recomp_tex/work/launcher/bin/Samurai Warriors.exe"
def norm(value):
    for old,new in MAP.items():
        value=value.replace(old+"\\",new+"\\").replace(old+"/",new+"/")
        if value.endswith("\\"+old): value=value[:-len(old)]+new
    value=value.replace("_ps5.tsv","_shapes.tsv")
    return value

stub=OUT/"Recorder.cs"
stub.write_text(r'''using System;using System.IO;using System.Collections;using System.Linq;using System.Text;
class Recorder{static void Main(string[] args){using(var w=new StreamWriter(Environment.GetEnvironmentVariable("BAT_OUT"),false,new UTF8Encoding(false))){
w.WriteLine("EXE="+Path.GetFileName(Environment.GetCommandLineArgs()[0]));
foreach(string a in args)w.WriteLine("ARG="+a);
foreach(DictionaryEntry kv in Environment.GetEnvironmentVariables())if(((string)kv.Key).StartsWith("PS2_"))w.WriteLine(kv.Key+"="+kv.Value);
}}}''')
subprocess.run([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe","/nologo","/target:exe",f"/out:{OUT/'Recorder.exe'}",str(stub)], check=True,creationflags=subprocess.CREATE_NO_WINDOW)
base=OUT/"Referencia con espacios á"
base.mkdir(exist_ok=True)
for directory in ["bin","datos/xl","datos/sw1","datos/purgatory","texturas","textures","texturas/botones_xbox","texturas/botones_ps5","textures/buttons_xbox","textures/buttons_shapes","textures/purgatory"]:
    (base/directory).mkdir(parents=True,exist_ok=True)
for name in ["SamuraiWarriorsXL.exe","SamuraiWarriorsXL-4x3.exe","SamuraiWarriors.exe","SamuraiWarriors-4x3.exe","PurgatoryCastle.exe"]:
    (base/"bin"/name).write_bytes((OUT/"Recorder.exe").read_bytes())
for filename in ["Jugar-XL.bat","Jugar-SW1.bat","Jugar-Purgatory.bat"]:
    (base/filename).write_bytes((ROOT/"static-recomp"/filename).read_bytes())
for folder in ["texturas","textures"]:
    for name in ["textures_index.tsv","textures_index_xbox.tsv","textures_index_ps5.tsv","textures_index_purgatory.tsv","textures_index_purgatory_xbox.tsv","textures_index_purgatory_ps5.tsv"]:
        (base/folder/name).touch()
        (base/folder/name.replace("ps5","shapes")).touch()
for folder in ["texturas/botones_xbox","texturas/botones_ps5","textures/buttons_xbox","textures/buttons_shapes"]:
    (base/folder/"textures_index.tsv").touch()
for suffix in ("","_xbox","_shapes"): (base/f"textures/purgatory/textures_index{suffix}.tsv").touch()

ctypes.windll.shell32.CommandLineToArgvW.restype=ctypes.POINTER(ctypes.c_wchar_p)
ctypes.windll.shell32.CommandLineToArgvW.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)]
ctypes.windll.kernel32.LocalFree.argtypes=[ctypes.c_void_p]
def argv(s):
    n=ctypes.c_int();p=ctypes.windll.shell32.CommandLineToArgvW("program.exe "+s,ctypes.byref(n))
    result=[p[i] for i in range(1,n.value)];ctypes.windll.kernel32.LocalFree(p);return result
def fields(path):
    return [s.split("=",1) for s in path.read_text(encoding="utf-8-sig").splitlines() if "=" in s]
results=[]
count=0
for game,bat in [("xl","Jugar-XL.bat"),("sw1","Jugar-SW1.bat"),("purgatory","Jugar-Purgatory.bat")]:
    for aspect,buttons,aa,hd,full,hud,sound,auto in [
        ("16:9","xbox","1","1","0","2","stereo","1"),
        ("4:3","ps2","0","0","1","0","5.1","0"),
        ("16:9","ps5","2","1","1","1","5.1","0"),
        ("4:3","xbox","2","0","0","2","stereo","1"),
        ("16:9","ps5","0","0","0","0","stereo","1"),
        ("16:9","ps2","1","1","1","1","5.1","1"),
        ("16:10","xbox","1","1","0","2","stereo","1"),
    ]:
        values={"INTERNAL_RESOLUTION":"3","ASPECT":aspect,"BUTTONS":buttons,"ANTIALIASING":aa,"HD_TEXTURES":hd,"FULLSCREEN":full,"HUD_4_3":hud,"SOUND":sound,"AUTO_IMPORT":auto,
                "FIRST_CONTROLLER_PLAYER":str(1+count%2),"KEYBOARD_PLAYER":str(count%3)}
        # a BAT has no 16:10: compared with its 16:9
        legacy={next((k for k,v in MAP.items() if v==key),key):("estereo" if value=="stereo" else "16:9" if value=="16:10" else value) for key,value in values.items()}
        (base/"config.ini").write_text("".join(f"{k}={v}\r\n" for k,v in legacy.items()),encoding="ascii")
        record=OUT/"bat-result.txt"
        env={k:v for k,v in os.environ.items() if not k.startswith("PS2_")}
        env["BAT_OUT"]=str(record)
        subprocess.run(["cmd.exe","/d","/c",str(base/bat)],cwd=base,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        expected=fields(record)
        if aspect=="16:10": expected.append(["PS2_ASPECT","16:10"])  # the BAT files predate it: the 16:9 program and this
        expected_args=[norm(v) for k,v in expected if k=="ARG"]
        expected_env={k:norm(v) for k,v in expected if k.startswith("PS2_")}
        new={**values,"BUTTONS":{"ps5":"shapes","ps2":"classic"}.get(buttons,buttons)}
        (base/"config.ini").write_text("".join(f"{k}={v}\r\n" for k,v in new.items()),encoding="ascii")
        command=OUT/"launcher-result.txt"
        subprocess.run([str(LAUNCHER),"--root",str(base),"--play",game,"--show-command",str(command)],check=True)
        actual=dict(fields(command))
        actual_env={k:v for k,v in actual.items() if k.startswith("PS2_")}
        # The BAT files predate the field of view, the lock-on and the whistle: every game gets them.
        assert (actual_env.pop("PS2_FOV"),actual_env.pop("PS2_LOCK_ON"),actual_env.pop("PS2_WHISTLE"))==("54","1","1")
        # Nor do they set the controller assignment.
        assert (actual_env.pop("PS2_FIRST_CONTROLLER_PLAYER"),actual_env.pop("PS2_KEYBOARD_PLAYER"))==(values["FIRST_CONTROLLER_PLAYER"],values["KEYBOARD_PLAYER"])
        assert (actual_env.pop("PS2_CAMERA_SPEED"),actual_env.pop("PS2_CAMERA_INVERT_X"),actual_env.pop("PS2_CAMERA_INVERT_Y"))==("5","0","0")
        assert actual_env.pop("PS2_ANISO")=="0"
        assert actual_env.pop("PS2_CONFIG_INI")==str(base/"config.ini")
        if game!="sw1":
            assert actual_env.pop("PS2_IMPORT_CACHE")==str(base/"saves/import-sw1.dat")
        if game=="xl" and auto=="0":
            assert actual_env.pop("PS2_IMPORT_FORGET")=="1"
        # Intended differences: window titles, and Purgatory Castle's own signs without the HD textures.
        expected_env["PS2_WINDOW_TITLE"]={"xl":"Samurai Warriors: Xtreme Legends","sw1":"Samurai Warriors","purgatory":"Samurai Warriors: Purgatory Castle"}[game]
        if game=="purgatory" and hd=="0": expected_env["PS2_TEX_OVERRIDES"]=str(base/("textures/purgatory/textures_index%s.tsv"%{"xbox":"_xbox","ps5":"_shapes"}.get(buttons,"")))
        if not expected_env.get("PS2_TEX_OVERRIDES",".tsv").endswith(".tsv"): expected_env["PS2_TEX_OVERRIDES"]+="\\textures_index.tsv"
        assert actual_env==expected_env,(game,values,"environment",actual_env,expected_env)
        assert argv(actual["ARGS"])==expected_args,(game,values,"arguments",argv(actual["ARGS"]),expected_args)
        assert Path(actual["EXE"]).name==dict(expected)["EXE"],(actual,expected)
        count+=1
        results.append({"game":game,"settings":values,"pass":True})
(OUT/"results.json").write_text(json.dumps({"combinations":count,"all_passed":True,
    "intentional_additions":["PS2_IMPORT_CACHE","PS2_IMPORT_FORGET (XL Off)"],"results":results},indent=2),encoding="utf-8")
print(f"PASS: {count} BAT-equivalent commands/environments; shared IMPORT cache and explicit Off verified.")
