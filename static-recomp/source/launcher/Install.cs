using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using Microsoft.Win32;

namespace Samurai {
    // ZipArchive sees only the appended ZIP, not the executable prefix.
    sealed class SliceStream : Stream {
        readonly Stream source; readonly long start,length; long position;
        internal SliceStream(Stream source,long start,long length){this.source=source;this.start=start;this.length=length;}
        public override bool CanRead{get{return true;}} public override bool CanSeek{get{return true;}} public override bool CanWrite{get{return false;}}
        public override long Length{get{return length;}} public override long Position{get{return position;}set{Seek(value,SeekOrigin.Begin);}}
        public override int Read(byte[] b,int o,int n){source.Position=start+position;int count=source.Read(b,o,(int)Math.Min(n,length-position));position+=count;return count;}
        public override long Seek(long n,SeekOrigin origin){long p=(origin==SeekOrigin.Begin?0:origin==SeekOrigin.Current?position:length)+n;if(p<0 || p>length)throw new IOException("Invalid package offset.");return position=p;}
        public override void Flush(){} public override void SetLength(long n){throw new NotSupportedException();} public override void Write(byte[] b,int o,int n){throw new NotSupportedException();}
        protected override void Dispose(bool disposing){if(disposing)source.Dispose();base.Dispose(disposing);}
    }
    sealed class Package {
        internal string FileName; internal long Offset,Length,Expanded;
        internal static Package Find(string exe) {
            using(var f=File.OpenRead(exe)) {
                if(f.Length<24)return null;byte[] b=Disc.Read(f,f.Length-24,24);
                if(Encoding.ASCII.GetString(b,0,8)!="SWXLPACK") {
                    string data=Path.Combine(Path.GetDirectoryName(exe),"Samurai Warriors.data");
                    if(!Path.GetFileName(exe).Replace('.',' ').StartsWith("Samurai Warriors Setup",StringComparison.OrdinalIgnoreCase))return null; // GitHub writes dots, browsers add (1)
                    if(!File.Exists(data))data=Path.Combine(Path.GetDirectoryName(exe),"Samurai.Warriors.data"); // the name after a GitHub download
                    if(!File.Exists(data))throw new FileNotFoundException("Keep Samurai Warriors Setup.exe and Samurai Warriors.data in the same folder, then open Setup again.");
                    var split=new Package{FileName=data,Offset=0,Length=new FileInfo(data).Length};
                    using(var z=split.Open())foreach(var e in z.Entries)split.Expanded=checked(split.Expanded+e.Length);
                    return split;
                }
                long offset=BitConverter.ToInt64(b,8),length=BitConverter.ToInt64(b,16);
                if(offset<0 || length<=0 || offset>f.Length-24 || length!=f.Length-24-offset)throw new InvalidDataException("The setup file is incomplete. Please copy it again.");
                var p=new Package{FileName=exe,Offset=offset,Length=length};
                using(var z=p.Open())foreach(var e in z.Entries) p.Expanded=checked(p.Expanded+e.Length);
                return p;
            }
        }
        internal ZipArchive Open(){return new ZipArchive(new SliceStream(File.OpenRead(FileName),Offset,Length),ZipArchiveMode.Read);}
    }
    sealed class Install {
        internal readonly List<string> Warnings=new List<string>();
        internal string Root, SystemRoot, Shortcut; // Shortcut: its name on the desktop, null if it could not be made
        internal Package Package;
        internal const string Manifest="installed-files.tsv";
        [DllImport("kernel32.dll")] static extern bool IsProcessorFeaturePresent(uint feature);
        internal static string Requirements() {
            if(!Environment.Is64BitOperatingSystem)return "This game needs 64-bit Windows 10 or Windows 11.";
            if(!IsProcessorFeaturePresent(40))return "Your processor does not support AVX2, which this version of the game needs.";
            return null;
        }
        internal long Required(IEnumerable<Disc> discs) {
            // Replacements move within one volume. Existing files need no duplicate backup copy.
            string volume=Path.GetPathRoot(Path.GetFullPath(Root));
            bool ntfs=new DriveInfo(volume).DriveFormat.Equals("NTFS",StringComparison.OrdinalIgnoreCase);
            long copies=discs.Where(d=>!File.Exists(Path.Combine(Root,"discs\\"+(d.Game=="xl"?"SW-XL.iso":"SW1.iso")))&&
                !File.Exists(Path.Combine(Root,"discos\\"+(d.Game=="xl"?"SW-XL.iso":"SW1.iso")))&&
                !(ntfs&&String.Equals(Path.GetPathRoot(d.FileName),volume,StringComparison.OrdinalIgnoreCase))).Sum(d=>d.Length);
            long existing=0;
            foreach(string dir in new[]{"saves","memcard","data\\purgatory","datos","memcards-respaldo","memcard-backups"}) {
                string p=Path.Combine(Root,dir);
                if(Directory.Exists(p))foreach(string f in Directory.GetFiles(p,"*",SearchOption.AllDirectories)){SafePath.Check(Root,f);existing=checked(existing+new FileInfo(f).Length);}
            }
            // Saves may need room twice: the backup and the verified copy in the new place.
            return checked(Package.Expanded+copies+2*existing+Forge.WorkSpace);
        }
        internal static long Free(string path) { return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(path))).AvailableFreeSpace; }
        internal static bool Saved(string rel) {
            string s=rel.Replace('/','\\').ToLowerInvariant();
            if(LiveHeaders(s))return false;
            return s.StartsWith("saves\\") || s.StartsWith("discs\\") || s.StartsWith("save-backups\\")
                || s=="config.ini" || s.StartsWith("data\\purgatory\\")&&(s.EndsWith("\\progress.txt")||s.EndsWith("\\keys.ini")||s.EndsWith(".sav")||s.EndsWith(".ps2")||s.EndsWith(".dat"))
                || s.EndsWith("\\entries.txt") || s.Contains("\\overlays\\") || s.Contains("\\ee-live\\") || s.Contains("\\vu0\\") || s.Contains("\\vu1\\") || s.Contains("\\vu0-live\\") || s.Contains("\\vu1-live\\");
        }
        // Headers the game writes again by itself whenever it needs them.
        static bool LiveHeaders(string rel) { return Regex.IsMatch(rel,@"-live\\include\\",RegexOptions.IgnoreCase); }
        internal static bool Existing(string root) {
            return Directory.Exists(Path.Combine(root,"bin"))&&(Directory.Exists(Path.Combine(root,"saves"))||Directory.Exists(Path.Combine(root,"memcard"))||File.Exists(Path.Combine(root,Manifest)));
        }
        internal static bool Busy(string root) {
            string path=Path.GetFullPath(root).TrimEnd('\\')+"\\";
            foreach(var p in Process.GetProcesses())try{
                using(p) {string file=p.MainModule.FileName;if(file.StartsWith(path+"bin\\",StringComparison.OrdinalIgnoreCase))return true;}
            }catch(System.ComponentModel.Win32Exception){}catch(InvalidOperationException){}
            return false;
        }
        bool committed;
        // Everything is prepared in .setup-work first. Until Commit writes "complete", any failure restores the folder.
        void Transaction(Action<string,string> prepare) {
            Root=Path.GetFullPath(Root).TrimEnd('\\');
            if(Path.GetPathRoot(Root).TrimEnd('\\').Equals(Root,StringComparison.OrdinalIgnoreCase))throw new IOException("Please choose a folder, not the root of a drive.");
            SafePath.Check(Root,Path.Combine(Root,"check"));
            if(Busy(Root))throw new IOException("Please close the game first.");
            bool created=!Directory.Exists(Root);
            Directory.CreateDirectory(Root);
            retire.Clear();moves.Clear();force.Clear();migrated.Clear();committed=false;
            string setupLock=Path.Combine(Root,".setup.lock");
            try {
                using(new FileStream(setupLock,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) {
                    Recover();
                    string work=Path.Combine(Root,".setup-work"),stage=Path.Combine(work,"stage");
                    Directory.CreateDirectory(stage);
                    try{prepare(work,stage);}finally{if(!committed)Recover();else try{DeleteWork();}catch(IOException){}catch(UnauthorizedAccessException){}}
                }
            } finally {
                try{File.Delete(setupLock);if(created&&!committed)RemoveEmpty(Root);}catch(IOException){}
            }
        }
        void Commit(string work,string stage,CancellationToken cancel,Action<double,string> progress,double from,int failAfter) {
            var files=Directory.GetFiles(stage,"*",SearchOption.AllDirectories).Where(f=>{
                string rel=f.Substring(stage.Length+1);
                return !(File.Exists(SafePath.Under(Root,rel))&&Saved(rel)&&rel!="config.ini"&&!force.Contains(rel));
            }).ToArray();
            // Declare the entire commit durably once. Recovery distinguishes not-yet-moved
            // files by their stage/rollback presence, so per-file fsync is unnecessary.
            Atomic.Text(Path.Combine(work,"journal"),String.Join("\r\n",files.Select(f=>{
                string rel=f.Substring(stage.Length+1);
                return (File.Exists(SafePath.Under(Root,rel))?"R":"N")+"\t"+rel;
            }).Concat(moves.Select(m=>"D\t"+m[0]+"\t"+m[1])))+"\r\n");
            int count=0,total=Math.Max(1,files.Length+moves.Count);
            Action step=()=>{
                progress(from+(.98-from)*(++count)/total,"Finishing installation");
                if(failAfter>0&&count>=failAfter)throw new IOException("Simulated interrupted update.");
            };
            foreach(string f in files) {
                cancel.ThrowIfCancellationRequested();
                Replace(f,f.Substring(stage.Length+1));step();
            }
            foreach(var m in moves) {
                cancel.ThrowIfCancellationRequested();
                string dest=SafePath.Under(Root,m[1]);Directory.CreateDirectory(Path.GetDirectoryName(dest));
                File.Move(SafePath.Under(Root,m[0]),dest);step();
            }
            MoveDiscs();
            cancel.ThrowIfCancellationRequested();
            // Mark completion before retiring old sources. Recovery never rolls back a complete install; it finishes retiring.
            Atomic.Text(Path.Combine(work,"retire"),String.Join("\r\n",retire.Select(r=>String.Join("\t",r)))+"\r\n");
            Atomic.Text(Path.Combine(work,"complete"),"ok");
            committed=true;
            Retire(work);
        }
        const string Kit="kit\\";
        static string Unpacked(string forge,string stage,string rel){return SafePath.Under(rel.StartsWith(Kit,StringComparison.OrdinalIgnoreCase)?forge:stage,rel);}
        internal void Run(List<Disc> discs,CancellationToken cancel,Action<double,string> progress,int failAfter) {
            string req=Requirements();if(req!=null)throw new InvalidOperationException(req);
            Transaction((work,stage)=>{
                if(Free(Root)<Required(discs))throw new IOException("There is not enough free space. Choose a different drive or free some space.");
                var package=new HashSet<string>(StringComparer.OrdinalIgnoreCase);string forge=Path.Combine(work,"forge");
                var sources=new Dictionary<string,string>();
                foreach(string game in new[]{"sw1","xl"}) {
                    var given=discs.FirstOrDefault(d=>d.Game==game);string name=game=="xl"?"SW-XL.iso":"SW1.iso";
                    string file=given!=null?given.FileName:new[]{"discs\\","discos\\"}.Select(d=>Path.Combine(Root,d+name)).FirstOrDefault(File.Exists);
                    if(file==null)throw new FileNotFoundException("Choose your "+(game=="xl"?"Samurai Warriors: Xtreme Legends":"Samurai Warriors")+" disc image to continue.");
                    sources[game]=file;
                }
                using(var z=Package.Open()) {
                    long done=0;
                    foreach(var e in z.Entries) {
                        cancel.ThrowIfCancellationRequested();
                        string rel=e.FullName.Replace('/','\\');
                        if(rel.EndsWith("\\")) {SafePath.Under(stage,rel.TrimEnd('\\'));continue;}
                        string dest=Unpacked(forge,stage,rel);
                        if(!package.Add(rel) || HdPack.Owns(rel) || rel==Manifest || new[]{".setup","discs\\","saves\\","memcard\\"}.Any(s=>rel.StartsWith(s,StringComparison.OrdinalIgnoreCase)))throw new InvalidDataException("The package contains an unexpected file.");
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        using(var input=e.Open())using(var output=File.Create(dest)) {
                            byte[] b=new byte[1024*1024];int n;long written=0;
                            while((n=input.Read(b,0,b.Length))>0){cancel.ThrowIfCancellationRequested();output.Write(b,0,n);written+=n;done+=n;progress(.06*done/Math.Max(1,Package.Expanded),"Preparing files");}
                            if(written!=e.Length)throw new InvalidDataException("The package contains an incomplete file.");
                        }
                    }
                }
                string checks=Path.Combine(stage,Checksums);
                if(!File.Exists(checks))throw new InvalidDataException("The package file checksums are missing.");
                var hashes=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
                foreach(string line in File.ReadAllLines(checks)) {
                    cancel.ThrowIfCancellationRequested();
                    string[] a=line.Split('\t');if(a.Length!=2)throw new InvalidDataException("The package checksum list is damaged.");
                    string file=Unpacked(forge,stage,a[0].Replace('/','\\'));
                    if(!File.Exists(file)||Atomic.Hash(file)!=a[1])throw new InvalidDataException("A package file is damaged: "+a[0]+". Please copy Setup again.");
                    hashes[a[0].Replace('/','\\')]=a[1];
                }
                File.Delete(checks);package.Remove(Checksums);
                if(package.Any(rel=>!hashes.ContainsKey(rel)))throw new InvalidDataException("The package checksum list is incomplete.");
                // What only serves to build stays out of the installation; what is built joins it.
                foreach(string rel in package.Where(k=>k.StartsWith(Kit,StringComparison.OrdinalIgnoreCase)).ToArray()){package.Remove(rel);hashes.Remove(rel);}
                string hd=new[]{"textures","texturas"}.Select(d=>Path.Combine(Root,d)).FirstOrDefault(d=>File.Exists(Path.Combine(d,"textures_index.tsv")));
                new Forge(forge,stage,sources,hd,cancel,(p,s)=>progress(.06+.86*p,s)).Run();
                foreach(string file in Directory.GetFiles(stage,"*",SearchOption.AllDirectories)) {
                    string rel=file.Substring(stage.Length+1);if(package.Add(rel))hashes[rel]=Atomic.Hash(file);
                }
                // New config keys are merged without overwriting existing preferences.
                string oldConfig=Path.Combine(Root,"config.ini"),newConfig=Path.Combine(stage,"config.ini");
                if(File.Exists(oldConfig)) {
                    var ini=new Ini(oldConfig);
                    bool old=ini.Lines.Any(s=>Names.Map.Keys.Any(k=>s.TrimStart().StartsWith(k+"=",StringComparison.Ordinal)));
                    ini.Save(newConfig,old);
                }
                hashes["config.ini"]=Atomic.Hash(newConfig);
                progress(.92,"Keeping your saved games safe");
                BackupSaves();
                StageMigration(stage,package,cancel);
                CardSeed.Ensure(stage,Root);
                foreach(var d in discs) {
                    string existing=Path.Combine(Root,"discs\\"+(d.Game=="xl"?"SW-XL.iso":"SW1.iso"));
                    string legacy=Path.Combine(Root,"discos\\"+(d.Game=="xl"?"SW-XL.iso":"SW1.iso"));
                    if(!File.Exists(existing) && !File.Exists(legacy)) d.Place(stage,cancel,(p,s)=>progress(.92+.05*p,s));
                }
                // Only package-owned files enter the uninstall manifest; generated files stay user-owned.
                var manifest=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
                foreach(string rel in package)
                    if(!Saved(rel)||rel=="config.ini"||!File.Exists(SafePath.Under(Root,rel))&&!migrated.Contains(rel))manifest[rel]=hashes[rel];
                KeepHdTextures(stage,manifest);
                foreach(var pair in ReadManifest(Root)) {
                    if(manifest.ContainsKey(pair.Key))continue;
                    if(package.Contains(pair.Key)||HdPack.Keeps(pair.Key)||Saved(pair.Key))manifest[pair.Key]=pair.Value;
                    else retire.Add(new[]{pair.Key,"",pair.Value}); // from an earlier version, no longer used
                }
                WriteManifest(stage,manifest);
                Commit(work,stage,cancel,progress,.97,failAfter);
                Shortcut=SystemEntries.Create(Root,SystemRoot);
                progress(1,"Ready to play");
            });
        }
        // Adds the player's HD texture pack to an installation, or replaces an older one, all or nothing.
        internal void AddPack(HdPack pack,CancellationToken cancel,Action<double,string> progress,int failAfter=0) {
            if(pack.Gui){AddGui(pack,cancel,progress,failAfter);return;}
            AddHd(pack.Expanded,stage=>{pack.Extract(stage,cancel,(p,s)=>progress(.88*p,s));return pack.Files.ToDictionary(f=>f.Key,f=>f.Value.Value,StringComparer.OrdinalIgnoreCase);},cancel,progress,failAfter);
        }
        // Our letters and button symbols. The pictures with the symbols are made here, on those of the player's own disc.
        void AddGui(HdPack pack,CancellationToken cancel,Action<double,string> progress,int failAfter) {
            string disc=Path.Combine(Root,"discs\\SW-XL.iso");
            if(!Existing(Path.GetFullPath(Root)))throw new IOException("Install Samurai Warriors before adding the HD interface.");
            if(!File.Exists(disc))throw new IOException("Add your Samurai Warriors: Xtreme Legends disc first: the button symbols are drawn on its pictures.");
            Transaction((work,stage)=>{
                long size=pack.Expanded+256L*1024*1024;if(Free(Root)<size)throw new IOException("The HD interface needs "+Disc.Size(size)+" of free space.");
                pack.Extract(stage,cancel,(p,s)=>progress(.2*p,s));
                var manifest=ReadManifest(Root);foreach(var f in pack.Files)manifest[f.Key]=f.Value.Value;
                Symbols(stage,disc,Path.Combine(stage,HdPack.GuiFolder),Path.Combine(Root,"textures"),manifest,cancel,progress,.2);
                foreach(string rel in HdPack.BuildGui(stage,stage,Root))manifest[rel]=Atomic.Hash(Path.Combine(stage,rel));
                WriteManifest(stage,manifest);
                Commit(work,stage,cancel,progress,.9,failAfter);
                progress(1,"HD interface ready");
            });
        }
        static void Symbols(string stage,string disc,string icons,string hd,Dictionary<string,string> manifest,CancellationToken cancel,Action<double,string> progress,double at) {
            progress(at,"Adding the button symbols");string textures=Path.Combine(stage,"textures");
            string gui=Path.Combine(stage,HdPack.GuiFolder);Directory.CreateDirectory(gui);
            using(var xl=Disc.OpenSource(disc)){Artwork.Buttons(xl,icons,textures,hd,cancel);Artwork.Lettering(xl,icons,gui,cancel);}
            string first=Path.Combine(Path.GetDirectoryName(disc),"SW1.iso");double shown=at;
            Artwork.Label(name=>name=="xl"?Disc.OpenSource(disc):File.Exists(first)?Disc.OpenSource(first):null,icons,gui,cancel,p=>{lock(manifest)if(p>=shown+.05||p>=1){shown=p;progress(at+(.88-at)*p,"Drawing the words of the menus");}});
            foreach(var r in Artwork.Labels(icons)){string file=Path.Combine(gui,r[5]);if(File.Exists(file))manifest[file.Substring(stage.Length+1)]=Atomic.Hash(file);}
            foreach(var k in Artwork.WordKeys){string file=Path.Combine(gui,k[0]+".png");if(File.Exists(file))manifest[file.Substring(stage.Length+1)]=Atomic.Hash(file);}
            foreach(string set in Artwork.Sets)foreach(string file in Directory.GetFiles(Path.Combine(textures,"buttons_"+set),"*.png"))manifest[file.Substring(stage.Length+1)]=Atomic.Hash(file);
        }
        // The same with the textures HdMaker left ready.
        internal void AddMade(CancellationToken cancel,Action<double,string> progress,int failAfter=0) {
            AddHd(0,stage=>{
                var files=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);string[] made=Directory.GetFiles(HdMaker.Folder(Root));Directory.CreateDirectory(Path.Combine(stage,"textures"));
                foreach(string f in made) {
                    cancel.ThrowIfCancellationRequested();string rel="textures\\"+Path.GetFileName(f);if(!HdPack.Owns(rel))continue;
                    Disc.Link(f,Path.Combine(stage,rel));files[rel]=Atomic.Hash(f);progress(.88*files.Count/made.Length,"Adding HD textures");
                }
                return files;
            },cancel,progress,failAfter);
            try{HdMaker.Clean(Root);}catch(IOException){}catch(UnauthorizedAccessException){}
        }
        void AddHd(long size,Func<string,Dictionary<string,string>> fill,CancellationToken cancel,Action<double,string> progress,int failAfter) {
            if(!Existing(Path.GetFullPath(Root)))throw new IOException("Install Samurai Warriors before adding the HD textures.");
            Transaction((work,stage)=>{
                size+=256L*1024*1024;if(Free(Root)<size)throw new IOException("The HD textures need "+Disc.Size(size)+" of free space.");
                bool first=!HdPack.Installed(Root);
                var files=fill(stage);
                var manifest=ReadManifest(Root);
                // the button symbols are drawn again, now on the HD pictures
                string disc=Path.Combine(Root,"discs\\SW-XL.iso");bool gui=HdPack.GuiInstalled(Root);
                if(gui&&File.Exists(disc))Symbols(stage,disc,Path.Combine(Root,HdPack.GuiFolder),Path.Combine(stage,"textures"),manifest,cancel,progress,.88);
                foreach(string rel in manifest.Keys.Where(k=>HdPack.Owns(k)&&!files.ContainsKey(k)).ToArray()) {
                    retire.Add(new[]{rel,"",manifest[rel]});manifest.Remove(rel);
                }
                foreach(var f in files)manifest[f.Key]=f.Value;
                foreach(string rel in HdPack.BuildIndexes(Path.Combine(stage,HdPack.Index),stage,Root))manifest[rel]=Atomic.Hash(Path.Combine(stage,rel));
                if(gui)foreach(string rel in HdPack.BuildGui(stage,stage,Root))manifest[rel]=Atomic.Hash(Path.Combine(stage,rel));
                string config=Path.Combine(Root,"config.ini"),staged=Path.Combine(stage,"config.ini");
                if(first&&File.Exists(config)) {
                    var ini=new Ini(config);ini["HD_TEXTURES"]="1";ini.Save(staged,false);
                    string known;if(manifest.TryGetValue("config.ini",out known)&&known==Atomic.Hash(config))manifest["config.ini"]=Atomic.Hash(staged);
                }
                WriteManifest(stage,manifest);
                Commit(work,stage,cancel,progress,.9,failAfter);
                progress(1,"HD textures ready");
            });
        }
        static Dictionary<string,string> ReadManifest(string root) {
            var result=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
            string file=Path.Combine(root,Manifest);
            if(File.Exists(file))foreach(string line in File.ReadAllLines(file)){string[] a=line.Split('\t');if(a.Length==2)result[a[0].Replace('/','\\')]=a[1];}
            return result;
        }
        static void WriteManifest(string stage,Dictionary<string,string> manifest) {
            Atomic.Text(Path.Combine(stage,Manifest),String.Join("\r\n",manifest.OrderBy(kv=>kv.Key,StringComparer.Ordinal).Select(kv=>kv.Key+"\t"+kv.Value))+"\r\n");
        }
        // HD textures from an earlier version stay; only the lists that mention buttons and signs are written again.
        void KeepHdTextures(string stage,Dictionary<string,string> manifest) {
            foreach(var m in moves)manifest[m[1]]=Atomic.Hash(SafePath.Under(Root,m[0]));
            Func<string,string> now=rel=>{
                var move=moves.FirstOrDefault(m=>m[1].Equals(rel,StringComparison.OrdinalIgnoreCase));
                string file=Path.Combine(Root,move==null?rel:move[0]);return File.Exists(file)?file:null;
            };
            string index=now(HdPack.Index);if(index==null)return;
            try {
                foreach(string rel in HdPack.BuildIndexes(index,stage,stage,Root))manifest[rel]=Atomic.Hash(Path.Combine(stage,rel));
            }catch(InvalidDataException){Warnings.Add("The HD texture list could not be read. Create the HD textures again in Add Discs.");return;}
            string signs=Path.Combine(stage,"textures\\purgatory\\textures_check.tsv"),check=Path.Combine(stage,HdPack.Check);
            if(now(HdPack.Check)==null&&File.Exists(signs)){File.Copy(signs,check);manifest[HdPack.Check]=Atomic.Hash(check);}
        }
        void Journal(string record) {
            byte[] bytes=new UTF8Encoding(false).GetBytes(record+"\r\n");
            using(var f=new FileStream(Path.Combine(Root,".setup-work\\journal"),FileMode.Append,FileAccess.Write,FileShare.Read)) {
                f.Write(bytes,0,bytes.Length);f.Flush(true);
            }
        }
        void Replace(string source,string rel) {
            string dest=SafePath.Under(Root,rel),backup=SafePath.Under(Path.Combine(Root,".setup-work\\rollback"),rel);
            Directory.CreateDirectory(Path.GetDirectoryName(dest));
            bool exists=File.Exists(dest);
            if(exists){Directory.CreateDirectory(Path.GetDirectoryName(backup));File.Move(dest,backup);}
            File.Move(source,dest);
        }
        void MoveDiscs() {
            string old=Path.Combine(Root,"discos"),dest=Path.Combine(Root,"discs");
            if(!Directory.Exists(old))return;
            if(!Directory.Exists(dest)){
                Journal("D\tdiscos\tdiscs");
                Directory.Move(old,dest);return;
            }
            foreach(string f in Directory.GetFiles(old)) {
                string name=Path.GetFileName(f);
                if(name!="SW1.iso" && name!="SW-XL.iso"){Warnings.Add("Unrecognized file kept: discos\\"+name);continue;}
                string target=Path.Combine(dest,name);
                if(File.Exists(target)) {Warnings.Add("Old disc image kept: discos\\"+name);continue;}
                Journal("D\tdiscos\\"+name+"\tdiscs\\"+name);File.Move(f,target);
            }
        }
        void BackupSaves() {
            string backup=Path.Combine(Root,"save-backups\\"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+"-"+Guid.NewGuid().ToString("N").Substring(0,6));
            foreach(string dir in new[]{"saves","memcard","datos\\purgatory","data\\purgatory"}) {
                string from=Path.Combine(Root,dir);if(!Directory.Exists(from))continue;
                foreach(string f in Directory.GetFiles(from,"*",SearchOption.AllDirectories)) {
                    string sub=f.Substring(from.Length+1);
                    // Recordings, logs and the game's own older copies are kept in place, not duplicated on every update.
                    if(Regex.IsMatch(sub,@"^(states|logs|[^\\]+\.backups)\\|\.(log|lock)$",RegexOptions.IgnoreCase))continue;
                    if(dir.EndsWith("purgatory") && f.EndsWith(".bin",StringComparison.OrdinalIgnoreCase))continue;
                    string rel=Names.PathName(dir+"\\"+sub),dest=SafePath.Under(backup,rel);
                    if(File.Exists(dest))dest=SafePath.Under(backup,"earlier\\"+rel);
                    SafePath.Check(Root,f);Directory.CreateDirectory(Path.GetDirectoryName(dest));File.Copy(f,dest);
                    if(Atomic.Hash(f)!=Atomic.Hash(dest))throw new IOException("Your saved games could not be backed up. Nothing was changed.");
                }
            }
        }
        const string Checksums="package-sha256.tsv";
        readonly HashSet<string> migrated=new HashSet<string>(StringComparer.OrdinalIgnoreCase),force=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        // moves: old, new. retire: old, new (empty when replaced by the package), SHA-256 or * for files the package replaces.
        readonly List<string[]> moves=new List<string[]>(),retire=new List<string[]>();
        void StageCopy(string stage,string oldRel,CancellationToken cancel) {
            cancel.ThrowIfCancellationRequested();
            string file=SafePath.Under(Root,oldRel),rel=Names.PathName(oldRel),dest=SafePath.Under(Root,rel),staged=SafePath.Under(stage,rel),hash=Atomic.Hash(file);
            bool exists=File.Exists(dest),same=exists&&Atomic.Hash(dest)==hash;
            // An untouched empty save file never hides real progress.
            bool empty=exists&&!same&&(rel==CardSeed.Game||rel==CardSeed.Purgatory)&&CardSeed.Blank(dest);
            if(exists&&!same&&!empty||migrated.Contains(rel)&&File.Exists(staged)&&Atomic.Hash(staged)!=hash) {
                Warnings.Add("Two different versions were kept: "+oldRel+" and "+rel);return;
            }
            if(!same) {
                Directory.CreateDirectory(Path.GetDirectoryName(staged));File.Copy(file,staged,true);
                if(Atomic.Hash(staged)!=hash)throw new IOException("A saved file could not be verified: "+oldRel+". Nothing was changed.");
                if(empty)force.Add(rel);
            }
            migrated.Add(rel);retire.Add(new[]{oldRel,rel,hash});
        }
        IEnumerable<string> Old(string dir) {
            string from=Path.Combine(Root,dir);if(!Directory.Exists(from))return new string[0];
            return Directory.GetFiles(from,"*",SearchOption.AllDirectories).Select(f=>{SafePath.Check(Root,f);return f.Substring(Root.Length+1);});
        }
        void StageMigration(string stage,HashSet<string> package,CancellationToken cancel) {
            foreach(string dir in new[]{"memcard","memcard-backups","memcards-respaldo"})foreach(string rel in Old(dir))StageCopy(stage,rel,cancel);
            if(File.Exists(Path.Combine(Root,"data\\purgatory\\card.ps2")))StageCopy(stage,"data\\purgatory\\card.ps2",cancel);
            foreach(string rel in Old("data\\purgatory\\card.backups"))StageCopy(stage,rel,cancel);
            foreach(string rel in Old("data").Where(LiveHeaders))retire.Add(new[]{rel,"","*"});
            foreach(string oldRel in Old("datos")) {
                string rel=Names.PathName(oldRel);
                bool purgatory=rel.StartsWith("data\\purgatory\\",StringComparison.OrdinalIgnoreCase);
                if(LiveHeaders(rel)||rel=="data\\purgatory\\pool.bin"||package.Contains(rel)&&!Saved(rel))retire.Add(new[]{oldRel,"","*"});
                else if(purgatory||Saved(rel)||rel.EndsWith("\\last.log"))StageCopy(stage,oldRel,cancel);
                else Warnings.Add("Unrecognized file kept: "+oldRel);
            }
            foreach(string oldRel in Old("texturas")) {
                string sub=oldRel.Substring(9),rel="textures\\"+sub;
                if(HdPack.Owns(rel)) {
                    string dest=SafePath.Under(Root,rel);
                    if(!File.Exists(dest))moves.Add(new[]{oldRel,rel});
                    else if(Atomic.Hash(dest)==Atomic.Hash(SafePath.Under(Root,oldRel)))retire.Add(new[]{oldRel,rel,Atomic.Hash(dest)});
                    else Warnings.Add("Two different versions were kept: "+oldRel+" and "+rel);
                }
                else if(Regex.IsMatch(sub,@"^(botones_(xbox|ps5)\\([0-9a-f]{16}\.png|textures_(index|check)\.tsv)|textures_index_\w+\.tsv|purgatory_[0-9a-f]{16}\.png)$"))retire.Add(new[]{oldRel,"","*"});
                else Warnings.Add("Unrecognized file kept: "+oldRel);
            }
            // Starters and notes of the first version, recognized by name and contents.
            foreach(string name in new[]{"Jugar-XL.bat","Jugar-SW1.bat","Jugar-Purgatory.bat","LEEME.txt"}) {
                string file=Path.Combine(Root,name);if(!File.Exists(file))continue;
                if(File.ReadAllText(file).Contains(name.EndsWith(".bat")?"PS2_WINDOW_TITLE":"Samurai Warriors"))retire.Add(new[]{name,"",Atomic.Hash(file)});
                else Warnings.Add("Unrecognized file kept: "+name);
            }
        }
        // Runs after the installation is complete, and again on the next start of Setup if it was interrupted.
        void Retire(string work) {
            string list=Path.Combine(work,"retire");
            if(File.Exists(list))foreach(string line in File.ReadAllLines(list)) {
                string[] a=line.Split('\t');if(a.Length!=3)continue;
                try {
                    string old=SafePath.Under(Root,a[0]);
                    if(!File.Exists(old)||a[1].Length>0&&!File.Exists(SafePath.Under(Root,a[1])))continue;
                    if(a[2]=="*"||Atomic.Hash(old)==a[2]){File.SetAttributes(old,FileAttributes.Normal);File.Delete(old);}
                    else Warnings.Add("Changed old file kept: "+a[0]);
                }catch(IOException){Warnings.Add("Old file in use, kept: "+a[0]);}catch(UnauthorizedAccessException){Warnings.Add("Old file kept: "+a[0]);}
            }
            foreach(string dir in new[]{"datos","texturas","discos","memcards-respaldo","memcard","memcard-backups"}) {
                string p=Path.Combine(Root,dir);
                if(Directory.Exists(p)){
                    RemoveEmpty(p);
                    if(Directory.Exists(p))Warnings.Add("Old folder kept for safety: "+dir);
                }
            }
            foreach(string dir in new[]{"textures","data"})RemoveEmpty(Path.Combine(Root,dir));
            if(Warnings.Count>0)Atomic.Text(Path.Combine(Root,"migration-notes.txt"),String.Join("\r\n",Warnings));
        }
        internal void Recover() {
            string work=Path.Combine(Root,".setup-work"),journal=Path.Combine(work,"journal");
            if(!Directory.Exists(work))return;
            SafePath.Check(Root,work);
            if(File.Exists(Path.Combine(work,"complete")))Retire(work);
            else if(File.Exists(journal)) {
                var lines=File.ReadAllLines(journal).Reverse().Select(l=>l.Split('\t')).Where(a=>a.Length>=2).ToArray();
                foreach(string[] a in lines) {
                    string dest=SafePath.Under(Root,a[1]);
                    if(a[0]=="D" && a.Length==3) {
                        string moved=SafePath.Under(Root,a[2]);
                        if(Directory.Exists(moved)&&!Directory.Exists(dest))Directory.Move(moved,dest);
                        else if(File.Exists(moved)&&!File.Exists(dest)){Directory.CreateDirectory(Path.GetDirectoryName(dest));File.Move(moved,dest);}
                    } else if(a[0]=="N") {
                        string staged=SafePath.Under(Path.Combine(work,"stage"),a[1]);
                        if(!File.Exists(staged)&&File.Exists(dest))File.Delete(dest);
                    }
                    else if(a[0]=="R"){
                        string backup=SafePath.Under(Path.Combine(work,"rollback"),a[1]);
                        if(File.Exists(backup)){if(File.Exists(dest))File.Delete(dest);File.Move(backup,dest);}
                    }
                }
                foreach(string top in lines.Select(a=>a[a.Length-1].Split('\\')[0]).Distinct(StringComparer.OrdinalIgnoreCase))RemoveEmpty(Path.Combine(Root,top));
            }
            DeleteWork();
        }
        void DeleteWork(){
            string work=Path.Combine(Root,".setup-work");
            if(Directory.Exists(work)){
                foreach(string f in Directory.GetFiles(work,"*",SearchOption.AllDirectories)){SafePath.Check(Root,f);File.Delete(f);}
                RemoveEmpty(work);
            }
        }
        internal static void RemoveEmpty(string dir) {
            if(!Directory.Exists(dir))return;
            foreach(string d in Directory.GetDirectories(dir))if((File.GetAttributes(d)&FileAttributes.ReparsePoint)==0)RemoveEmpty(d);
            if(!Directory.EnumerateFileSystemEntries(dir).Any())Directory.Delete(dir);
        }
        internal List<string> Uninstall(bool keep) {
            if(Busy(Root))throw new IOException("Please close the game before uninstalling.");
            string lockPath=SafePath.Under(Root,".setup.lock");
            List<string> result;
            using(var file=new FileStream(lockPath,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){Recover();result=UninstallLocked(keep);}
            File.Delete(lockPath);return result;
        }
        List<string> UninstallLocked(bool keep) {
            var left=new List<string>();
            string manifest=SafePath.Under(Root,Manifest);
            if(!File.Exists(manifest))throw new IOException("The installation file list is missing. No files were removed.");
            foreach(string line in File.ReadAllLines(manifest)) {
                string[] a=line.Split('\t');if(a.Length!=2)continue;
                string file=SafePath.Under(Root,a[0]);
                if(!File.Exists(file))continue;
                if(keep && Saved(a[0]))continue;
                if(Atomic.Hash(file)!=a[1]) {left.Add(a[0]);continue;}
                if(String.Equals(file,Process.GetCurrentProcess().MainModule.FileName,StringComparison.OrdinalIgnoreCase)){left.Add(a[0]);continue;}
                File.Delete(file);
            }
            // Files created by the game, disc images and backups are never installer-owned.
            // Even "remove settings" removes only unchanged, manifest-owned files.
            HdMaker.Clean(Root);
            SystemEntries.Remove(Root,SystemRoot);
            File.Delete(manifest);
            foreach(string d in Directory.GetDirectories(Root))if((File.GetAttributes(d)&FileAttributes.ReparsePoint)==0)RemoveEmpty(d);
            return left;
        }
    }
    static class SystemEntries {
        const string Key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\SamuraiWarriorsStatic";
        const string App="Samurai Warriors.exe",Other=" (Recomp)";
        static string Folder(string testRoot,bool menu) {
            if(!String.IsNullOrEmpty(testRoot))return Path.Combine(Path.GetFullPath(testRoot),menu?"Start Menu":"Desktop");
            return menu?Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Samurai Warriors"):Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        }
        static string[] Links(string folder){return new[]{Path.Combine(folder,"Samurai Warriors.lnk"),Path.Combine(folder,"Purgatory Castle.lnk")};}
        // The only shortcut is Samurai Warriors on the desktop: the launcher opens every game. Earlier versions made one for Purgatory
        // Castle and two in the Start menu: those of this installation, or of one already deleted, are taken away.
        static void ClearOld(string root,string testRoot) {
            string menu=Folder(testRoot,true),exe=Path.Combine(root,App),tower=Path.Combine(Folder(testRoot,false),"Purgatory Castle.lnk");
            foreach(string file in Links(menu).Concat(new[]{tower,Renamed(tower)}))try {
                if(!File.Exists(file))continue;
                string target=Target(file);
                if(String.Equals(target,exe,StringComparison.OrdinalIgnoreCase)||target.EndsWith("\\"+App,StringComparison.OrdinalIgnoreCase)&&!File.Exists(target))File.Delete(file);
            }catch(Exception) {}
            try{if(Directory.Exists(menu)&&!Directory.EnumerateFileSystemEntries(menu).Any())Directory.Delete(menu);}catch(Exception) {}
        }
        static string Renamed(string file){return Path.Combine(Path.GetDirectoryName(file),Path.GetFileNameWithoutExtension(file)+Other+".lnk");}
        static void Link(string file,Action<dynamic> use) {
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            try{dynamic shortcut=shell.CreateShortcut(file);try{use(shortcut);}finally{Marshal.FinalReleaseComObject(shortcut);}}finally{Marshal.FinalReleaseComObject(shell);}
        }
        static string Target(string file){string target=null;Link(file,l=>target=(string)l.TargetPath);return target??"";}
        // A name is free when nothing has it, or when it opens this program: here, in another folder, or in one already deleted.
        static bool Free(string file) {
            if(!File.Exists(file))return true;
            string target=Target(file);if(!target.EndsWith("\\"+App,StringComparison.OrdinalIgnoreCase))return false;
            return !File.Exists(target)||Install.Existing(Path.GetDirectoryName(target));
        }
        // The folder Setup offers first: the last installation, or a copy made by hand in the usual place.
        internal static string Installed() {
            string found=null;
            try {using(var k=Registry.CurrentUser.OpenSubKey(Key))if(k!=null)found=(string)k.GetValue("InstallLocation");} catch(Exception) {}
            foreach(string dir in new[]{found,@"C:\sw\sw-static-recomp"})
                if(!String.IsNullOrEmpty(dir) && Install.Existing(dir))return dir;
            return null;
        }
        // The game is already installed here, so nothing in this step may stop Setup. A shortcut of another program is left alone
        // and ours takes a second name. Returns the name on the desktop, or null if there is none.
        internal static string Create(string root,string testRoot) {
            string shown=null,exe=Path.Combine(root,App);
            try {
                string file=Links(Folder(testRoot,false))[0];Directory.CreateDirectory(Path.GetDirectoryName(file));
                if(!Free(file))file=Renamed(file);
                if(Free(file)) {
                    Link(file,l=>{l.TargetPath=exe;l.Arguments="";l.WorkingDirectory=root;l.IconLocation=Path.Combine(root,"samurai.ico");l.Description="Play Samurai Warriors";l.Save();});
                    shown=Path.GetFileNameWithoutExtension(file);
                }
            }catch(Exception) {}
            ClearOld(root,testRoot);
            string uninstall=Command.Quote(exe)+" --uninstall";
            if(!String.IsNullOrEmpty(testRoot)){Atomic.Text(Path.Combine(testRoot,"uninstall-entry.test"),root+"\r\n"+uninstall);return shown;}
            try{using(var k=Registry.CurrentUser.CreateSubKey(Key)) {
                k.SetValue("DisplayName","Samurai Warriors");k.SetValue("Publisher","Personal installation");
                k.SetValue("DisplayVersion",AppVersion.Number);k.SetValue("InstallLocation",root);k.SetValue("UninstallString",uninstall);
                k.SetValue("DisplayIcon",Path.Combine(root,"samurai.ico"));k.SetValue("NoModify",1);k.SetValue("NoRepair",1);
            }}catch(Exception) {}
            return shown;
        }
        internal static void Remove(string root,string testRoot) {
            ClearOld(root,testRoot);
            foreach(string file in Links(Folder(testRoot,false)).SelectMany(f=>new[]{f,Renamed(f)}))
                try{if(File.Exists(file)&&String.Equals(Target(file),Path.Combine(root,App),StringComparison.OrdinalIgnoreCase))File.Delete(file);}catch(Exception) {}
            if(!String.IsNullOrEmpty(testRoot)){string f=Path.Combine(testRoot,"uninstall-entry.test");if(File.Exists(f))File.Delete(f);return;}
            using(var k=Registry.CurrentUser.OpenSubKey(Key))if(k==null || !String.Equals((string)k.GetValue("InstallLocation"),root,StringComparison.OrdinalIgnoreCase))return;
            Registry.CurrentUser.DeleteSubKeyTree(Key,false);
        }
    }
}
