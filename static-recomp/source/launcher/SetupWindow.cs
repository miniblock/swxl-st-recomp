using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;
using Microsoft.Win32;
using Path=System.IO.Path;

namespace Samurai {
    // Setup: one window. The two discs, the folder and the button. Nothing in it comes from the games.
    sealed class SetupWindow : Window {
        static readonly Color Ink=Color.FromRgb(17,19,24),Panel=Color.FromRgb(27,30,38),Line=Color.FromRgb(58,63,76),Red=Color.FromRgb(176,42,48),Paper=Color.FromRgb(240,238,232),Ash=Color.FromRgb(160,165,176),Good=Color.FromRgb(150,205,140),Gold=Color.FromRgb(226,196,128),Bad=Color.FromRgb(240,140,130);
        sealed class Row { internal TextBox Box; internal TextBlock State; internal Button Browse; }
        readonly Package package; readonly string systemRoot; readonly Dictionary<string,Row> rows=new Dictionary<string,Row>();
        readonly Dictionary<string,Disc> discs=new Dictionary<string,Disc>();
        TextBox folder; TextBlock space,status; Button browseFolder,main,close; ProgressBar bar;
        CheckBox hd; TextBlock hdState; double? hdMinutes; Task measuring; CancellationTokenSource measure; bool making;
        const string HdAbout="Enlarges the original textures with AI, using this PC's graphics card. It takes a while. You can also do it later, in the launcher.";
        CancellationTokenSource operation; bool closing; string installed;
        internal SetupWindow(Package package,string systemRoot) {
            this.package=package;this.systemRoot=systemRoot;
            Title="Samurai Warriors Setup";Width=720;SizeToContent=SizeToContent.Height;ResizeMode=ResizeMode.CanMinimize;WindowStartupLocation=WindowStartupLocation.CenterScreen;
            Background=new SolidColorBrush(Ink);Foreground=new SolidColorBrush(Paper);FontFamily=new FontFamily("Segoe UI");FontSize=14;UseLayoutRounding=true;AllowDrop=true;Icon=Badge(64);
            var all=new StackPanel{Margin=new Thickness(28,22,28,24)};
            var top=new DockPanel{Margin=new Thickness(0,0,0,18)};
            var badge=new Image{Source=Badge(96),Width=48,Height=48,Margin=new Thickness(0,0,16,0)};DockPanel.SetDock(badge,Dock.Left);top.Children.Add(badge);
            var name=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
            name.Children.Add(new TextBlock{Text="Samurai Warriors",FontSize=25,FontWeight=FontWeights.SemiBold});
            name.Children.Add(Small("Setup "+AppVersion.Number+"  -  builds the games on this PC from your own discs",Ash));
            top.Children.Add(name);all.Children.Add(top);
            all.Children.Add(DiscRow("sw1","Samurai Warriors disc (ISO)","USA, SLUS_208.78"));
            all.Children.Add(DiscRow("xl","Samurai Warriors: Xtreme Legends disc (ISO)","USA, SLUS_210.80"));
            string found=SystemEntries.Installed();
            folder=Field("Install folder");folder.Text=found??Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs\\Samurai Warriors");
            browseFolder=Flat("Browse...",ChooseFolder,"Browse for the install folder");
            all.Children.Add(Group("Install folder",folder,browseFolder,space=Small("",Ash)));
            folder.TextChanged+=(s,e)=>FolderChanged();
            hd=new CheckBox{Content="Create HD textures",Foreground=new SolidColorBrush(Paper),FontWeight=FontWeights.SemiBold,VerticalContentAlignment=VerticalAlignment.Center,Cursor=Cursors.Hand};hd.Checked+=(s,e)=>Measure_();hd.Unchecked+=(s,e)=>{if(measure!=null)measure.Cancel();Say(hdState,HdAbout,Ash);FolderChanged();};
            hdState=Small(HdAbout,Ash);hdState.Margin=new Thickness(20,3,0,4);all.Children.Add(hd);all.Children.Add(hdState);
            bar=new ProgressBar{Height=6,Maximum=1,Margin=new Thickness(0,10,0,0),Foreground=new SolidColorBrush(Red),Background=new SolidColorBrush(Panel),BorderThickness=new Thickness(0),Visibility=Visibility.Hidden};all.Children.Add(bar);
            var foot=new DockPanel{Margin=new Thickness(0,12,0,0)};
            main=Flat("Install",()=>{if(operation!=null)Stop();else if(installed!=null)Start();else Install_();},"Install");main.Background=new SolidColorBrush(Red);main.MinWidth=130;main.IsDefault=true;DockPanel.SetDock(main,Dock.Right);foot.Children.Add(main);
            close=Flat("Close",Close,"Close");close.Margin=new Thickness(0,0,10,0);DockPanel.SetDock(close,Dock.Right);foot.Children.Add(close);
            status=Small("",Ash);status.VerticalAlignment=VerticalAlignment.Center;status.Margin=new Thickness(0,0,16,0);System.Windows.Automation.AutomationProperties.SetLiveSetting(status,System.Windows.Automation.AutomationLiveSetting.Polite);foot.Children.Add(status);
            all.Children.Add(foot);Content=all;
            DragOver+=(s,e)=>{e.Effects=operation==null&&installed==null&&e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
            Drop+=async(s,e)=>{if(operation==null&&installed==null&&e.Data.GetDataPresent(DataFormats.FileDrop))foreach(string f in (string[])e.Data.GetData(DataFormats.FileDrop))await Take(f,null);};
            Closing+=(s,e)=>{if(operation==null&&measuring!=null){measure.Cancel();try{measuring.Wait(3000);}catch(AggregateException){}}if(operation!=null){e.Cancel=true;if(!closing&&MessageBox.Show(this,making?"Stop creating the HD textures?\n\nThe game is already installed. You can continue later, with Add Discs in the launcher.":"Stop the installation?\n\nNothing will be left half done.","Samurai Warriors Setup",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)==MessageBoxResult.Yes&&operation!=null){closing=true;Stop();}}};
            FolderChanged();
        }
        // A badge drawn here: a red seal with a blade across it.
        static ImageSource Badge(int size) {
            var v=new DrawingVisual();
            using(var d=v.RenderOpen()) {
                double k=size/64.0;d.PushTransform(new ScaleTransform(k,k));
                d.DrawRoundedRectangle(new SolidColorBrush(Red),null,new Rect(2,2,60,60),12,12);
                var blade=Geometry.Parse("M 14,51 C 30,43 43,30 51,12 C 49,31 37,46 18,55 Z");d.DrawGeometry(new SolidColorBrush(Paper),null,blade);
                d.DrawLine(new Pen(new SolidColorBrush(Ink),4){StartLineCap=PenLineCap.Round,EndLineCap=PenLineCap.Round},new Point(15,43),new Point(25,55));
                d.Pop();
            }
            var b=new RenderTargetBitmap(size,size,96,96,PixelFormats.Pbgra32);b.Render(v);b.Freeze();return b;
        }
        static TextBlock Small(string text,Color color){return new TextBlock{Text=text,FontSize=12.5,Foreground=new SolidColorBrush(color),TextWrapping=TextWrapping.Wrap};}
        static TextBox Field(string label) {
            var b=new TextBox{Padding=new Thickness(9,7,9,7),Background=new SolidColorBrush(Panel),Foreground=new SolidColorBrush(Paper),CaretBrush=new SolidColorBrush(Paper),BorderBrush=new SolidColorBrush(Line),VerticalContentAlignment=VerticalAlignment.Center};
            System.Windows.Automation.AutomationProperties.SetName(b,label);return b;
        }
        static Button Flat(string text,Action action,string label) {
            var b=new Button{Content=text,Padding=new Thickness(16,7,16,8),Foreground=new SolidColorBrush(Paper),Background=new SolidColorBrush(Color.FromRgb(48,53,66)),BorderBrush=new SolidColorBrush(Line),Cursor=Cursors.Hand};
            var border=new FrameworkElementFactory(typeof(Border),"b");
            border.SetValue(Border.BackgroundProperty,new TemplateBindingExtension(BackgroundProperty));border.SetValue(Border.BorderBrushProperty,new TemplateBindingExtension(BorderBrushProperty));
            border.SetValue(Border.BorderThicknessProperty,new Thickness(1));border.SetValue(Border.CornerRadiusProperty,new CornerRadius(3));
            var inner=new FrameworkElementFactory(typeof(ContentPresenter));inner.SetValue(MarginProperty,new TemplateBindingExtension(PaddingProperty));inner.SetValue(HorizontalAlignmentProperty,HorizontalAlignment.Center);inner.SetValue(VerticalAlignmentProperty,VerticalAlignment.Center);border.AppendChild(inner);
            var t=new ControlTemplate(typeof(Button)){VisualTree=border};
            foreach(var p in new[]{IsMouseOverProperty,IsKeyboardFocusedProperty}){var g=new Trigger{Property=p,Value=true};g.Setters.Add(new Setter(Border.BorderBrushProperty,new SolidColorBrush(Paper),"b"));t.Triggers.Add(g);}
            var off=new Trigger{Property=IsEnabledProperty,Value=false};off.Setters.Add(new Setter(OpacityProperty,.45));t.Triggers.Add(off);
            b.Template=t;b.Click+=(s,e)=>action();System.Windows.Automation.AutomationProperties.SetName(b,label);return b;
        }
        static UIElement Group(string label,TextBox box,Button button,TextBlock state) {
            var p=new StackPanel{Margin=new Thickness(0,0,0,14)};
            p.Children.Add(new TextBlock{Text=label,FontWeight=FontWeights.SemiBold,Margin=new Thickness(0,0,0,5)});
            var line=new DockPanel();button.Margin=new Thickness(8,0,0,0);DockPanel.SetDock(button,Dock.Right);line.Children.Add(button);line.Children.Add(box);p.Children.Add(line);
            state.Margin=new Thickness(1,4,0,0);p.Children.Add(state);return p;
        }
        UIElement DiscRow(string id,string label,string hint) {
            var r=new Row{Box=Field(label),State=Small(hint,Ash)};rows[id]=r;
            r.Browse=Flat("Browse...",async()=>{
                var d=new OpenFileDialog{Title=label,Filter="Disc images (*.iso)|*.iso|All files (*.*)|*.*"};
                if(d.ShowDialog(this)==true)await Take(d.FileName,id);
            },"Browse for the "+label);
            r.Box.LostKeyboardFocus+=async(s,e)=>{string t=r.Box.Text.Trim().Trim('"');if(operation==null&&t.Length>0&&(!discs.ContainsKey(id)||discs[id].FileName!=t))await Take(t,id);};
            return Group(label,r.Box,r.Browse,r.State);
        }
        static string Called(string id){return id=="xl"?"Xtreme Legends":"Samurai Warriors";}
        // A disc is known by its contents: one chosen in the other's place goes to its own.
        internal async Task Take(string file,string asked) {
            try {
                var d=await Task.Run(()=>Disc.Inspect(file));
                discs[d.Game]=d;var r=rows[d.Game];r.Box.Text=d.FileName;Say(r.State,"Disc recognized",Good);
                if(asked!=null&&asked!=d.Game){var other=rows[asked];if(!discs.ContainsKey(asked)){other.Box.Text="";Say(other.State,"That was the "+Called(d.Game)+" disc: it is in its place now. Choose the "+Called(asked)+" disc here.",Ash);}else other.Box.Text=discs[asked].FileName;}
            }catch(Exception e){
                if(asked==null){Say(status,Path.GetFileName(file)+": "+e.Message,Bad);return;}
                discs.Remove(asked);rows[asked].Box.Text=file;Say(rows[asked].State,e.Message,Bad);
            }
            FolderChanged();
        }
        static void Say(TextBlock t,string text,Color color){t.Text=text;t.Foreground=new SolidColorBrush(color);}
        void ChooseFolder() {
            using(var d=new System.Windows.Forms.FolderBrowserDialog{Description="Choose the folder for Samurai Warriors",SelectedPath=folder.Text})
                if(d.ShowDialog()==System.Windows.Forms.DialogResult.OK) {
                    string p=d.SelectedPath;
                    // a folder with other things in it gets one of its own for the game
                    if(!Install.Existing(p)&&(Path.GetPathRoot(p)==p||Directory.EnumerateFileSystemEntries(p).Any()))p=Path.Combine(p,"Samurai Warriors");
                    folder.Text=p;
                }
        }
        // A short trial tells how long this graphics card needs, or that it cannot do it.
        async void Measure_() {
            if(hdMinutes!=null){HdTime();FolderChanged();return;}
            if(capture)return;
            var stop=measure=new CancellationTokenSource();string dir=HdMaker.Scratch();Say(hdState,"Testing your graphics card...",Ash);double? minutes=null;
            var work=Task.Run(()=>{
                try {
                    using(var z=package.Open())foreach(var e in z.Entries.Where(e=>e.FullName.StartsWith("bin/upscaler/"))) {
                        stop.Token.ThrowIfCancellationRequested();string f=SafePath.Under(dir,e.FullName.Replace('/','\\'));Directory.CreateDirectory(Path.GetDirectoryName(f));
                        using(var from=e.Open())using(var to=File.Create(f))from.CopyTo(to);
                    }
                    return HdMaker.Estimate(Path.Combine(dir,HdMaker.Tools),Path.Combine(dir,"trial"),stop.Token);
                }finally{try{Directory.Delete(dir,true);}catch(IOException){}catch(UnauthorizedAccessException){}}
            });
            measuring=work;FolderChanged();
            try{minutes=await work;}catch(Exception){}
            if(measuring==work)measuring=null;
            if(stop.IsCancellationRequested){FolderChanged();return;}
            hdMinutes=minutes;if(minutes==null){hd.IsChecked=false;hd.IsEnabled=false;Say(hdState,"This PC's graphics card cannot create them: it needs Vulkan. The game works without them.",Bad);}else HdTime();
            FolderChanged();
        }
        void HdTime(){Say(hdState,"Estimated time on this PC: "+HdMaker.Say(hdMinutes.Value)+", after building the games. They are enlarged with AI on your graphics card, so the PC may be slow meanwhile. If you stop, you can continue later in the launcher.",Gold);}
        bool ready,capture,hdKept;
        long Need(string root) {
            var i=new Install{Root=root,Package=package};return i.Required(discs.Values)+(hd.IsChecked==true?HdMaker.Space:0);
        }
        void FolderChanged() {
            ready=false;bool update=false;
            try {
                string root=Path.GetFullPath(folder.Text.Trim());update=Install.Existing(root);
                bool have=HdPack.Installed(root);if(have&&hd.IsEnabled){hd.IsEnabled=false;hd.IsChecked=false;Say(hdState,"HD textures are already in this installation. They are kept.",Ash);hdKept=true;}else if(!have&&hdKept){hdKept=false;hd.IsEnabled=true;Say(hdState,HdAbout,Ash);}
                foreach(string id in new[]{"sw1","xl"}) { // the discs of an installation are used again
                    string own=Path.Combine(root,"discs\\"+(id=="xl"?"SW-XL.iso":"SW1.iso"));if(!File.Exists(own))own=Path.Combine(root,"discos\\"+Path.GetFileName(own));
                    if(!discs.ContainsKey(id)&&File.Exists(own))try{var d=Disc.Inspect(own);if(d.Game==id){discs[id]=d;rows[id].Box.Text=own;Say(rows[id].State,"Disc recognized (already in this installation)",Good);}}catch(Exception){}
                }
                if(Path.GetPathRoot(root)==root)Say(space,"Choose a folder, not the root of a drive.",Bad);
                else if(!update&&Directory.Exists(root)&&Directory.EnumerateFileSystemEntries(root).Any(f=>Path.GetFileName(f)!=".setup-work"))Say(space,"This folder already contains other files. Choose an empty or new folder.",Bad);
                else {
                    long need=Need(root),free=Install.Free(root);
                    if(free<need)Say(space,"Not enough space: "+Disc.Size(need)+" needed, "+Disc.Size(free)+" free.",Bad);
                    else{Say(space,(update?"Installation found: it will be updated. Your saves and settings are kept. ":"")+Disc.Size(need)+" needed, "+Disc.Size(free)+" free.",Ash);ready=true;}
                }
            }catch(Exception e){Say(space,e is IOException||e is InvalidDataException?e.Message:"Enter a folder of this PC.",Bad);}
            if(operation!=null)return;
            main.Content=update?"Update":"Install";main.IsEnabled=ready&&discs.Count==2&&measuring==null;
            Say(status,discs.Count<2?"Choose your two discs to begin.":ready?"Building the games takes a few minutes. You can keep using the PC.":"",Ash);
        }
        void Enable(bool on){foreach(var r in rows.Values){r.Box.IsEnabled=on;r.Browse.IsEnabled=on;}folder.IsEnabled=on;browseFolder.IsEnabled=on;close.IsEnabled=on;hd.IsEnabled=on&&!hdKept;}
        void Stop(){operation.Cancel();main.IsEnabled=false;Say(status,"Stopping...",Ash);}
        async void Install_() {
            string req=Install.Requirements();if(req!=null){Say(status,req,Bad);return;}
            string root=Path.GetFullPath(folder.Text.Trim());
            bool textures=hd.IsChecked==true;string later=null;operation=new CancellationTokenSource();Enable(false);main.Content="Cancel";bar.Visibility=Visibility.Visible;bar.Value=0;
            var clock=Stopwatch.StartNew();long last=-1000;string shown=null;string problem=null;var token=operation.Token;var install=new Install{Root=root,Package=package,SystemRoot=systemRoot};
            try {
                await Task.Run(()=>install.Run(discs.Values.ToList(),token,(p,s)=>{
                    lock(clock){if(clock.ElapsedMilliseconds-last<100&&p<1)return;last=clock.ElapsedMilliseconds;}
                    Dispatcher.BeginInvoke(new Action(()=>{if(operation==null||token.IsCancellationRequested)return;if(p>bar.Value)bar.Value=p;if(s!=shown)Say(status,shown=s,Ash);}));
                },0));
                installed=root;
                if(textures) {
                    making=true;bar.Value=0;shown=null;last=-1000;
                    Action<double,string> tell=(p,s)=>{
                        lock(clock){if(clock.ElapsedMilliseconds-last<100&&p<1)return;last=clock.ElapsedMilliseconds;}
                        Dispatcher.BeginInvoke(new Action(()=>{if(operation==null||token.IsCancellationRequested)return;if(p>bar.Value)bar.Value=p;if(s!=shown)Say(status,shown=s,Ash);}));
                    };
                    try{await Task.Run(()=>{HdMaker.Make(root,token,(p,s)=>tell(.97*p,s));install.AddMade(token,(p,s)=>tell(.97+.03*p,s));});}
                    catch(OperationCanceledException){later=" The HD textures are not finished: continue with Add Discs in the launcher.";}
                    catch(Exception e){later=" The HD textures could not be created: "+(e.Message.Length>300?e.Message.Substring(0,300)+"...":e.Message);}
                }
            }catch(OperationCanceledException){problem="Installation cancelled. Nothing was changed.";}
            catch(Exception e){problem=(e.Message.Length>700?e.Message.Substring(0,700)+"...":e.Message);}
            operation.Dispose();operation=null;
            if(closing){Close();return;}
            Enable(true);
            if(installed!=null){
                foreach(var r in rows.Values){r.Box.IsEnabled=false;r.Browse.IsEnabled=false;}hd.IsEnabled=false;folder.IsEnabled=false;browseFolder.IsEnabled=false;
                bar.Value=1;main.Content="Play";main.IsEnabled=true;Say(status,"Ready to play. "+(install.Shortcut!=null?"You will find "+install.Shortcut+" on your desktop.":"The desktop shortcut could not be created: open Samurai Warriors.exe in the install folder.")+later+(install.Warnings.Count>0?" Some old files were kept: see migration-notes.txt.":""),Good);
                // With nothing to read here, the launcher opens by itself.
                if(later==null&&install.Shortcut!=null&&install.Warnings.Count==0)try{Start();}catch(Exception e){Say(status,"The games are installed, but the launcher did not open: "+e.Message,Bad);}
                return;
            }
            bar.Visibility=Visibility.Hidden;FolderChanged();Say(status,problem,problem.StartsWith("Installation cancelled")?Ash:Bad);
        }
        void Start() {
            Process.Start(new ProcessStartInfo(Path.Combine(installed,"Samurai Warriors.exe")){WorkingDirectory=installed,UseShellExecute=true});Close();
        }
        // Pictures of every state for checking without a desktop.
        internal void Capture(string dir,string sw1,string xl) {
            Directory.CreateDirectory(dir);capture=true;
            Action<string> shot=n=>{
                Dispatcher.Invoke(DispatcherPriority.ApplicationIdle,new Action(()=>{}));UpdateLayout();var c=(FrameworkElement)Content;
                foreach(double k in new[]{1.0,1.5}){
                    var v=new DrawingVisual();using(var d=v.RenderOpen()){d.DrawRectangle(Background,null,new Rect(0,0,ActualWidth,c.ActualHeight+48));d.DrawRectangle(new VisualBrush(c){Stretch=Stretch.None,AlignmentX=AlignmentX.Left,AlignmentY=AlignmentY.Top},null,new Rect(28,22,c.ActualWidth,c.ActualHeight));}
                    var b=new RenderTargetBitmap((int)(ActualWidth*k),(int)((c.ActualHeight+48)*k),96*k,96*k,PixelFormats.Pbgra32);b.Render(v);
                    var e=new PngBitmapEncoder();e.Frames.Add(BitmapFrame.Create(b));using(var f=File.Create(Path.Combine(dir,n+(k==1?"":"-150")+".png")))e.Save(f);
                }
            };
            discs.Clear();foreach(var p in new[]{new[]{"sw1","USA, SLUS_208.78"},new[]{"xl","USA, SLUS_210.80"}}){rows[p[0]].Box.Text="";Say(rows[p[0]].State,p[1],Ash);}folder.Text="C:\\Games\\Samurai Warriors";FolderChanged();shot("1-empty");
            foreach(var p in new[]{new[]{"sw1",sw1},new[]{"xl",xl}})if(p[1]!=null){discs[p[0]]=Disc.Inspect(p[1]);rows[p[0]].Box.Text="D:\\Discs\\"+Path.GetFileName(p[1]);Say(rows[p[0]].State,"Disc recognized",Good);}
            FolderChanged();shot("2-ready");hdMinutes=24.3;hd.IsChecked=true;shot("2b-hd");
            Enable(false);main.Content="Cancel";bar.Visibility=Visibility.Visible;bar.Value=.46;Say(status,"Building the games: 164 of 371 - about 2 min left",Ash);shot("3-building");
            bar.Value=1;close.IsEnabled=true;main.Content="Play";Say(status,"Ready to play. You will find Samurai Warriors on your desktop.",Good);shot("4-done");
            Enable(true);bar.Visibility=Visibility.Hidden;Say(rows["xl"].State,"This is a different region. Only the USA discs SLUS_210.80 and SLUS_208.78 are supported.",Bad);main.Content="Install";main.IsEnabled=false;Say(status,"Choose your two discs to begin.",Ash);shot("5-wrong-disc");
        }
    }
}
