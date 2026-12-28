using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

namespace Samurai {
    static class Entry {
        internal static string[] Args;
        internal static string Option(string name,string fallback) { int i=Array.IndexOf(Args,name);return i>=0&&i+1<Args.Length?Args[i+1]:fallback; }
        internal static bool Has(string name){return Args.Contains(name);}
        [STAThread] static int Main(string[] args) {
            Args=args;
            AppContext.SetSwitch("Switch.System.Windows.DoNotScaleForDpiChanges",false); // follow the scale of each monitor
            var startup=Stopwatch.StartNew();
            string exe=Assembly.GetExecutingAssembly().Location,root=Option("--root",Path.GetDirectoryName(exe));
            try {
                if(Has("--capture")||Has("--captura")||Has("--startup-test")||Has("--self-test")||Has("--self-test-core")) {
                    AppContext.SetSwitch("Switch.System.Windows.Media.ShouldRenderEvenWhenNoDisplayDevicesAreAvailable",true);
                    AppContext.SetSwitch("Switch.System.Windows.Media.ShouldNotRenderInNonInteractiveWindowStation",false);
                    System.Windows.Media.RenderOptions.ProcessRenderMode=System.Windows.Interop.RenderMode.SoftwareOnly;
                }
                if(Has("--show-command")||Has("--mostrar-comando")) {
                    string output=Option("--show-command",Option("--mostrar-comando",null));
                    var ini=new Ini(Path.Combine(root,"config.ini"));
                    Atomic.Text(output,Command.Build(root,Option("--play","xl"),ini).Describe());return 0;
                }
                if(Has("--self-test")){Tests.Run(Option("--self-test",root),Option("--package",exe));return 0;} // with an installed launcher
                if(Has("--self-test-core")){Tests.Run(Option("--self-test-core",root),exe,true);return 0;}
                if(Has("--update-to")) { // unattended install or update; keeps the discs that are already there
                    string log=Option("--log",null);
                    try {
                        var silent=new Install{Root=Path.GetFullPath(Option("--update-to",root)),Package=Package.Find(exe),SystemRoot=Option("--test-system",null)};
                        var given=new[]{"--sw1","--xl"}.Select(o=>Option(o,null)).Where(f=>f!=null).Select(f=>Disc.Inspect(f)).ToList(); // the two disc images, for a new installation
                        if(silent.SystemRoot!=null)Forge.TestCache=Option("--test-cache",null);
                        string zip=Option("--hd-pack",null);
                        HdPack pack=zip==null?null:HdPack.Inspect(zip); // a wrong file stops here, before anything changes
                        silent.Run(given,CancellationToken.None,(p,m)=>{},silent.SystemRoot==null?0:Int32.Parse(Option("--fail-after","0")));
                        string packProblem=null;
                        if(pack!=null)try{silent.AddPack(pack,CancellationToken.None,(p,m)=>{});}catch(Exception e){packProblem="HD PACK NOT ADDED: "+e.Message+"\r\n";}
                        if(log!=null)Atomic.Text(log,"OK\r\n"+packProblem+(pack!=null&&packProblem==null?"HD pack added\r\n":"")+String.Join("\r\n",silent.Warnings.ToArray()));
                        return packProblem==null?0:2;
                    } catch(Exception e) {if(log!=null)Atomic.Text(log,"FAILED\r\n"+e);return 1;}
                }
                if(Has("--create-hd")) { // the same as the launcher's HD Textures card, without windows
                    string log=Option("--log",null);
                    try {
                        double? minutes=HdMaker.Estimate(Path.Combine(root,HdMaker.Tools),HdMaker.Scratch(),CancellationToken.None);
                        if(minutes==null)throw new InvalidOperationException("The graphics card cannot create the HD textures.");
                        if(log!=null)Atomic.Text(log,"ESTIMATE "+minutes.Value.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+"\r\n");
                        HdMaker.Make(root,CancellationToken.None,(p,m)=>{});var clock=startup.Elapsed;
                        var add=new Install{Root=root,SystemRoot=Option("--test-system",null)};
                        add.AddMade(CancellationToken.None,(p,m)=>{},add.SystemRoot==null?0:Int32.Parse(Option("--fail-after","0")));
                        if(log!=null)Atomic.Text(log,"OK\r\nestimated "+minutes.Value.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+", took "+clock.TotalMinutes.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+" minutes, "+HdMaker.Repeated+" repeats, "+HdMaker.Plain+" plain\r\n");return 0;
                    } catch(Exception e) {if(log!=null)Atomic.Text(log,"FAILED\r\n"+e);return 1;}
                }
                if(Has("--add-hd-pack")) { // the same as the launcher's HD Texture Pack card, without windows
                    string log=Option("--log",null);
                    try {
                        var pack=HdPack.Inspect(Option("--add-hd-pack",null));
                        var add=new Install{Root=root,SystemRoot=Option("--test-system",null)};
                        add.AddPack(pack,CancellationToken.None,(p,m)=>{},add.SystemRoot==null?0:Int32.Parse(Option("--fail-after","0")));
                        if(log!=null)Atomic.Text(log,"OK\r\n");return 0;
                    } catch(Exception e) {if(log!=null)Atomic.Text(log,"FAILED\r\n"+e.Message);return 1;}
                }
                if(Has("--uninstall-test")){new Install{Root=root,SystemRoot=Option("--test-system",null)}.Uninstall(Option("--keep-settings","1")=="1");return 0;}
                if(Has("--recover-test")){new Install{Root=Option("--recover-test",root)}.Recover();return 0;}
                var app=new Application{ShutdownMode=ShutdownMode.OnMainWindowClose};
                app.DispatcherUnhandledException+=(s,e)=>{
                    e.Handled=true;
                    var w=app.MainWindow as Shell;
                    if(w!=null)w.Message("Something went wrong","Your saved games have not been removed.\n\n"+e.Exception.Message,null);
                };
                Package package=Has("--launcher")?null:Package.Find(exe);
                if(package!=null) {
                    var setup=new SetupWindow(package,Option("--test-system",null));string pictures=Option("--capture",null);app.MainWindow=setup;
                    if(pictures!=null) {
                        setup.ShowActivated=false;setup.ShowInTaskbar=false;setup.WindowStartupLocation=WindowStartupLocation.Manual;setup.Left=-30000;setup.Top=-30000;
                        setup.ContentRendered+=(s,e)=>{setup.Capture(pictures,Option("--sw1",null),Option("--xl",null));setup.Close();};
                    }
                    app.Run(setup);return 0;
                }
                var window=new Shell(root,Option("--test-system",null));
                if(Has("--startup-test")){window.ShowActivated=false;window.ShowInTaskbar=false;window.WindowStartupLocation=WindowStartupLocation.Manual;window.Left=-30000;window.Top=-30000;}
                app.MainWindow=window;
                string capture=Option("--capture",Option("--captura",null));
                if(capture!=null){
                    window.ShowActivated=false;window.ShowInTaskbar=false;window.WindowStartupLocation=WindowStartupLocation.Manual;window.Left=-30000;window.Top=-30000;
                    window.Loaded+=(s,e)=>window.Dispatcher.BeginInvoke(new Action(()=>window.Capture(capture)),DispatcherPriority.ApplicationIdle);
                    app.Run(window);return 0;
                }
                if(Has("--uninstall")) window.UninstallView();
                else window.MainView();
                if(Has("--startup-test"))window.ContentRendered+=(s,e)=>{Atomic.Text(Option("--startup-test",null),startup.Elapsed.TotalMilliseconds.ToString("0.00"));window.Close();};
                if(Has("--play"))window.Loaded+=async(s,e)=>await window.Play(Option("--play","xl"));
                app.Run(window);
                if(Has("--uninstall-confirmed") && Path.GetFileName(exe).StartsWith("SamuraiWarriors-Uninstall-",StringComparison.Ordinal) &&
                    String.Equals(Path.GetDirectoryName(exe),Path.GetFullPath(Path.GetTempPath()).TrimEnd('\\'),StringComparison.OrdinalIgnoreCase)) {
                    // Delete this private helper after Windows releases its image. No console or script file is shown.
                    Process.Start(new ProcessStartInfo("cmd.exe","/d /q /c \"ping -n 2 127.0.0.1 >nul & del /q \""+exe+"\" >nul 2>&1\""){UseShellExecute=false,CreateNoWindow=true});
                }
                return 0;
            } catch(Exception e) {
                string output=Option("--self-test",Option("--self-test-core",Option("--show-command",Option("--capture",Option("--captura",Option("--startup-test",null))))));
                if(output!=null) {
                    if(Directory.Exists(output))output=Path.Combine(output,"FAILED.txt");else output+=".error";
                    Atomic.Text(output,e.ToString());
                } else System.Windows.MessageBox.Show("Samurai Warriors could not start.\n\n"+e.Message,"Samurai Warriors",MessageBoxButton.OK,MessageBoxImage.Warning);
                return 1;
            }
        }
    }
    sealed partial class Shell : Window {
        string root,selected="xl",view="main";
        readonly string systemRoot;
        Ini ini; Grid canvas,body; StackPanel footer; TextBlock heading,subtitle;
        FontFamily titleFont; readonly Brush gold=new SolidColorBrush(Color.FromRgb(229,205,152)), white=new SolidColorBrush(Color.FromRgb(241,239,230)),muted=new SolidColorBrush(Color.FromRgb(179,183,189));
        readonly Dictionary<string,Disc> discs=new Dictionary<string,Disc>();
        CancellationTokenSource operation; bool busy,playing,capture,captureHd;
        ProgressBar progressBar; TextBlock progressText;
        Button playButton;
        Mutex gameLock;
        internal Shell(string root,string systemRoot) {
            this.root=Path.GetFullPath(root);this.systemRoot=systemRoot;
            ini=new Ini(Path.Combine(root,"config.ini"));
            Title="Samurai Warriors";InstallChrome();
            WindowStartupLocation=WindowStartupLocation.CenterScreen;Background=new SolidColorBrush(Color.FromRgb(13,16,22));
            Icon=Image("samurai.png");FontFamily=new FontFamily("Segoe UI");FontSize=15;Foreground=white;
            try {titleFont=Fonts.GetFontFamilies(new Uri("pack://application:,,,/"),"./resources/").First();}catch {titleFont=new FontFamily("Georgia");}
            InstallTheme();
            PreviewKeyDown+=async(s,e)=>{
                if(overlay!=null&&e.Key==Key.Escape){CloseOverlay();e.Handled=true;return;}
                if(busy)return;
                if(e.Key==Key.Escape){Back();e.Handled=true;}
                else if((view=="settings"||view=="controls")&&SettingsKey(e.Key)){e.Handled=true;}
                else if(view=="main"&&(e.Key==Key.Up||e.Key==Key.Down)){Choose(e.Key==Key.Up?-1:1);e.Handled=true;}
                else if(view=="main"&&e.Key==Key.Enter && !(Keyboard.FocusedElement is Button)){e.Handled=true;await Play(selected);}
            };
            Closing+=(s,e)=>{if(busy){e.Cancel=true;AskStop(true);}};
            var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(90)};
            timer.Tick+=(s,e)=>PollPad();timer.Start();
        }
        static BitmapImage Image(string name) {
            var bitmap=new BitmapImage();
            using(var s=Samurai.Resources.Open(name)){bitmap.BeginInit();bitmap.CacheOption=BitmapCacheOption.OnLoad;bitmap.StreamSource=s;bitmap.EndInit();bitmap.Freeze();}
            return bitmap;
        }
        TextBlock Text(string text,double size,Brush color) { return new TextBlock{Text=text,FontSize=Math.Max(13,size),Foreground=color,TextWrapping=TextWrapping.Wrap}; }
        TextBlock Serif(string text,double size) { var t=Text(text,size,white);t.FontFamily=titleFont;t.FontStyle=FontStyles.Italic;return t; }
        Button Button(string text,Action action) {var b=new Button{Content=text,MinWidth=122};b.Click+=(s,e)=>action();return b;}
        void Frame(string title,string detail,string page) {
            DrawFrame(title,detail,page);
        }
        internal void MainView() {
            DrawMain();
        }
        void Choose(int step){string[] games={"xl","sw1","purgatory"};selected=games[(Array.IndexOf(games,selected)+step+3)%3];MainView();}
        string Record() {
            if(capture)return ParseRecord("Record: floor 6, 321 KO");
            string path=Path.Combine(root,"data\\purgatory\\progress.txt");if(!File.Exists(path))return null;
            try{
                return ParseRecord(File.ReadAllText(path));
            }catch(IOException){return null;}
        }
        internal static string ParseRecord(string text) {
            var m=Regex.Match(text,@"^[ \t]*Record:[ \t]*(?:floor|piso)[ \t]+(\d+)[^\r\n]*?(\d+)[ \t]*KO\b",RegexOptions.IgnoreCase|RegexOptions.Multiline);
            return m.Success?"Record: floor "+m.Groups[1].Value+", "+m.Groups[2].Value+" KO":null;
        }
        string Reason(string game) {
            if(capture)return null;
            if(!File.Exists(Path.Combine(root,"discs\\"+(game=="sw1"?"SW1.iso":"SW-XL.iso"))))return game=="sw1"?"Add the Samurai Warriors USA disc to play.":"Add the Xtreme Legends USA disc to play.";
            if(game!="sw1" && (game=="purgatory" || ini["AUTO_IMPORT"]=="1") && !File.Exists(Path.Combine(root,"discs\\SW1.iso"))&&!File.Exists(Path.Combine(root,"saves\\import-sw1.dat")))
                return "Add the Samurai Warriors disc for its content, or turn that content off in Settings for XL only.";
            return null;
        }
        internal async Task Play(string game) {
            if(busy||playing)return;
            string reason=Reason(game);
            if(reason!=null){Discs();return;}
            string req=Install.Requirements();if(req!=null){Message("This PC is not supported",req,MainView);return;}
            if(Install.Busy(root)){Message("A game is already running","Close the game before starting another one.",MainView);return;}
            string identity;
            using(var sha=System.Security.Cryptography.SHA256.Create())identity=BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(root.ToUpperInvariant()))).Replace("-","");
            bool fresh;
            gameLock=new Mutex(true,"Local\\SamuraiWarriorsGame-"+identity,out fresh);
            if(!fresh){gameLock.Dispose();gameLock=null;Message("A game is already running","Return to the game, or close it before starting another one.",MainView);return;}
            Command command=Command.Build(root,game,ini);
            string log=Path.Combine(root,command.Log);
            try {
                Directory.CreateDirectory(Path.GetDirectoryName(log));Directory.CreateDirectory(Path.Combine(root,"saves"));
                CardSeed.Ensure(root,null);
                var clock=Stopwatch.StartNew();
                using(var file=new FileStream(log,FileMode.Create,FileAccess.Write,FileShare.Read))
                using(var process=new Process{StartInfo=command.StartInfo()}) {
                    process.Start();playing=true;Hide();
                    Task error=process.StandardError.BaseStream.CopyToAsync(file),output=process.StandardOutput.BaseStream.CopyToAsync(Stream.Null);
                    await Task.Run(()=>process.WaitForExit());await Task.WhenAll(error,output);
                    ini=new Ini(Path.Combine(root,"config.ini")); // F1 in the game may have changed it
                    Show();Activate();
                    if(process.ExitCode!=0&&clock.Elapsed.TotalSeconds<30)Message("The game could not start","Your saved games are safe. Try Recommended settings, or open the log to see more details.",MainView,log);
                    else MainView();
                }
            } catch(Exception e){Show();Message("The game could not start","Please make sure the installation is complete.\n\n"+e.Message,MainView,File.Exists(log)?log:null);}
            finally{playing=false;if(gameLock!=null){gameLock.ReleaseMutex();gameLock.Dispose();gameLock=null;}}
        }
        internal void Settings() {
            DrawSettings();
        }
        void SaveSettings() {
            ini.Save(Path.Combine(root,"config.ini"),false);
        }
        internal void Discs() {
            DrawDiscs();
        }
        async Task AddDiscs(string[] paths) {
            if(busy)return;busy=true;operation=new CancellationTokenSource();
            try {
                foreach(string path in paths) {
                    if(await Task.Run(()=>HdPack.LooksLikeZip(path))) {
                        var pack=await Task.Run(()=>HdPack.Inspect(path));
                        Progress(pack.Gui?"Adding the HD interface":"Adding HD textures","Your ZIP file will not be changed.");confirmStop=true;stopText=StopPack;
                        var install=new Install{Root=root,SystemRoot=systemRoot};
                        await Task.Run(()=>install.AddPack(pack,operation.Token,Report));
                        ini=new Ini(Path.Combine(root,"config.ini"));
                        continue;
                    }
                    var d=await Task.Run(()=>Disc.Inspect(path));
                    Progress("Adding your disc","Your original image will not be changed.");
                    await Task.Run(()=>d.Place(root,operation.Token,Report));
                    discs[d.Game]=d;
                }
                Discs();
            }catch(OperationCanceledException){Discs();}
            catch(Exception e){Message("This file could not be added",e.Message,()=>Discs());}
            finally{busy=false;operation.Dispose();operation=null;}
            ClosedAfterStop();
        }
        // What creating the HD textures means for this PC, before it starts.
        async void HdOffer() {
            if(!capture&&!(DiscReady("sw1")&&DiscReady("xl"))){Message("Both discs are needed","The HD textures are made from your own Samurai Warriors and Xtreme Legends discs. Add them first.",()=>Discs());return;}
            Frame("HD TEXTURES","Made on this PC, from your own discs","hd");
            var panel=new StackPanel{Width=860,HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Center};
            panel.Children.Add(Serif(HdMaker.Started(root)?"Continue where you left off":"Enlarge the original textures with AI",32));
            var about=Text("Your graphics card does all the work, so the PC may be slow and its fans louder meanwhile.\nThe result is made by AI: some details may look different from the original.\nYou can stop at any time and continue later. The game keeps working as it is until everything is ready.\nIt needs "+Disc.Size(HdMaker.Space)+" of free space.",17,white);about.Margin=new Thickness(0,20,0,24);panel.Children.Add(about);
            var time=Serif(capture?"Estimated time on this PC: about 25 minutes":"Testing your graphics card...",24);time.Foreground=gold;panel.Children.Add(time);body.Children.Add(panel);
            var stop=new CancellationTokenSource();var create=Button("Create",()=>{stop.Cancel();CreateHd();});footer.Children.Add(create);footer.Children.Add(Button("Back",()=>{stop.Cancel();Discs();}));
            if(capture)return;
            create.IsEnabled=false;double? minutes=null;
            try{minutes=await Task.Run(()=>HdMaker.Estimate(Path.Combine(root,HdMaker.Tools),HdMaker.Scratch(),stop.Token));}catch(OperationCanceledException){return;}catch(Exception){}
            if(stop.IsCancellationRequested)return;
            create.IsEnabled=minutes!=null;time.Text=minutes==null?"This PC's graphics card cannot create them: it needs Vulkan. Updating its driver may help.":"Estimated time on this PC: "+HdMaker.Say(minutes.Value)+(HdMaker.Started(root)?" in total":"");
            if(minutes!=null)create.Focus();
        }
        async void CreateHd() {
            if(busy)return;busy=true;operation=new CancellationTokenSource();
            Progress("Creating HD textures","You can use the PC meanwhile, though it may be slow.");confirmStop=true;stopText=StopMade;
            try {
                var install=new Install{Root=root,SystemRoot=systemRoot};var token=operation.Token;
                await Task.Run(()=>{HdMaker.Make(root,token,(p,s)=>Report(.97*p,s));install.AddMade(token,(p,s)=>Report(.97+.03*p,s));});
                ini=new Ini(Path.Combine(root,"config.ini"));Discs();
            }catch(OperationCanceledException){Discs();}
            catch(Exception e){Message("The HD textures could not be created",e.Message,()=>Discs());}
            finally{busy=false;operation.Dispose();operation=null;}
            ClosedAfterStop();
        }
        async Task SearchDiscs() {
            if(busy)return;busy=true;operation=new CancellationTokenSource();
            Progress("Finding your files","Checking Downloads, Desktop, Documents, the game folder and DVD drives.");
            var found=new List<string>();bool packFound=false,guiFound=false;
            try{
                var token=operation.Token;
                await Task.Run(()=>{
                    foreach(string dir in Disc.SearchFolders(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location))) {
                        token.ThrowIfCancellationRequested();
                        string[] files;try{files=Directory.GetFiles(dir,"*.iso",SearchOption.TopDirectoryOnly);}catch(UnauthorizedAccessException){continue;}catch(IOException){continue;}
                        foreach(string file in files){token.ThrowIfCancellationRequested();try{Disc d=Disc.Inspect(file);if(!discs.ContainsKey(d.Game)){discs[d.Game]=d;found.Add(file);}}catch(InvalidDataException){}catch(IOException){}catch(UnauthorizedAccessException){}}
                        if((DiscReady("hd")||packFound)&&(GuiReady||guiFound))continue;
                        try{files=Directory.GetFiles(dir,"*.zip",SearchOption.TopDirectoryOnly);}catch(UnauthorizedAccessException){continue;}catch(IOException){continue;}
                        foreach(string file in files) {
                            token.ThrowIfCancellationRequested();
                            try{var p=HdPack.Inspect(file);if(p.Gui?GuiReady||guiFound:DiscReady("hd")||packFound)continue;if(p.Gui)guiFound=true;else packFound=true;found.Add(file);}catch(InvalidDataException){}catch(IOException){}catch(UnauthorizedAccessException){}
                        }
                    }
                    foreach(var drive in DriveInfo.GetDrives().Where(d=>d.DriveType==DriveType.CDRom)) {
                        token.ThrowIfCancellationRequested();
                        try {
                            if(!drive.IsReady)continue;
                            string device=@"\\.\"+drive.Name.TrimEnd('\\');
                            var disc=Disc.Inspect(device);
                            if(!discs.ContainsKey(disc.Game)){discs[disc.Game]=disc;found.Add(device);}
                        }catch(IOException){}catch(UnauthorizedAccessException){}
                    }
                });
                busy=false;
                if(found.Count>0)await AddDiscs(found.ToArray());
                else{Discs();subtitle.Text="Nothing new was found. Choose your files below.";}
            }catch(OperationCanceledException){Discs();}
            catch(Exception e){Message("The search could not finish",e.Message,()=>Discs());}
            finally{busy=false;if(operation!=null){operation.Dispose();operation=null;}}
            ClosedAfterStop();
        }
        internal void Progress(string title,string detail) {
            Frame(title,detail,"progress");confirmStop=false;closeWhenStopped=false;
            var panel=new StackPanel{Width=800,HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Center};
            panel.Children.Add(Serif("One moment...",32));
            progressBar=new ProgressBar{Minimum=0,Maximum=100,Height=17,Value=capture?57:0,Margin=new Thickness(0,30,0,20),Foreground=new SolidColorBrush(Color.FromRgb(60,123,206)),Background=new SolidColorBrush(Color.FromRgb(29,39,54))};panel.Children.Add(progressBar);
            progressText=Text(capture?"Installing files...":"Preparing files...",15,muted);panel.Children.Add(progressText);
            panel.Children.Add(Text("Your saved games are kept safe. An interrupted update can be resumed.",14,muted));body.Children.Add(panel);
            footer.Children.Add(Button("Cancel",()=>AskStop(false)));
        }
        void Report(double amount,string text) {Dispatcher.Invoke(()=>{if(progressBar!=null)progressBar.Value=amount*100;if(progressText!=null)progressText.Text=text;});}
        internal void UninstallView() {
            Frame("Uninstall Samurai Warriors","Only files placed by Setup are removed. Your own files are never deleted blindly.","uninstall");
            var panel=new StackPanel{Width=800,HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Center};
            panel.Children.Add(Serif("Leave the battlefield?",34));
            panel.Children.Add(Text("Your disc images, saved games and backups are yours. They will stay on this PC.\nFiles changed since installation are kept too.",17,white));
            var keep=new CheckBox{Content="Keep my settings and installed cache files",IsChecked=true,Foreground=white,FontSize=17,Margin=new Thickness(0,28,0,0)};panel.Children.Add(keep);body.Children.Add(panel);
            Action<bool> remove=keepSettings=>{
                try {
                    var install=new Install{Root=root,SystemRoot=systemRoot};var left=install.Uninstall(keepSettings);
                    Message("Samurai Warriors was uninstalled","Your saved games and disc images were kept.\n"+(left.Count>0?"Changed files were kept in the game folder.":"You can close this window now."),Close);
                }catch(Exception e){Message("Uninstall could not finish",e.Message,UninstallView);}
            };
            if(Entry.Has("--uninstall-confirmed"))Loaded+=(s,e)=>remove(Entry.Option("--keep-settings","1")=="1");
            footer.Children.Add(Button("Uninstall",()=>{
                try{
                    // A temporary helper lets Windows remove the installed executable too.
                    string running=Assembly.GetExecutingAssembly().Location;
                    if(!Entry.Has("--uninstall-root")&&systemRoot==null) {
                        string temp=Path.Combine(Path.GetTempPath(),"SamuraiWarriors-Uninstall-"+Guid.NewGuid().ToString("N")+".exe");
                        File.Copy(running,temp);
                        string flags="--uninstall --uninstall-confirmed --keep-settings "+(keep.IsChecked==true?"1":"0")+" --uninstall-root "+Command.Quote(root)+" --root "+Command.Quote(root);
                        Process.Start(new ProcessStartInfo(temp,flags){UseShellExecute=false,CreateNoWindow=true});
                        Close();return;
                    }
                    remove(keep.IsChecked==true);
                }catch(Exception e){Message("Uninstall could not finish",e.Message,UninstallView);}
            }));footer.Children.Add(Button("Cancel",Close));
        }
        internal void Message(string title,string message,Action back,string log=null) {
            Frame(title,"Samurai Warriors","message");
            var text=Text(message,19,white);text.MaxWidth=800;text.HorizontalAlignment=HorizontalAlignment.Left;text.VerticalAlignment=VerticalAlignment.Center;body.Children.Add(text);
            if(log!=null)footer.Children.Add(Button("Open log",()=>Process.Start(new ProcessStartInfo(log){UseShellExecute=true})));
            footer.Children.Add(Button("Back",back??MainView));
        }
        void Back(){if(view=="controls"){DrawSettings();return;}if(view=="hd"){Discs();return;}if(view=="settings"){ini=new Ini(Path.Combine(root,"config.ini"));MainView();return;}if(view=="main")Close();else MainView();}
        internal void Capture(string folderPath) {
            Directory.CreateDirectory(folderPath);capture=true;
            ShowActivated=false;ShowInTaskbar=false;WindowStartupLocation=WindowStartupLocation.Manual;
            Left=-30000;Top=-30000;Show();
            var views=new Dictionary<string,Action>{
                {"01-main-xl",()=>{selected="xl";MainView();}},{"02-main-sw1",()=>{selected="sw1";MainView();}},{"03-main-purgatory",()=>{selected="purgatory";MainView();}},
                {"04-settings",()=>{captureHd=true;settingsPage=0;settingIndex=1;Settings();}},{"04a-settings-game",()=>{settingsPage=1;settingIndex=2;Settings();}},{"04b-settings-no-pack",()=>{captureHd=false;settingsPage=0;settingIndex=6;Settings();}},
                {"04c-controls",()=>{settingIndex=0;DrawControls();}},{"04d-controls-keyboard-p2",()=>{ini["KEYBOARD_PLAYER"]="2";DrawControls();}},
                {"04e-controls-swapped",()=>{ini["KEYBOARD_PLAYER"]="1";ini["FIRST_CONTROLLER_PLAYER"]="2";DrawControls();}},
                {"05-discs",()=>{settingIndex=0;captureHd=false;Discs();}},{"05b-discs-hd-ready",()=>{captureHd=true;Discs();}},
                {"05c-hd-offer",HdOffer},{"08-adding-pack",()=>Progress("Adding HD textures","Your ZIP file will not be changed.")},
                {"08b-stop",()=>{Progress("Adding HD textures","Your ZIP file will not be changed.");stopText=StopPack;operation=new CancellationTokenSource();AskStop(true);operation=null;}},{"13-wrong-zip",()=>Message("This file could not be added","This ZIP file is not the Samurai Warriors HD Pack. Choose the original ZIP, without unpacking or repacking it.",()=>Discs())},{"10-uninstall",UninstallView},{"11-error",()=>Message("The game could not start","Your saved games are safe. Try Recommended settings, or open the log to see more details.",MainView,"example.log")},
                {"12-main-missing",()=>{capture=false;MainView();capture=true;}}
            };
            foreach(var pair in views)foreach(double scale in new[]{1.0,1.5}) {
                pair.Value();
                UpdateLayout();
                shellGrid.Measure(new Size(CanvasWidth,CanvasHeight));shellGrid.Arrange(new Rect(0,0,CanvasWidth,CanvasHeight));shellGrid.UpdateLayout();
                var frame=new DispatcherFrame();
                Dispatcher.BeginInvoke(new Action(()=>frame.Continue=false),DispatcherPriority.Background);
                Dispatcher.PushFrame(frame);
                var visual=new DrawingVisual();
                using(var drawing=visual.RenderOpen())drawing.DrawRectangle(new VisualBrush(shellGrid){Stretch=Stretch.Fill,ViewboxUnits=BrushMappingMode.Absolute,Viewbox=new Rect(0,0,CanvasWidth,CanvasHeight)},null,new Rect(0,0,CanvasWidth,CanvasHeight));
                var bitmap=new RenderTargetBitmap((int)(CanvasWidth*scale),(int)(CanvasHeight*scale),96*scale,96*scale,PixelFormats.Pbgra32);bitmap.Render(visual);
                var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(bitmap));
                using(var f=File.Create(Path.Combine(folderPath,pair.Key+"-"+(int)(scale*100)+".png")))encoder.Save(f);
                CheckLayout(body,pair.Key);
            }
            Atomic.Text(Path.Combine(folderPath,"layout-check.txt"),String.Join("\r\n",layoutWarnings.DefaultIfEmpty("PASS: no clipped text blocks detected at 100% or 150%.")));
            Atomic.Text(Path.Combine(folderPath,"font.txt"),titleFont.Source);
            Atomic.Text(Path.Combine(folderPath,"render-debug.txt"),"Canvas visible: "+canvas.IsVisible+"; size: "+canvas.RenderSize+"; visibility: "+canvas.Visibility+"; opacity: "+canvas.Opacity+"; tier: "+RenderCapability.Tier+"; child visible: "+((UIElement)canvas.Children[0]).IsVisible);
            ini=new Ini("");settingsPage=0;DrawSettings();settingIndex=0;
            var originalLines=ini.Lines;var originalEncoding=ini.Encoding;
            ini["INTERNAL_RESOLUTION"]="4";RecommendSettings();
            if(ini["INTERNAL_RESOLUTION"]!="2"||!Object.ReferenceEquals(originalLines,ini.Lines)||!Object.ReferenceEquals(originalEncoding,ini.Encoding))throw new InvalidOperationException("Recommended settings lost config metadata.");
            SettingsKey(Key.Down);SettingsKey(Key.Left);
            if(settingIndex!=1||ini["ASPECT"]!="4:3")throw new InvalidOperationException("Settings keyboard navigation check failed.");
            SettingsKey(Key.PageDown);SettingsKey(Key.Down);SettingsKey(Key.Down);SettingsKey(Key.Right);
            if(ini["CAMERA_SPEED"]!="6"||settingValues[2].Text!="6")throw new InvalidOperationException("Camera speed slider check failed.");
            int import=Array.FindIndex(settings,s=>s.Key=="AUTO_IMPORT");CycleSetting(import,1);
            var off=Command.Build(root,"xl",ini);
            if(ini["AUTO_IMPORT"]!="0"||off.Env["PS2_IMPORT_FORGET"]!="1")throw new InvalidOperationException("IMPORT toggle check failed.");
            CycleSetting(import,1);
            if(Command.Build(root,"xl",ini).Env.ContainsKey("PS2_IMPORT_FORGET"))throw new InvalidOperationException("IMPORT enable check failed.");
            Atomic.Text(Path.Combine(folderPath,"interaction-check.txt"),"PASS: settings up/down, left/right, value cycling, Recommended preserves config metadata, and IMPORT On/Off environment.");
            Close();
        }
        internal void CheckControls() {
            Action<bool,string> check=(ok,message)=>{if(!ok)throw new InvalidOperationException("Controls: "+message);};
            ini=new Ini("");settingsPage=0;Settings();UpdateLayout();
            settingIndex=settings.Length-1;settingButtons[settingIndex].Focus();SettingsKey(Key.Down);
            check(Keyboard.FocusedElement==footer.Children[0],"down reaches footer");
            SettingsKey(Key.Right);SettingsKey(Key.Right);
            var controls=Keyboard.FocusedElement as Button;
            check(controls!=null&&Object.Equals(controls.Content,"Controllers"),"controller can reach Controls");
            controls.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
            check(view=="controls"&&settingValues[0].Text=="Controller 1"&&settingValues[1].Text=="Controller 2","default controller assignment");
            CycleSetting(0,1);
            check(settingValues[0].Text=="Controller 2"&&settingValues[1].Text=="Controller 1","changing player 1 swaps both rows");
            CycleSetting(1,1);
            check(settingValues[0].Text=="Controller 1"&&settingValues[1].Text=="Controller 2","changing player 2 swaps both rows");
            CycleSetting(2,1);
            check(ini["KEYBOARD_PLAYER"]=="2"&&controlSummary.Text.Contains("Player 2: Controller 2 + Keyboard & Mouse"),"keyboard player 2 summary");
            CycleSetting(0,1);SaveSettings();
            var saved=new Ini(Path.Combine(root,"config.ini"));
            check(saved["KEYBOARD_PLAYER"]=="2"&&saved["FIRST_CONTROLLER_PLAYER"]=="2","assignments saved");
            Back();RecommendSettings();
            check(ini["KEYBOARD_PLAYER"]=="2"&&ini["FIRST_CONTROLLER_PLAYER"]=="2","Recommended preserves player assignments");
            settingIndex=0;DrawControls();CycleSetting(2,1);
            check(ini["KEYBOARD_PLAYER"]=="0"&&!controlSummary.Text.Contains("+ Keyboard"),"keyboard can be disabled");
            Back();Back();
            check(view=="main"&&ini["KEYBOARD_PLAYER"]=="2","Settings Back discards unsaved controls");
        }
        readonly HashSet<string> layoutWarnings=new HashSet<string>();
        void CheckLayout(DependencyObject parent,string name) {
            for(int i=0;i<VisualTreeHelper.GetChildrenCount(parent);i++){
                DependencyObject child=VisualTreeHelper.GetChild(parent,i);TextBlock t=child as TextBlock;
                if(t!=null && t.ActualHeight>0) {
                    var formatted=new FormattedText(t.Text,System.Globalization.CultureInfo.CurrentUICulture,FlowDirection.LeftToRight,new Typeface(t.FontFamily,t.FontStyle,t.FontWeight,t.FontStretch),t.FontSize,t.Foreground,1.0);
                    formatted.MaxTextWidth=Math.Max(1,t.ActualWidth);
                    if(formatted.Height>t.ActualHeight+2)layoutWarnings.Add(name+": possible clipped text: "+t.Text);
                    Point p=t.TranslatePoint(new Point(0,0),canvas);
                    if(p.Y+t.ActualHeight>body.TranslatePoint(new Point(0,0),canvas).Y+body.ActualHeight+2)layoutWarnings.Add(name+": text reaches footer: "+t.Text);
                }
                CheckLayout(child,name);
            }
        }
        [StructLayout(LayoutKind.Sequential)]struct PadState { public uint Packet;public ushort Buttons;public byte LT,RT;public short LX,LY,RX,RY; }
        [DllImport("xinput1_4.dll",EntryPoint="XInputGetState")]static extern uint GetPad(uint id,out PadState state);
        ushort previous;DateTime repeat;bool padMissing;
        async void PollPad() {
            if(!IsActive||busy||playing||capture||padMissing)return;
            try {
                PadState state=new PadState();bool connected=false;
                for(uint i=0;i<4;i++)if(GetPad(i,out state)==0){connected=true;break;}
                if(!connected){previous=0;return;}
                ushort buttons=state.Buttons;
                if(state.LY>18000)buttons|=1;else if(state.LY< -18000)buttons|=2;
                if(state.LX< -18000)buttons|=4;else if(state.LX>18000)buttons|=8;
                ushort pressed=(ushort)(buttons&~previous);
                if(buttons==previous&&DateTime.UtcNow>repeat){pressed=(ushort)(buttons&15);repeat=DateTime.UtcNow.AddMilliseconds(150);}
                else if(buttons!=previous)repeat=DateTime.UtcNow.AddMilliseconds(450);
                previous=buttons;
                if(view=="main") {
                    if((pressed&3)!=0)Choose((pressed&1)!=0?-1:1);
                    if((pressed&0x1010)!=0){await Play(selected);return;}
                    if((pressed&0x4000)!=0){Settings();return;}
                    if((pressed&0x8000)!=0){Discs();return;}
                    if((pressed&0x2000)!=0)Back();
                    return;
                }
                if(view=="settings"||view=="controls") {
                    if((pressed&0x300)!=0){SettingsKey((pressed&0x100)!=0?Key.PageUp:Key.PageDown);return;}  // LB, RB
                    if((pressed&3)!=0)SettingsKey((pressed&1)!=0?Key.Up:Key.Down);
                    if((pressed&12)!=0)SettingsKey((pressed&4)!=0?Key.Left:Key.Right);
                    if((pressed&0x1000)!=0) {
                        var focused=Keyboard.FocusedElement as Button;
                        if(focused!=null&&footer.Children.Contains(focused))focused.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
                        else CycleSetting(settingIndex,1);
                    }
                    if((pressed&0x2000)!=0)Back();
                    return;
                }
                var current=Keyboard.FocusedElement as UIElement;
                if((pressed&3)!=0){if(current==null)MoveFocus(new TraversalRequest(FocusNavigationDirection.First));else current.MoveFocus(new TraversalRequest((pressed&1)!=0?FocusNavigationDirection.Previous:FocusNavigationDirection.Next));}
                var combo=Keyboard.FocusedElement as ComboBox;
                if(combo!=null&&(pressed&12)!=0)combo.SelectedIndex=(combo.SelectedIndex+((pressed&8)!=0?1:combo.Items.Count-1))%combo.Items.Count;
                if((pressed&0x1000)!=0) {
                    var button=Keyboard.FocusedElement as Button;var check=Keyboard.FocusedElement as CheckBox;
                    if(button!=null)button.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
                    else if(check!=null)check.IsChecked=check.IsChecked!=true;
                    else if(combo!=null)combo.SelectedIndex=(combo.SelectedIndex+1)%combo.Items.Count;
                    else MoveFocus(new TraversalRequest(FocusNavigationDirection.First));
                }
                if((pressed&0x2000)!=0)Back();
                if((pressed&0x10)!=0&&view=="main"&&playButton.IsEnabled)playButton.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent));
            }catch(DllNotFoundException){padMissing=true;}catch(EntryPointNotFoundException){padMissing=true;}
        }
    }
}
