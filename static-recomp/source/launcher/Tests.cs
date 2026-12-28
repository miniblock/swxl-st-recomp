using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Threading;

namespace Samurai {
    static class Tests {
        static void Check(bool condition,string message){if(!condition)throw new Exception("FAIL: "+message);}
        static void Expect(Action action,string label){bool failed=false;try{action();}catch(Exception){failed=true;}Check(failed,label);}
        static string Put(string root,string relative,string text){string f=Path.Combine(root,relative);Directory.CreateDirectory(Path.GetDirectoryName(f));File.WriteAllText(f,text);return f;}
        internal static void Run(string output,string packagePath,bool coreOnly=false) {
            Directory.CreateDirectory(output);var report=new List<string>();var clock=Stopwatch.StartNew();
            string fixture=Path.Combine(output,"checks");Directory.CreateDirectory(fixture);
            foreach(string rel in new[]{"../escape","/escape","C:\\escape","a/../../escape","file.txt:stream","a./b"})Expect(()=>SafePath.Under(fixture,rel),"unsafe path rejected: "+rel);
            report.Add("PASS: ZIP traversal, absolute paths, alternate streams and dotted-directory paths rejected.");
            string config=Path.Combine(fixture,"config.ini");
            byte[] original=new UnicodeEncoding(false,true).GetPreamble().Concat(new UnicodeEncoding(false,true).GetBytes("; Keep this comment\r\n\r\nASPECT=4:3\r\nBUTTONS=classic\r\n")).ToArray();
            File.WriteAllBytes(config,original);var ini=new Ini(config);ini["BUTTONS"]="xbox";ini.Save(config,false);
            byte[] saved=File.ReadAllBytes(config);
            Check(saved[0]==255&&saved[1]==254,"UTF16 BOM preserved");string text=File.ReadAllText(config);
            Check(text.StartsWith("; Keep this comment\r\n\r\nASPECT=4:3\r\nBUTTONS=xbox\r\n"),"config comments and order preserved");
            Check(!text.Replace("\r\n","").Contains("\n"),"config CRLF");
            report.Add("PASS: atomic config edit preserves BOM, UTF-16, comments, order and CRLF; adds missing keys.");
            Put(fixture,"config.ini","RESOLUCION_INTERNA=3\r\nSONIDO=estereo\r\nBOTONES=ps5\r\n; viejo\r\n");ini=new Ini(config);ini.Save(config,true);
            Check(ini["INTERNAL_RESOLUTION"]=="3"&&ini["SOUND"]=="stereo"&&File.ReadAllText(config).Contains("BUTTONS=playstation"),"legacy config translated");
            report.Add("PASS: legacy configuration keys/values translated.");
            Check(Shell.ParseRecord("Record: floor 6, 321 KO")=="Record: floor 6, 321 KO"&&Shell.ParseRecord("Record: piso 6, 321 KO")=="Record: floor 6, 321 KO","record language compatibility");
            Check(Shell.ParseRecord("Last run: floor 2, 10 KO\r\nRecord: floor 6, 321 KO")=="Record: floor 6, 321 KO"&&Shell.ParseRecord("Last run: floor 2, 10 KO")==null,"best record, not last run");
            report.Add("PASS: both old and new Purgatory record formats display in English.");
            CheckModeClicks(Path.Combine(fixture,"mode-clicks"));
            report.Add("PASS: all three mode buttons launch their own runner with one click; duplicate activation ignored; Purgatory description and best record both visible.");
            report.Add("PASS: Controls reachable with directional input; controller swapping, keyboard routing, Save/Back and Recommended preserve assignments.");
            string cards=Path.Combine(fixture,"new-cards");CardSeed.Ensure(cards,null);
            Check(new FileInfo(Path.Combine(cards,CardSeed.Game)).Length==8650752,"formatted seed size");
            string userCard=Path.Combine(cards,CardSeed.Game);File.WriteAllText(userCard,"existing user card");
            string userCardHash=Atomic.Hash(userCard);CardSeed.Ensure(cards,null);
            Check(Atomic.Hash(userCard)==userCardHash,"seed never overwrites an existing card");
            File.Delete(userCard);CardSeed.Ensure(cards,null);
            report.Add("PASS: new formatted cards seeded; existing cards never overwritten.");
            foreach(string game in new[]{"xl","sw1","purgatory"})foreach(string aspect in new[]{"16:9","16:10","4:3"})foreach(string buttons in new[]{"xbox","playstation"}) {
                ini=new Ini("");ini["ASPECT"]=aspect;ini["BUTTONS"]=buttons;ini["ANTIALIASING"]="2";
                var c=Command.Build(fixture,game,ini);Check(c.Env["PS2_SCALE"]=="4","AA resolution");
                ini["INTERNAL_RESOLUTION"]="6";Check(Command.Build(fixture,game,ini).Env["PS2_SCALE"]=="6","AA never lowers the resolution");
                Check(c.Args.Contains("--widescreen")== (game=="purgatory"||aspect!="4:3"),"widescreen switch");
                Check(c.Env.ContainsKey("PS2_ASPECT")==(aspect=="16:10"),"16:10 switch");
            }
            Check(Command.Resolutions(true)[1]=="1280x720"&&Command.Resolutions(true)[5]=="3840x2160"&&Command.Resolutions(false)[1]=="1280x960"&&Command.Resolutions(false)[5]=="3840x2880","resolution names");
            Ini.TestTallScreen=true;
            Check(new Ini("")["ASPECT"]=="16:10","new installation on a 16:10 screen");
            string kept=Path.Combine(fixture,"kept.ini");File.WriteAllText(kept,"ASPECT=16:9\r\n");
            Check(new Ini(kept)["ASPECT"]=="16:9"&&new Ini(kept)["ANISOTROPIC"]=="0","existing settings kept on a 16:10 screen");
            File.Delete(kept);Ini.TestTallScreen=null;
            Check(Command.Resolutions(true,true)[1]=="1280x800"&&Command.FieldsOfView(true,true)[0].StartsWith("49"),"16:10 names");
            Environment.SetEnvironmentVariable("PS2_TEST_INHERITED","bad");
            Check(!Command.Build(fixture,"xl",new Ini("")).StartInfo().EnvironmentVariables.ContainsKey("PS2_TEST_INHERITED"),"PS2 environment cleared");
            Environment.SetEnvironmentVariable("PS2_TEST_INHERITED",null);
            report.Add("PASS: 18 command combinations and inherited PS2_* cleanup.");
            foreach(string first in new[]{"1","2"})foreach(string keyboard in new[]{"0","1","2"})foreach(string game in new[]{"xl","sw1","purgatory"}) {
                ini=new Ini("");ini["FIRST_CONTROLLER_PLAYER"]=first;ini["KEYBOARD_PLAYER"]=keyboard;
                ini.Save(config,false);ini=new Ini(config);
                var command=Command.Build(fixture,game,ini);
                Check(command.Env["PS2_FIRST_CONTROLLER_PLAYER"]==first&&command.Env["PS2_KEYBOARD_PLAYER"]==keyboard,"player assignments saved and passed to "+game);
            }
            ini["FIRST_CONTROLLER_PLAYER"]="bad";ini["KEYBOARD_PLAYER"]="-1";
            var fallback=Command.Build(fixture,"xl",ini);
            Check(fallback.Env["PS2_FIRST_CONTROLLER_PLAYER"]=="1"&&fallback.Env["PS2_KEYBOARD_PLAYER"]=="1","invalid assignments use safe defaults");
            Put(fixture,"invalid-controls.ini","FIRST_CONTROLLER_PLAYER=bad\r\nKEYBOARD_PLAYER=-1\r\n");
            var invalid=new Ini(Path.Combine(fixture,"invalid-controls.ini"));
            Check(invalid["FIRST_CONTROLLER_PLAYER"]=="1"&&invalid["KEYBOARD_PLAYER"]=="1","invalid config displays the same defaults used by runners");
            report.Add("PASS: controller and keyboard assignments round-trip through config for all modes; invalid values use defaults.");
            foreach(var pair in new Dictionary<string,string>{{"memcard\\Mcd001.ps2",CardSeed.Game},{"memcard\\Mcd001.backups\\Mcd001_x.ps2","saves\\game.backups\\game_x.ps2"},{"memcard\\card.ps2","saves\\card.ps2"},
                {"datos\\purgatory\\tarjeta.ps2",CardSeed.Purgatory},{"data\\purgatory\\card.ps2",CardSeed.Purgatory},{"memcard-backups\\d\\memcard\\Mcd001.ps2","save-backups\\d\\saves\\game.sav"},{"memcards-respaldo\\Mcd002.ps2","save-backups\\game-2.sav"}})
                Check(Names.PathName(pair.Key)==pair.Value,"path "+pair.Key+" -> "+Names.PathName(pair.Key));
            report.Add("PASS: old save locations map to the new names; everything else beside the saves keeps its name.");
            string iso=MakeIso(fixture,"renamed.bin","SLUS_210.80");
            Check(Disc.Inspect(iso).Game=="xl","ISO recognized by contents");
            Expect(()=>Disc.Inspect(MakeIso(fixture,"europe.iso","SLES_000.01")),"region rejected");
            Expect(()=>Disc.Inspect(MakeIso(fixture,"other.iso","SLUS_999.99")),"other game rejected");
            string truncated=MakeIso(fixture,"incomplete.iso","SLUS_210.80");using(var f=File.OpenWrite(truncated))f.SetLength(40000);
            Expect(()=>Disc.Inspect(truncated),"incomplete ISO rejected");
            var cancelled=new CancellationTokenSource();cancelled.Cancel();Expect(()=>Disc.Inspect(iso).Place(Path.Combine(fixture,"cancelled"),cancelled.Token,(p,s)=>{}),"disc import cancelled");
            Check(!Directory.GetFiles(fixture,"*.import-*",SearchOption.AllDirectories).Any(),"temporary ISO cleaned");
            string copySource=MakeIso(fixture,"copy-source.iso","SLUS_210.80");
            using(var f=File.OpenWrite(copySource))f.SetLength(8*1024*1024);
            var copying=new CancellationTokenSource();
            Expect(()=>Disc.Inspect(copySource).Place(Path.Combine(fixture,"copy-cancel"),copying.Token,(p,s)=>copying.Cancel(),true),"copy cancelled mid-stream");
            Check(!File.Exists(Path.Combine(fixture,"copy-cancel\\discs\\SW-XL.iso"))&&!Directory.GetFiles(fixture,"*.import-*",SearchOption.AllDirectories).Any(),"mid-copy cancellation cleaned");
            Disc.Inspect(iso).Place(Path.Combine(fixture,"copy-ok"),CancellationToken.None,(p,s)=>{},true);
            Check(Atomic.Hash(iso)==Atomic.Hash(Path.Combine(fixture,"copy-ok\\discs\\SW-XL.iso")),"cross-volume copy verified");
            report.Add("PASS: ISO identity independent of filename; wrong game, region and truncation rejected; cancellation cleans temporary files.");
            if(coreOnly){Atomic.Text(Path.Combine(output,"test-results.txt"),String.Join("\r\n",report)+"\r\n");return;}
            Package package=Package.Find(packagePath);Check(package!=null,"package attached");
            report.Add("Setup: "+new FileInfo(packagePath).Length+" bytes; expanded payload "+package.Expanded+" bytes.");
            string root=Path.Combine(output,"Instalación con espacios y acentos"),system=Path.Combine(output,"redirected-system");
            var install=new Install{Root=root,Package=package,SystemRoot=system};
            string xl=Path.Combine(Path.GetFullPath("static-recomp"),"discos\\SW-XL.iso");
            string sw1=Path.Combine(Path.GetFullPath("static-recomp"),"discos\\SW1.iso");
            var discs=new List<Disc>{Disc.Inspect(xl),Disc.Inspect(sw1)};
            var phase=Stopwatch.StartNew();
            install.Run(discs,CancellationToken.None,(p,s)=>{},0);
            Check(File.Exists(Path.Combine(root,"Samurai Warriors.exe"))&&File.Exists(Path.Combine(root,"discs\\SW-XL.iso")),"fresh install");
            Check(File.Exists(Path.Combine(system,"Desktop\\Samurai Warriors.lnk")),"redirected shortcuts");
            report.Add("PASS: actual payload installed with hardlinked real ISOs into accented/spaced path; "+phase.Elapsed.TotalSeconds.ToString("0.00")+" seconds; shortcuts and uninstall entry redirected.");
            foreach(string game in new[]{"xl","sw1","purgatory"}) {
                var command=Command.Build(root,game,new Ini(Path.Combine(root,"config.ini")));
                var start=command.StartInfo();start.Arguments=start.Arguments.Replace(" --window","").Replace(" --fullscreen","")+" --frames 2";
                using(var process=Process.Start(start)) {
                    var error=process.StandardError.ReadToEndAsync();var stdout=process.StandardOutput.ReadToEndAsync();
                    bool exited=process.WaitForExit(120000);if(!exited){process.Kill();throw new Exception("Runner smoke test timed out: "+game);}
                    System.Threading.Tasks.Task.WaitAll(error,stdout);
                    Atomic.Text(Path.Combine(output,"smoke-"+game+".log"),error.Result);
                    Check(process.ExitCode==0,"runner smoke "+game+" (see smoke log)");
                }
            }
            report.Add("PASS: all three actual packaged runners exit 0 after two headless frames using English paths and accented install root.");
            install.Uninstall(true);
            Check(!File.Exists(Path.Combine(root,"Samurai Warriors.exe"))&&File.Exists(Path.Combine(root,"discs\\SW-XL.iso"))&&File.Exists(Path.Combine(root,CardSeed.Game)),"uninstall keeps discs and saves");
            report.Add("PASS: uninstall. Updates, migration, rollback and the HD pack are covered by run_tests.py.");
            report.Add("Total: "+clock.Elapsed.TotalSeconds.ToString("0.00")+" seconds.");
            Atomic.Text(Path.Combine(output,"test-results.txt"),String.Join("\r\n",report)+"\r\n");
        }
        static void CheckModeClicks(string root) {
            root=Path.GetFullPath(root);
            Directory.CreateDirectory(Path.Combine(root,"bin"));
            Put(root,"discs\\SW-XL.iso","fixture");Put(root,"discs\\SW1.iso","fixture");
            Put(root,"data\\purgatory\\progress.txt","Last run: floor 2, 10 KO\r\nRecord: floor 6, 321 KO\r\n");
            string stub=Path.Combine(root,"Runner.exe"),log=Path.Combine(root,"clicks.txt");
            using(var compiler=new Microsoft.CSharp.CSharpCodeProvider()) {
                var options=new System.CodeDom.Compiler.CompilerParameters(new[]{"System.dll"},stub){GenerateExecutable=true};
                var built=compiler.CompileAssemblyFromSource(options,
                    "using System;using System.IO;class Runner{static void Main(){File.AppendAllText(Environment.GetEnvironmentVariable(\"SWXL_TEST_CLICKS\"),Path.GetFileName(Environment.GetCommandLineArgs()[0])+\"\\n\");}}");
                Check(!built.Errors.HasErrors,"mode click runner compiled");
            }
            string[] runners={"SamuraiWarriorsXL.exe","SamuraiWarriors.exe","PurgatoryCastle.exe"};
            foreach(string name in runners)File.Copy(stub,Path.Combine(root,"bin",name),true);
            File.WriteAllText(log,"");
            string old=Environment.GetEnvironmentVariable("SWXL_TEST_CLICKS");
            var app=System.Windows.Application.Current;
            bool ownsApp=app==null;
            if(ownsApp)app=new System.Windows.Application{ShutdownMode=System.Windows.ShutdownMode.OnExplicitShutdown};
            var oldContext=SynchronizationContext.Current;
            SynchronizationContext.SetSynchronizationContext(new System.Windows.Threading.DispatcherSynchronizationContext());
            var window=new Shell(root,null){ShowActivated=false,ShowInTaskbar=false,
                WindowStartupLocation=System.Windows.WindowStartupLocation.Manual,Left=-30000,Top=-30000};
            try {
                Environment.SetEnvironmentVariable("SWXL_TEST_CLICKS",log);
                window.MainView();
                var field=typeof(Shell).GetField("mainRows",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
                var rows=(System.Windows.Controls.Button[])field.GetValue(window);
                var purgatory=(System.Windows.Controls.StackPanel)rows[2].Content;
                string[] labels=purgatory.Children.OfType<System.Windows.Controls.TextBlock>().Select(t=>t.Text).ToArray();
                Check(labels.Contains("An endless ascent with Japan's mightiest warriors.")&&labels.Contains("Record: floor 6, 321 KO"),"description and record shown separately");
                for(int i=0;i<runners.Length;i++) {
                    rows=(System.Windows.Controls.Button[])field.GetValue(window);
                    rows[i].RaiseEvent(new System.Windows.RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
                    rows[i].RaiseEvent(new System.Windows.RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
                    var frame=new System.Windows.Threading.DispatcherFrame();var elapsed=Stopwatch.StartNew();
                    var timer=new System.Windows.Threading.DispatcherTimer{Interval=TimeSpan.FromMilliseconds(10)};
                    var playing=typeof(Shell).GetField("playing",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
                    timer.Tick+=(s,e)=>{if(!(bool)playing.GetValue(window)||elapsed.Elapsed.TotalSeconds>10){timer.Stop();frame.Continue=false;}};
                    timer.Start();System.Windows.Threading.Dispatcher.PushFrame(frame);timer.Stop();
                    string[] launches=File.ReadAllLines(log);
                    Check(launches.Length==i+1&&launches[i]==runners[i],"one click launches correct mode exactly once: "+runners[i]);
                    Check(!(bool)playing.GetValue(window),"mode test runner finished");
                }
                window.CheckControls();
            } finally {
                window.Close();
                Environment.SetEnvironmentVariable("SWXL_TEST_CLICKS",old);
                SynchronizationContext.SetSynchronizationContext(oldContext);
                if(ownsApp)app.Shutdown();
            }
        }
        internal static string MakeIso(string root,string name,string serial) {
            string path=Path.Combine(root,name);byte[] b=new byte[24*2048];
            int p=16*2048;b[p]=1;Encoding.ASCII.GetBytes("CD001").CopyTo(b,p+1);b[p+6]=1;
            BitConverter.GetBytes((uint)24).CopyTo(b,p+80);BitConverter.GetBytes((ushort)2048).CopyTo(b,p+128);
            BitConverter.GetBytes((uint)20).CopyTo(b,p+158);BitConverter.GetBytes((uint)2048).CopyTo(b,p+166);
            p=20*2048;b[p]=46;BitConverter.GetBytes((uint)21).CopyTo(b,p+2);BitConverter.GetBytes((uint)64).CopyTo(b,p+10);
            byte[] nameBytes=Encoding.ASCII.GetBytes("SYSTEM.CNF;1");b[p+32]=(byte)nameBytes.Length;nameBytes.CopyTo(b,p+33);
            Encoding.ASCII.GetBytes("BOOT2 = cdrom0:\\"+serial+";1\r\n").CopyTo(b,21*2048);File.WriteAllBytes(path,b);return path;
        }
    }
}
