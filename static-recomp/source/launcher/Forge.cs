using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace Samurai {
    // Makes the games on the player's PC. Setup carries tools and our own code only; everything that belongs to the games
    // is read from the player's discs: the programs are translated and compiled here, and the launcher gets its artwork here.
    sealed class Forge {
        sealed class Variant {
            internal string Id,Game,Program,Exe,Icon;
            internal Variant(string id,string game,string program,string exe,string icon){Id=id;Game=game;Program=program;Exe=exe;Icon=icon;}
        }
        static readonly Variant[] Variants={
            new Variant("xl-16x9","xl","program-16x9\\SLUS_210.80","SamuraiWarriorsXL","samurai"),
            new Variant("xl-4x3","xl","program-4x3\\SLUS_210.80","SamuraiWarriorsXL-4x3","samurai"),
            new Variant("purgatory","xl","program-purgatory\\SLUS_210.80","PurgatoryCastle","purgatory"),
            new Variant("sw1-16x9","sw1","program-16x9\\SLUS_208.78","SamuraiWarriors","samurai"),
            new Variant("sw1-4x3","sw1","program-4x3\\SLUS_208.78","SamuraiWarriors-4x3","samurai")};
        readonly string work,stage,kit,hd; readonly Dictionary<string,string> discs; readonly CancellationToken cancel; readonly Action<double,string> progress;
        internal static string TestCache; // checks only: objects already compiled by an earlier check
        internal const long WorkSpace=900L*1024*1024; // translated code and objects, removed at the end
        // work: a folder of its own with the kit in work\kit. stage: the installation being prepared. discs: "sw1" and "xl" to an ISO. hd: the player's HD textures, or null.
        internal Forge(string work,string stage,Dictionary<string,string> discs,string hd,CancellationToken cancel,Action<double,string> progress) {
            this.work=work;this.stage=stage;this.discs=discs;this.hd=hd;this.cancel=cancel;this.progress=progress;kit=Path.Combine(work,"kit");
        }
        internal void Run() {
            Directory.CreateDirectory(Path.Combine(work,"tmp"));
            progress(0,"Reading your discs");
            Recipes(Path.Combine(kit,"recipe.txt"),rel=>Path.Combine(stage,"data\\"+rel));
            progress(.03,"Preparing the artwork");
            using(var sw1=Disc.OpenSource(discs["sw1"]))using(var xl=Disc.OpenSource(discs["xl"]))
                new Artwork(sw1,xl,Path.Combine(work,"resources"),Path.Combine(stage,"textures")).Run(cancel);
            Translate();
            Compile();
            Link();
            progress(.98,"Creating the launcher");
            Launcher();
            progress(1,"Your games are ready");
        }
        // recipe.txt: F game file size sha256, then its pieces: C offset length (from the disc), Z length (zeros), L bytes (our patches)
        void Recipes(string list,Func<string,string> place) {
            var open=new Dictionary<string,Stream>();
            try {
                foreach(var d in discs)open[d.Key]=Disc.OpenSource(d.Value);
                string[] head=null;MemoryStream made=null;
                Action finish=()=>{
                    if(head==null)return;
                    byte[] bytes=made.ToArray();string hash;
                    using(var sha=new SHA256Cng())hash=BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
                    if(bytes.Length!=Int64.Parse(head[3])||hash!=head[4])throw new InvalidDataException((head[1]=="xl"?"The Xtreme Legends":"The Samurai Warriors")+
                        " disc image does not match the original USA disc. It may be damaged or modified. Please create the ISO again from your own disc.");
                    string file=place((head[2].StartsWith("purgatory/")?"":head[1]+"\\")+head[2].Replace('/','\\'));
                    Directory.CreateDirectory(Path.GetDirectoryName(file));File.WriteAllBytes(file,bytes);
                };
                foreach(string line in File.ReadLines(list)) {
                    cancel.ThrowIfCancellationRequested();
                    string[] a=line.Split('\t');
                    if(a[0]=="F"){finish();head=a;made=new MemoryStream();}
                    else if(a[0]=="C"){byte[] b=Disc.Read(open[head[1]],Hex(a[1]),(int)Hex(a[2]));made.Write(b,0,b.Length);}
                    else if(a[0]=="Z")made.Write(new byte[Hex(a[1])],0,(int)Hex(a[1]));
                    else if(a[0]=="L")for(int i=0;i<a[1].Length;i+=2)made.WriteByte(Convert.ToByte(a[1].Substring(i,2),16));
                }
                finish();
            }finally{foreach(var f in open.Values)f.Dispose();}
        }
        static long Hex(string s){return Int64.Parse(s,NumberStyles.HexNumber,CultureInfo.InvariantCulture);}
        string Data(Variant v,string rel){return Path.Combine(stage,"data\\"+v.Game+"\\"+rel);}
        void Translate() {
            foreach(var v in Variants) {
                progress(.06,"Translating "+v.Exe);
                string dir="gen\\"+v.Id;Directory.CreateDirectory(Path.Combine(work,dir));
                // the tool may add lines to its list of entry points: each game works on a copy
                string entries="gen\\"+v.Id+".entries";File.Copy(Path.Combine(kit,"entries-"+v.Game+".txt"),Path.Combine(work,entries),true);
                Tool(Path.Combine(kit,"bin\\eerecomp.exe"),new[]{Near(Data(v,v.Program)),"--entries",entries,"--overlays",Near(Data(v,"overlays")),"--out",dir});
                Tool(Path.Combine(kit,"bin\\vurecomp.exe"),new[]{Near(Data(v,"vu1")),dir,"--vu0-dir",Near(Data(v,"vu0")),"--elf",Near(Data(v,v.Program))});
            }
        }
        readonly Dictionary<string,List<string>> objects=new Dictionary<string,List<string>>();
        void Compile() {
            // The same unit in two versions of a game is compiled once.
            var jobs=new Dictionary<string,string[]>();
            foreach(var v in Variants) {
                var mine=objects[v.Id]=new List<string>();string dir=Path.Combine(work,"gen\\"+v.Id);
                string shared=Atomic.Hash(Path.Combine(dir,"units.hpp"));
                foreach(string f in Directory.GetFiles(dir,"*.cpp").OrderBy(s=>s,StringComparer.Ordinal)) {
                    string key=v.Game+"-"+(Atomic.Hash(f)+shared).Replace("-","");key=key.Substring(0,36)+key.Substring(key.Length-8);
                    string obj="obj\\"+key+".o";mine.Add(obj);
                    if(!jobs.ContainsKey(obj))jobs[obj]=new[]{"gen\\"+v.Id+"\\"+Path.GetFileName(f),"gen\\"+v.Id};
                }
            }
            Directory.CreateDirectory(Path.Combine(work,"obj"));
            string clang=Path.Combine(stage,"bin\\compiler\\bin\\clang++.exe");
            int done=0,total=jobs.Count,threads=Threads();
            long all=jobs.Values.Sum(j=>new FileInfo(Path.Combine(work,j[0])).Length),ready=0;
            var clock=Stopwatch.StartNew();
            // the largest first: the last ones to finish are then short
            var queue=jobs.OrderByDescending(j=>new FileInfo(Path.Combine(work,j.Value[0])).Length).ToArray();
            try {
                Parallel.ForEach(System.Collections.Concurrent.Partitioner.Create(queue,System.Collections.Concurrent.EnumerablePartitionerOptions.NoBuffering),
                    new ParallelOptions{MaxDegreeOfParallelism=threads,CancellationToken=cancel},job=>{
                    string output=Path.Combine(work,job.Key),kept=TestCache==null?null:Path.Combine(TestCache,Path.GetFileName(job.Key));
                    Exception last=null;
                    if(kept!=null&&File.Exists(kept))File.Copy(kept,output);
                    else foreach(string level in new[]{"-O3","-O3","-O1"}) { // a compiler that ran out of memory gets another chance
                        try {
                            Tool(clang,new[]{"-DPS2_GPU","-I"+job.Value[1],"-isystem","kit\\include","-mavx2","-ffp-contract=off",level,"-DNDEBUG","-std=gnu++20","-w","-o",job.Key,"-c",job.Value[0]});
                            last=null;break;
                        }catch(InvalidOperationException e){last=e;}
                    }
                    if(last!=null)throw last;
                    if(kept!=null&&!File.Exists(kept))File.Copy(output,kept);
                    int n=Interlocked.Increment(ref done);long r=Interlocked.Add(ref ready,new FileInfo(Path.Combine(work,job.Value[0])).Length);
                    string left="";double part=(double)r/all;
                    if(part>.1){double minutes=clock.Elapsed.TotalMinutes*(1-part)/part;left=minutes<1?" - less than a minute left":" - about "+Math.Ceiling(minutes)+" min left";}
                    progress(.08+.87*part,"Building the games: "+n+" of "+total+left);
                });
            }catch(AggregateException e){cancel.ThrowIfCancellationRequested();throw e.Flatten().InnerExceptions[0];}
        }
        static int Threads() {
            // each compiler takes up to about 700 MB
            var m=new MemoryStatus();m.Length=(uint)Marshal.SizeOf(m);
            int byMemory=GlobalMemoryStatusEx(ref m)?(int)Math.Min(64,m.AvailablePhysical/(700UL*1024*1024)):2;
            return Math.Max(1,Math.Min(Environment.ProcessorCount,byMemory));
        }
        [StructLayout(LayoutKind.Sequential)] struct MemoryStatus {internal uint Length,Load;internal ulong TotalPhysical,AvailablePhysical,TotalPage,AvailablePage,TotalVirtual,AvailableVirtual,Extended;}
        [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref MemoryStatus status);
        void Link() {
            string clang=Path.Combine(stage,"bin\\compiler\\bin\\clang++.exe"),windres=Path.Combine(stage,"bin\\compiler\\bin\\llvm-windres.exe");
            string libraries=String.Join("\n",File.ReadAllLines(Path.Combine(kit,"link.txt")).Where(s=>s.Length>0));
            foreach(string icon in new[]{"samurai","purgatory"}) {
                File.WriteAllText(Path.Combine(work,icon+".rc"),"1 ICON \""+icon+".ico\"\n");
                File.Copy(Path.Combine(stage,icon+".ico"),Path.Combine(work,icon+".ico"),true);
                Tool(windres,new[]{"--no-preprocess","-O","coff",icon+".rc",icon+".res.o"});
            }
            foreach(var v in Variants) {
                progress(.96,"Finishing "+v.Exe);
                string output=Near(Path.Combine(stage,"bin\\"+v.Exe+".exe")).Replace('\\','/');
                File.WriteAllText(Path.Combine(work,v.Id+".rsp"),"-mavx2 -O3 -mwindows -static -static-libgcc -static-libstdc++ -Wl,--stack,16777216\n-o \""+output+"\"\n"+
                    String.Join("\n",Directory.GetFiles(Path.Combine(kit,"host"),"*.o").OrderBy(s=>s,StringComparer.Ordinal).Select(s=>"kit/host/"+Path.GetFileName(s)))+"\n"+v.Icon+".res.o\n-Wl,--start-group\n"+
                    String.Join("\n",objects[v.Id].Select(s=>s.Replace('\\','/')))+"\n-Wl,--end-group\n"+libraries+"\n");
                Tool(clang,new[]{"@"+v.Id+".rsp"});
            }
        }
        // The launcher is compiled with the C# compiler that is part of Windows, with the artwork taken from the discs.
        void Launcher() {
            string fx=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"Microsoft.NET\\Framework64\\v4.0.30319");
            string csc=Path.Combine(fx,"csc.exe");
            if(!File.Exists(csc))throw new InvalidOperationException("The .NET Framework of this Windows is incomplete. Turn on .NET Framework 4.8 in Windows Features and try again.");
            string art=Path.Combine(work,"resources");
            foreach(string f in Directory.GetFiles(Path.Combine(kit,"launcher\\resources")))File.Copy(f,Path.Combine(art,Path.GetFileName(f)),true);
            using(var fonts=new System.Resources.ResourceWriter(Path.Combine(work,"Samurai Warriors.g.resources"))) {
                foreach(string f in Directory.GetFiles(art,"*.ttf"))fonts.AddResource("resources/"+Path.GetFileName(f).ToLowerInvariant(),File.OpenRead(f),true);
                fonts.Generate();
            }
            var a=new List<string>{"/nologo","/target:winexe","/platform:x64","/optimize+","/langversion:5","/out:\""+Path.Combine(stage,"Samurai Warriors.exe")+"\"",
                "/win32manifest:kit\\launcher\\app.manifest","/win32icon:\""+Path.Combine(stage,"samurai.ico")+"\"","/resource:\"Samurai Warriors.g.resources\""};
            foreach(string r in new[]{"System.dll","System.Core.dll","System.Xml.dll","System.Xaml.dll","System.Drawing.dll","System.IO.Compression.dll","System.IO.Compression.FileSystem.dll","System.Windows.Forms.dll","Microsoft.CSharp.dll"})a.Add("/r:"+r);
            foreach(var part in new[]{typeof(System.Windows.DependencyObject),typeof(System.Windows.UIElement),typeof(System.Windows.Window)}) {
                string wpf=Path.Combine(fx,"WPF\\"+part.Assembly.GetName().Name+".dll");
                a.Add("/r:\""+(File.Exists(wpf)?wpf:part.Assembly.Location)+"\""); // Wine keeps them elsewhere
            }
            foreach(string f in Directory.GetFiles(art).Where(f=>!f.EndsWith(".ttf",StringComparison.OrdinalIgnoreCase)))a.Add("/resource:\"resources\\"+Path.GetFileName(f)+"\",resources/"+Path.GetFileName(f));
            a.Add("kit\\launcher\\*.cs");
            File.WriteAllText(Path.Combine(work,"launcher.rsp"),String.Join("\r\n",a.Where(s=>s!="/nologo")),new UTF8Encoding(true));
            Tool(csc,new[]{"/noconfig","@launcher.rsp"});
        }
        // Paths inside the work folder are given relative to it: they stay short and without letters the tools could misread.
        string Near(string path) {
            string parent=Path.GetDirectoryName(work)+"\\";
            if(path.StartsWith(work+"\\",StringComparison.OrdinalIgnoreCase))return path.Substring(work.Length+1);
            if(path.StartsWith(parent,StringComparison.OrdinalIgnoreCase))return "..\\"+path.Substring(parent.Length);
            return path;
        }
        void Tool(string exe,string[] args) {
            cancel.ThrowIfCancellationRequested();
            var s=new ProcessStartInfo(exe,String.Join(" ",args.Select(a=>a.IndexOf(' ')>=0?Command.Quote(a):a))){WorkingDirectory=work,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true};
            s.EnvironmentVariables["TEMP"]=s.EnvironmentVariables["TMP"]=Path.Combine(work,"tmp");
            foreach(string k in new[]{"CPATH","CPLUS_INCLUDE_PATH","C_INCLUDE_PATH","LIBRARY_PATH","CCC_OVERRIDE_OPTIONS"})s.EnvironmentVariables.Remove(k);
            using(var p=new Process{StartInfo=s}) {
                var said=new StringBuilder();DataReceivedEventHandler keep=(o,e)=>{if(e.Data!=null)lock(said)if(said.Length<6000)said.AppendLine(e.Data);};
                p.OutputDataReceived+=keep;p.ErrorDataReceived+=keep;
                p.Start();try{p.PriorityClass=ProcessPriorityClass.BelowNormal;}catch(InvalidOperationException){}
                p.BeginOutputReadLine();p.BeginErrorReadLine();
                using(cancel.Register(()=>{try{p.Kill();}catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}}))p.WaitForExit();
                cancel.ThrowIfCancellationRequested();
                if(p.ExitCode!=0)throw new InvalidOperationException(Path.GetFileName(exe)+" could not finish ("+p.ExitCode+").\r\n"+said);
            }
        }
    }
}
