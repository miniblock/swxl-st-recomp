using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace Samurai {
    static class Resources {
        internal static Stream Open(string name) { return Assembly.GetExecutingAssembly().GetManifestResourceStream("resources/" + name); }
        internal static string Text(string name) { using (var r = new StreamReader(Open(name), Encoding.UTF8)) return r.ReadToEnd(); }
        internal static void Export(string name, string path) { using(var s=Open(name)) using(var f=File.Create(path)) s.CopyTo(f); }
    }
    static class Names {
        internal static readonly Dictionary<string,string> Map = Resources.Text("names.tsv").Split('\n')
            .Where(s=>s.Trim().Length>0 && !s.StartsWith("#")).Select(s=>s.TrimEnd('\r').Split('\t'))
            .ToDictionary(a=>a[0],a=>a[1],StringComparer.OrdinalIgnoreCase);
        internal static string Part(string s) { string value; return Map.TryGetValue(s,out value)?value:s; }
        // Whatever the player had beside the old save file keeps its name: only the folder and that file change.
        internal static string PathName(string s) {
            string[] a=s.Replace('/','\\').Split('\\');
            int saves=Array.FindIndex(a,p=>p.Equals("memcard",StringComparison.OrdinalIgnoreCase));
            for(int i=0;i<a.Length;i++)
                if(saves<0||i<=saves||i==saves+1&&i==a.Length-1&&a[i].Equals("Mcd001.ps2",StringComparison.OrdinalIgnoreCase))a[i]=Part(a[i]);
            // The game keeps dated copies in <save>.backups\<save>_<date>: they follow the new name, so it can still restore them.
            string joined=System.Text.RegularExpressions.Regex.Replace(String.Join("\\",a),@"(?<=^|\\)Mcd001\.backups(?=\\|$)(\\Mcd001_)?",
                m=>m.Groups[1].Success?"game.backups\\game_":"game.backups",System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            return System.Text.RegularExpressions.Regex.Replace(joined,@"(?<=^data\\purgatory\\)(tarjeta|card)\.backups(?=\\|$)(\\(tarjeta|card)_)?",
                m=>m.Groups[2].Success?"purgatory.backups\\purgatory_":"purgatory.backups",System.Text.RegularExpressions.RegexOptions.IgnoreCase);
        }
    }
    sealed class Ini {
        internal readonly Dictionary<string,string> Values = new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        internal string[] Lines;
        internal Encoding Encoding;
        internal static readonly string[] Keys = {"INTERNAL_RESOLUTION","ASPECT","FIELD_OF_VIEW","HUD_4_3","BUTTONS","ANTIALIASING","ANISOTROPIC","LOCK_ON","CAMERA_SPEED","CAMERA_INVERT_X","CAMERA_INVERT_Y","SOUND","AUTO_IMPORT","HD_TEXTURES","FULLSCREEN","FIRST_CONTROLLER_PLAYER","KEYBOARD_PLAYER"};
        internal Ini(string path) {
            Encoding=new UTF8Encoding(false);
            string text=Resources.Text("default.ini");
            if(File.Exists(path)) {
                byte[] bytes=File.ReadAllBytes(path);
                if(bytes.Length>=2 && bytes[0]==255 && bytes[1]==254) Encoding=new UnicodeEncoding(false,true);
                else if(bytes.Length>=2 && bytes[0]==254 && bytes[1]==255) Encoding=new UnicodeEncoding(true,true);
                else if(bytes.Length>=3 && bytes[0]==239 && bytes[1]==187 && bytes[2]==191) Encoding=new UTF8Encoding(true);
                else { try { new UTF8Encoding(false,true).GetString(bytes); } catch(DecoderFallbackException) { Encoding=System.Text.Encoding.GetEncoding(1252); } }
                using(var r=new StreamReader(path,Encoding,true)) text=r.ReadToEnd();
            }
            Lines=Regex.Split(text.TrimEnd('\r','\n'),"\r\n|\n|\r");
            foreach(string line in Regex.Split(Resources.Text("default.ini"),"\r\n|\n")) Parse(line);
            foreach(string line in Lines) Parse(line);
            // A new installation (no file yet) on a 16:10 screen, such as the Steam Deck's, starts in 16:10. A file that exists is left alone.
            if(!File.Exists(path)&&(TestTallScreen??TallScreen))Values["ASPECT"]="16:10";
            if(Values["FIRST_CONTROLLER_PLAYER"]!="1"&&Values["FIRST_CONTROLLER_PLAYER"]!="2")Values["FIRST_CONTROLLER_PLAYER"]="1";
            if(!new[]{"0","1","2"}.Contains(Values["KEYBOARD_PLAYER"]))Values["KEYBOARD_PLAYER"]="1";
        }
        internal static bool? TestTallScreen;
        static bool TallScreen { get {
            double h=System.Windows.SystemParameters.PrimaryScreenHeight;
            return h>0&&Math.Abs(System.Windows.SystemParameters.PrimaryScreenWidth/h-1.6)<.01;
        } }
        void Parse(string line) {
            var m=Regex.Match(line,@"^\s*([^;#=\s]+)\s*=\s*(.*?)\s*$");
            if(!m.Success)return;
            string key=Names.Part(m.Groups[1].Value),value=Names.Part(m.Groups[2].Value);
            if(key.Equals("BUTTONS",StringComparison.OrdinalIgnoreCase)) { // names used by earlier versions
                value=value.ToLowerInvariant();if(value!="xbox")value="playstation";
            }
            Values[key]=value;
        }
        // Comments written by the previous version, replaced by today's text. The player's own comments are never touched.
        static readonly string[] OldComments={"; 1 = original PS2, 2 =","; 1 = original, 2 = recommended, 3 = sharp","; xbox, ps5, ps2.","; xbox, shapes (modern)","; 1 = enhanced textures, 0 = original PS2"};
        static readonly string[] NewComments={"; 1 = 720x480","; 1 = 720x480","; xbox, playstation.","; xbox, playstation.","; 1 = enhanced textures"};
        static string[] DefaultLines { get { return Regex.Split(Resources.Text("default.ini").TrimEnd('\r','\n'),"\r\n|\n"); } }
        static string Comment(string line) {
            int i=Array.FindIndex(OldComments,s=>line.StartsWith(s,StringComparison.Ordinal));
            return i<0?line:DefaultLines.First(s=>s.StartsWith(NewComments[i],StringComparison.Ordinal));
        }
        internal string this[string key] { get { return Values[key]; } set { Values[key]=value; } }
        internal void Save(string path, bool translate) {
            var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var output=new List<string>();
            foreach(string line in translate?DefaultLines:Lines) {
                var m=Regex.Match(line,@"^(\s*)([^;#=\s]+)(\s*=\s*)(.*)$");
                if(m.Success) {
                    string key=Names.Part(m.Groups[2].Value); seen.Add(key);
                    output.Add(m.Groups[1].Value+key+m.Groups[3].Value+(Values.ContainsKey(key)?Values[key]:m.Groups[4].Value));
                } else output.Add(Comment(line));
            }
            foreach(string key in translate?Values.Keys.ToArray():Keys) if(!seen.Contains(key)) output.Add(key+"="+Values[key]);
            Atomic.Write(path,Encoding.GetBytes(String.Join("\r\n",output)+"\r\n"),Encoding.GetPreamble());
        }
    }
    static class Atomic {
        internal static void Write(string path,byte[] bytes,byte[] preamble) {
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(path)));
            string tmp=path+".new-"+Guid.NewGuid().ToString("N");
            try {
                using(var f=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) { f.Write(preamble,0,preamble.Length); f.Write(bytes,0,bytes.Length); f.Flush(true); }
                if(File.Exists(path)) File.Replace(tmp,path,null); else File.Move(tmp,path);
            } finally { if(File.Exists(tmp)) File.Delete(tmp); }
        }
        internal static void Text(string path,string text) { Write(path,new UTF8Encoding(false).GetBytes(text),new byte[0]); }
        internal static string Hash(string path) { using(var f=File.OpenRead(path)) using(var sha=new SHA256Cng()) return BitConverter.ToString(sha.ComputeHash(f)); }
    }
    static class CardSeed {
        internal const string Game="saves\\game.sav",Purgatory="data\\purgatory\\purgatory.sav";
        internal static bool Blank(string path) { return Atomic.Hash(path)==Resources.Text("empty-card.sha256").Trim(); }
        internal static void Ensure(string root,string existingRoot) {
            foreach(string relative in new[]{Game,Purgatory}) {
                string path=SafePath.Under(root,relative);
                if(File.Exists(path)||existingRoot!=null&&File.Exists(SafePath.Under(existingRoot,relative)))continue;
                // Progress left by an earlier version always wins over an empty file.
                string earlier=SafePath.Under(existingRoot??root,relative==Game?"memcard\\Mcd001.ps2":"data\\purgatory\\card.ps2");
                if(File.Exists(earlier)) {
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    string copy=path+".copy-"+Guid.NewGuid().ToString("N");
                    try {
                        File.Copy(earlier,copy);
                        if(Atomic.Hash(copy)!=Atomic.Hash(earlier))throw new IOException("Your saved games could not be copied. Nothing was changed.");
                        File.Move(copy,path);
                    }finally{if(File.Exists(copy))File.Delete(copy);}
                    continue;
                }
                byte[] bytes;
                using(var input=Resources.Open("empty-card.gz"))using(var gzip=new GZipStream(input,CompressionMode.Decompress))
                using(var memory=new MemoryStream()){gzip.CopyTo(memory);bytes=memory.ToArray();}
                string hash;
                using(var sha=SHA256.Create())hash=BitConverter.ToString(sha.ComputeHash(bytes));
                if(bytes.Length!=8650752||hash!=Resources.Text("empty-card.sha256").Trim())throw new InvalidDataException("The new save file template is damaged. Please reinstall.");
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                string temp=path+".seed-"+Guid.NewGuid().ToString("N");
                try {
                    using(var file=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){file.Write(bytes,0,bytes.Length);file.Flush(true);}
                    try{File.Move(temp,path);}catch(IOException){if(!File.Exists(path))throw;}
                }finally{if(File.Exists(temp))File.Delete(temp);}
            }
        }
    }
    sealed class Command {
        internal string Exe, Args, Log, Root;
        internal readonly SortedDictionary<string,string> Env=new SortedDictionary<string,string>();
        // The picture's size at each step of the internal resolution: 640 dots across a step, and as many lines as its shape gives them.
        internal static string[] Resolutions(bool wide,bool sixteenTen=false) {
            if(wide&&sixteenTen)return Enumerable.Range(1,6).Select(n=>640*n+"x"+400*n).ToArray();
            var s=Enumerable.Range(1,6).Select(n=>640*n+"x"+(wide?360:480)*n).ToArray();if(wide)s[0]="720x480";return s;
        }
        // Degrees across the picture for each value of FIELD_OF_VIEW; a 4:3 picture sees fewer (host/quickmenu.cpp says the same).
        internal static readonly string[] SpeedSteps={"1","2","3","4","5","6","7","8","9","10"};
        internal static readonly string[] FieldSteps={"54","60","65","70","75","80"};
        internal static string[] FieldsOfView(bool wide,bool sixteenTen=false) {
            var degrees=wide?(sixteenTen?new[]{"49","55","60","64","69","74"}:FieldSteps):new[]{"42","47","51","56","60","64"};
            return degrees.Select((d,i)=>d+"°"+(i==0?" · Original":i==2?" · Recommended":"")).ToArray();
        }
        internal static string Quote(string s) { return "\""+s.Replace("\"","\\\"")+"\""; }
        internal static Command Build(string root,string game,Ini ini) {
            if(game!="xl" && game!="sw1" && game!="purgatory") throw new ArgumentException("Choose a valid game.");
            var c=new Command(); c.Root=Path.GetFullPath(root);
            bool p=game=="purgatory", sw=game=="sw1", wide=p || ini["ASPECT"]!="4:3";
            string dir=sw?"sw1":"xl", title=p?"Samurai Warriors: Purgatory Castle":(sw?"Samurai Warriors":"Samurai Warriors: Xtreme Legends");
            c.Exe="bin\\"+(p?"PurgatoryCastle":(sw?"SamuraiWarriors":"SamuraiWarriorsXL")+(wide?"":"-4x3"))+".exe";
            string program="data\\"+dir+"\\program-"+(p?"purgatory":wide?"16x9":"4x3");
            bool patched=!sw||wide||File.Exists(Path.Combine(c.Root,program+"\\SLUS_208.78"));
            c.Args=patched?Quote(program+"\\"+(sw?"SLUS_208.78":"SLUS_210.80")):"";
            if(sw&&patched) c.Args+=" --patches "+Quote(program+"\\patches.txt")+(wide?" --widescreen":"");
            if(c.Args.Length>0) c.Args+=" ";
            c.Args+="--disc "+Quote("discs\\"+(sw?"SW1.iso":"SW-XL.iso"))+" --game-dir "+Quote("data\\"+dir)+" --memcard "+Quote(p?CardSeed.Purgatory:CardSeed.Game);
            if(!sw) c.Args+=" --patches "+Quote(program+"\\patches.txt")+(wide?" --widescreen":"");
            c.Args+=ini["FULLSCREEN"]=="1"?" --fullscreen":" --window";
            c.Log="data\\"+(p?"purgatory":dir)+"\\last.log";
            c.Env["PS2_SURROUND"]=ini["SOUND"]=="5.1"?"1":"0";
            if(ini["ASPECT"]=="16:10")c.Env["PS2_ASPECT"]="16:10"; // the 16:9 program makes the narrower picture
            c.Env["PS2_FOV"]=FieldSteps.Contains(ini["FIELD_OF_VIEW"])?ini["FIELD_OF_VIEW"]:"54";
            c.Env["PS2_LOCK_ON"]=ini["LOCK_ON"]=="0"?"0":"1"; c.Env["PS2_WHISTLE"]="1";
            int speed;if(!Int32.TryParse(ini["CAMERA_SPEED"],out speed)||speed<1||speed>10)speed=5;
            c.Env["PS2_CAMERA_SPEED"]=speed.ToString();
            c.Env["PS2_CAMERA_INVERT_X"]=ini["CAMERA_INVERT_X"]=="1"?"1":"0";c.Env["PS2_CAMERA_INVERT_Y"]=ini["CAMERA_INVERT_Y"]=="1"?"1":"0";
            c.Env["PS2_CONFIG_INI"]=Path.Combine(c.Root,"config.ini"); // F1 writes the field of view back
            c.Env["PS2_AA"]=ini["ANTIALIASING"]=="0"?"0":"1";
            c.Env["PS2_ANISO"]=new[]{"4","8","16"}.Contains(ini["ANISOTROPIC"])?ini["ANISOTROPIC"]:"0";
            c.Env["PS2_PAD_XBOX"]=ini["BUTTONS"]=="xbox"?"1":"0";
            c.Env["PS2_FIRST_CONTROLLER_PLAYER"]=ini["FIRST_CONTROLLER_PLAYER"]=="2"?"2":"1";
            c.Env["PS2_KEYBOARD_PLAYER"]=new[]{"0","1","2"}.Contains(ini["KEYBOARD_PLAYER"])?ini["KEYBOARD_PLAYER"]:"1";
            int scale;if(!Int32.TryParse(ini["INTERNAL_RESOLUTION"],out scale)||scale<1||scale>6)scale=2;
            c.Env["PS2_SCALE"]=(ini["ANTIALIASING"]=="2"?Math.Max(4,scale):scale).ToString();
            c.Env["PS2_HUD_43"]=ini["HUD_4_3"]; c.Env["PS2_HUD_BG"]=ini["HUD_4_3"]=="0"?"0":"1";
            c.Env["PS2_DIRECT_PICTURE"]="1"; c.Env["PS2_WINDOW_TITLE"]=title; c.Env["PS2_TEX_PRELOAD"]="1";
            if(!sw) {
                c.Env["PS2_AUTO_IMPORT"]=p?"1":ini["AUTO_IMPORT"];
                c.Env["PS2_DISC2"]=Path.Combine(c.Root,"discs\\SW1.iso");
                // XL and Purgatory use different save files, but share the user's SW1 import.
                c.Env["PS2_IMPORT_CACHE"]=Path.Combine(c.Root,"saves\\import-sw1.dat");
                if(!p&&ini["AUTO_IMPORT"]=="0")c.Env["PS2_IMPORT_FORGET"]="1";
            }
            if(p) {
                c.Env["PS2_PURGATORY"]="1";
                c.Env["PS2_PURGATORY_POOL"]=Path.Combine(c.Root,"data\\purgatory\\tower.bin");
                c.Env["PS2_PURGATORY_RECORD"]=Path.Combine(c.Root,"data\\purgatory\\progress.txt");
            }
            string suffix=ini["BUTTONS"]=="xbox"?"_xbox":"_shapes", tex="";
            Action<string> choose=rel=>{if(File.Exists(Path.Combine(c.Root,rel)))tex=Path.Combine(c.Root,rel);};
            // Purgatory Castle's own signs, and the button symbols that versions up to 1.2 installed.
            choose("textures\\buttons"+suffix+"\\textures_index.tsv");
            if(p){choose("textures\\purgatory\\textures_index.tsv");choose("textures\\purgatory\\textures_index"+suffix+".tsv");}
            bool hd=ini["HD_TEXTURES"]=="1" && HdPack.Installed(c.Root);
            if(hd) {
                choose(HdPack.Index);
                choose("textures\\textures_index"+(p?"_purgatory":"")+suffix+".tsv");
            }
            // The HD interface is used with or without the HD textures.
            choose(HdPack.GuiFolder+"index"+suffix+(p?"_purgatory":"")+(hd?"_hd":"")+".tsv");
            // Empty variables are absent in cmd.exe too.
            if(tex.Length>0) c.Env["PS2_TEX_OVERRIDES"]=tex;
            return c;
        }
        internal string Describe() { return "EXE="+Exe+"\r\nARGS="+Args+"\r\nLOG="+Log+"\r\n"+String.Join("\r\n",Env.Select(kv=>kv.Key+"="+kv.Value))+"\r\n"; }
        internal ProcessStartInfo StartInfo() {
            var s=new ProcessStartInfo(Path.Combine(Root,Exe),Args);
            s.WorkingDirectory=Root;s.UseShellExecute=false;s.CreateNoWindow=true;s.RedirectStandardError=true;s.RedirectStandardOutput=true;
            foreach(string key in s.EnvironmentVariables.Keys.Cast<string>().Where(k=>k.StartsWith("PS2_",StringComparison.OrdinalIgnoreCase)).ToArray()) s.EnvironmentVariables.Remove(key);
            foreach(var pair in Env) s.EnvironmentVariables[pair.Key]=pair.Value;
            return s;
        }
    }
    sealed class Disc {
        internal string FileName, Game;
        internal long Length;
        internal static Stream OpenSource(string path) {
            var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite,2048,FileOptions.RandomAccess);
            if(!path.StartsWith(@"\\.\",StringComparison.Ordinal))return f;
            try {
                f.Position=16*2048;byte[] pvd=new byte[2048];int n=f.Read(pvd,0,pvd.Length);
                if(n!=2048||Encoding.ASCII.GetString(pvd,1,5)!="CD001")throw new InvalidDataException("This DVD is not a supported data disc.");
                return new SliceStream(f,0,BitConverter.ToUInt32(pvd,80)*2048L);
            }catch{f.Dispose();throw;}
        }
        internal static byte[] Read(Stream f,long at,int length) {
            if(at<0 || length<0 || at>f.Length-length) throw new InvalidDataException("This disc image is incomplete. Please create a complete ISO from your own disc.");
            f.Position=at;byte[] b=new byte[length];int n=0,k;
            while(n<length && (k=f.Read(b,n,length-n))>0)n+=k;
            if(n!=length)throw new EndOfStreamException("This disc image is incomplete.");return b;
        }
        internal static Disc Inspect(string path) {
            using(var f=OpenSource(path)) {
                byte[] pvd=null;
                for(int i=16;i<80;i++) {
                    byte[] b=Read(f,i*2048L,2048);
                    if(Encoding.ASCII.GetString(b,1,5)!="CD001" || b[6]!=1) throw new InvalidDataException("Not a supported ISO9660 disc image. Choose an uncompressed .iso file from your own disc.");
                    if(b[0]==1){pvd=b;break;} if(b[0]==255)break;
                }
                if(pvd==null)throw new InvalidDataException("The disc image has no ISO9660 volume.");
                long sectors=BitConverter.ToUInt32(pvd,80), block=BitConverter.ToUInt16(pvd,128);
                if(block!=2048 || sectors==0)throw new InvalidDataException("The disc image has an unsupported volume format.");
                long volume=sectors*block;
                if(volume>f.Length)throw new InvalidDataException("This disc image is incomplete ("+Size(f.Length)+" of "+Size(volume)+"). Please create a complete ISO from your own disc.");
                long dir=BitConverter.ToUInt32(pvd,158)*block; uint len=BitConverter.ToUInt32(pvd,166);
                if(len>16*1024*1024 || dir+len>volume)throw new InvalidDataException("The disc directory is damaged.");
                byte[] data=Read(f,dir,(int)len);
                for(int i=0;i<data.Length;) {
                    int r=data[i];
                    if(r==0){i=((i/2048)+1)*2048;continue;}
                    if(r<34 || i+r>data.Length || 33+data[i+32]>r) throw new InvalidDataException("The disc directory is damaged.");
                    string name=Encoding.ASCII.GetString(data,i+33,data[i+32]).Split(';')[0];
                    if(name.Equals("SYSTEM.CNF",StringComparison.OrdinalIgnoreCase)) {
                        long at=BitConverter.ToUInt32(data,i+2)*block; uint bytes=BitConverter.ToUInt32(data,i+10);
                        if(bytes>65536 || at+bytes>volume)throw new InvalidDataException("SYSTEM.CNF is damaged.");
                        string cnf=Encoding.ASCII.GetString(Read(f,at,(int)bytes));
                        var serial=Regex.Match(cnf,@"(?:SLUS|SLES|SLPS|SLPM|SCUS|SCES|SCAJ|SCCS)[_ -]?\d{3}[. -]?\d{2}",RegexOptions.IgnoreCase);
                        string id=serial.Value.ToUpperInvariant().Replace("-","").Replace(" ","");
                        string game=id=="SLUS_210.80"?"xl":id=="SLUS_208.78"?"sw1":null;
                        if(game==null)throw new InvalidDataException(id.StartsWith("SLUS") || id.StartsWith("SCUS") || !serial.Success?
                            "This is a different game. Choose Samurai Warriors: Xtreme Legends (USA) or Samurai Warriors (USA).":
                            "This is a different region. Only the USA discs SLUS_210.80 and SLUS_208.78 are supported.");
                        return new Disc{FileName=Path.GetFullPath(path),Game=game,Length=f.Length};
                    }
                    i+=r;
                }
                throw new InvalidDataException("This is not a supported game disc: SYSTEM.CNF was not found.");
            }
        }
        internal static string Size(long n) { return (n/1073741824.0).ToString("0.0")+" GB"; }
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CreateHardLink(string name,string existing,IntPtr reserved);
        // A second name for the same file, or a copy where the drive has no such thing.
        internal static void Link(string from,string to){if(!CreateHardLink(to,from,IntPtr.Zero))File.Copy(from,to);}
        internal void Place(string root,CancellationToken cancel,Action<double,string> progress,bool forceCopy=false) {
            string dest=Path.Combine(root,"discs\\"+(Game=="xl"?"SW-XL.iso":"SW1.iso"));
            if(String.Equals(dest,FileName,StringComparison.OrdinalIgnoreCase))return;
            SafePath.Check(root,dest);Directory.CreateDirectory(Path.GetDirectoryName(dest));
            string tmp=dest+".import-"+Guid.NewGuid().ToString("N");
            try {
                cancel.ThrowIfCancellationRequested();
                if(forceCopy || !CreateHardLink(tmp,FileName,IntPtr.Zero)) {
                    using(var input=OpenSource(FileName)) using(var output=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                        byte[] b=new byte[1024*1024];int n;long done=0;
                        while((n=input.Read(b,0,b.Length))>0) {cancel.ThrowIfCancellationRequested();output.Write(b,0,n);done+=n;progress((double)done/Length,"Copying "+Path.GetFileName(dest));}
                        output.Flush(true);
                    }
                }
                cancel.ThrowIfCancellationRequested();
                Disc check=Inspect(tmp); if(check.Game!=Game || check.Length!=Length)throw new IOException("The copied disc could not be verified.");
                if(File.Exists(dest))File.Replace(tmp,dest,null);else File.Move(tmp,dest);
                progress(1,"Disc ready");
            } finally {if(File.Exists(tmp))File.Delete(tmp);}
        }
        internal static IEnumerable<string> SearchFolders(string setupFolder) {
            var folders=new HashSet<string>(StringComparer.OrdinalIgnoreCase) {setupFolder,
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Downloads"),
                Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),
                Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments)};
            foreach(var d in DriveInfo.GetDrives())if(d.DriveType==DriveType.CDRom && d.IsReady)folders.Add(d.RootDirectory.FullName);
            return folders.Where(Directory.Exists);
        }
    }
    static class SafePath {
        internal static string Under(string root,string relative) {
            if(String.IsNullOrWhiteSpace(relative) || relative.IndexOf(':')>=0 || Path.IsPathRooted(relative) || relative.Split('\\','/').Any(s=>s==".." || s.EndsWith(".") || s.EndsWith(" ") || s.IndexOfAny(Path.GetInvalidFileNameChars())>=0 || Regex.IsMatch(s,@"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)",RegexOptions.IgnoreCase)))throw new InvalidDataException("Unsafe package path: "+relative);
            string dest=Path.GetFullPath(Path.Combine(root,relative.Replace('/', '\\')));
            Check(root,dest);return dest;
        }
        internal static void Check(string root,string dest) {
            root=Path.GetFullPath(root).TrimEnd('\\')+"\\";
            if(!Path.GetFullPath(dest).StartsWith(root,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("A file points outside the installation folder.");
            string p=Path.GetFullPath(dest);
            while(p!=null) {
                if((Directory.Exists(p)||File.Exists(p)) && (File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new IOException("A linked folder cannot be used for installation: "+p);
                p=Path.GetDirectoryName(p);
            }
        }
    }
}
