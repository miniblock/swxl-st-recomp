using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using Microsoft.Win32;

namespace Samurai {
    sealed partial class Shell {
        string previousArt;
        Brush Olive {get{return (Brush)Resources["MenuOlive"];}}
        void InstallTheme() {
            using(var stream=Samurai.Resources.Open("theme.xaml"))Resources.MergedDictionaries.Add((ResourceDictionary)XamlReader.Load(stream));
            Resources["TitleFont"]=titleFont;
            var glow=new ImageBrush(Image("highlight.png")){Stretch=Stretch.Fill};glow.Freeze();Resources["MenuGlow"]=glow;
        }
        void DrawFrame(string title,string detail,string page) {
            view=page;overlay=null;canvas=new Grid{Width=CanvasWidth,Height=CanvasHeight};
            // The backdrop covers the whole window in any shape, a little past its edges so none of them shows a seam.
            var backdrop=new Grid{Margin=new Thickness(-2),IsHitTestVisible=false};
            backdrop.Children.Add(new System.Windows.Controls.Image{Source=Image("menu-paper.jpg"),Stretch=Stretch.UniformToFill,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center});
            string game=page=="main"?selected:"xl";
            var art=new System.Windows.Controls.Image{Source=Image("art-"+game+".png"),Width=game=="sw1"?650:game=="purgatory"?670:440,Height=640,Stretch=Stretch.Uniform,
                HorizontalAlignment=HorizontalAlignment.Right,VerticalAlignment=VerticalAlignment.Bottom,Opacity=page=="main"||page=="welcome"?.96:.25,Margin=new Thickness(0,0,game=="sw1"?-50:0,0),IsHitTestVisible=false};
            var artPage=new Grid{Width=CanvasWidth,Height=CanvasHeight};artPage.Children.Add(art);
            backdrop.Children.Add(new Viewbox{Stretch=Stretch.Uniform,HorizontalAlignment=HorizontalAlignment.Right,VerticalAlignment=VerticalAlignment.Bottom,Margin=new Thickness(2),Child=artPage});
            if(!capture&&page=="main"&&previousArt!=game) {
                art.BeginAnimation(OpacityProperty,new DoubleAnimation(0,.96,TimeSpan.FromMilliseconds(160)));
                var slide=new TranslateTransform();art.RenderTransform=slide;
                slide.BeginAnimation(TranslateTransform.XProperty,new DoubleAnimation(16,0,TimeSpan.FromMilliseconds(160)));
            }
            previousArt=game;
            backdrop.Children.Add(new Border{Background=new LinearGradientBrush(new GradientStopCollection{
                new GradientStop(Color.FromArgb(175,7,12,13),0),new GradientStop(Color.FromArgb(115,7,12,13),.53),new GradientStop(Color.FromArgb(0,7,12,13),.82)},0),IsHitTestVisible=false});
            var layout=new Grid();
            layout.RowDefinitions.Add(new RowDefinition{Height=new GridLength(98)});
            layout.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});
            layout.RowDefinitions.Add(new RowDefinition{Height=new GridLength(94)});
            canvas.Children.Add(layout);
            var band=new Border{Height=BandBottom,VerticalAlignment=VerticalAlignment.Top,BorderThickness=new Thickness(0,0,0,1),BorderBrush=new SolidColorBrush(Color.FromRgb(196,197,172)),Background=Olive};
            var header=new Grid{Margin=new Thickness(47,0,30,0)};header.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});header.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(345)});header.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(92)});
            heading=Serif(title,31);heading.VerticalAlignment=VerticalAlignment.Center;header.Children.Add(heading);
            subtitle=Serif(detail,15);subtitle.Foreground=muted;subtitle.VerticalAlignment=VerticalAlignment.Center;subtitle.TextAlignment=TextAlignment.Right;Grid.SetColumn(subtitle,1);header.Children.Add(subtitle);
            var titleButtons=TitleButtons();Grid.SetColumn(titleButtons,2);header.Children.Add(titleButtons);
            band.Child=header;layout.Children.Add(band);
            body=new Grid{Margin=new Thickness(24,0,24,10)};Grid.SetRow(body,1);layout.Children.Add(body);
            var bottom=new Border{BorderThickness=new Thickness(0,1,0,0),BorderBrush=new SolidColorBrush(Color.FromRgb(180,183,161)),Background=Olive};
            Grid.SetRow(bottom,2);layout.Children.Add(bottom);
            var bottomGrid=new Grid();bottomGrid.RowDefinitions.Add(new RowDefinition{Height=new GridLength(61)});bottomGrid.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});bottom.Child=bottomGrid;
            footer=new StackPanel{Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(30,9,0,5)};bottomGrid.Children.Add(footer);
            string hint=page=="settings"||page=="controls"?"↑ ↓  choose     ← →  adjust     Enter / A  change     Esc / B  back":
                page=="main"?"↑ ↓  choose     Enter / A  play     X  settings     Y  add discs     Esc / B  exit":
                "Enter / A  select     Tab / ↑ ↓  move     Esc / B  back";
            var help=Serif(hint,15);help.Margin=new Thickness(44,0,16,0);help.VerticalAlignment=VerticalAlignment.Center;help.Foreground=muted;Grid.SetRow(help,1);bottomGrid.Children.Add(help);
            var version=Serif("Version "+AppVersion.Number,13);version.Margin=new Thickness(0,0,44,0);version.HorizontalAlignment=HorizontalAlignment.Right;version.VerticalAlignment=VerticalAlignment.Center;version.Foreground=muted;Grid.SetRow(version,1);bottomGrid.Children.Add(version);
            shellGrid=new Grid();shellGrid.Children.Add(backdrop);shellGrid.Children.Add(new Viewbox{Stretch=Stretch.Uniform,Child=canvas});Content=shellGrid;FitCaption();
        }
        readonly Button[] mainRows=new Button[3];
        void DrawMain() {
            Frame("SELECT GAME","Samurai Warriors Collection","main");
            body.RowDefinitions.Add(new RowDefinition{Height=new GridLength(112)});
            body.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});
            body.Children.Add(new System.Windows.Controls.Image{Source=Image("logo.png"),Width=435,Height=110,Stretch=Stretch.Uniform,HorizontalAlignment=HorizontalAlignment.Left});
            var games=new StackPanel{Width=664,HorizontalAlignment=HorizontalAlignment.Left,Margin=new Thickness(0,12,0,0)};Grid.SetRow(games,1);body.Children.Add(games);
            string[] ids={"xl","sw1","purgatory"},titles={"Complete version","Samurai Warriors","Purgatory Castle"},details={"The complete SW + XL experience.","The original battles. The original legends.","An endless ascent with Japan's mightiest warriors."};
            for(int i=0;i<ids.Length;i++) {
                string game=ids[i],reason=Reason(game);
                var b=Button("",async()=>{selected=game;await Play(game);});b.Height=game=="purgatory"?126:102;b.Margin=new Thickness(0,0,0,5);b.HorizontalContentAlignment=HorizontalAlignment.Stretch;b.Padding=new Thickness(24,8,14,8);
                b.Style=(Style)Resources["MenuRow"];b.Tag=selected==game?"selected":null;
                var text=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
                text.Children.Add(Serif(titles[i],33));
                var detail=Text(reason??details[i],15,reason==null?white:new SolidColorBrush(Color.FromRgb(234,197,144)));
                detail.Margin=new Thickness(0,7,0,0);text.Children.Add(detail);
                if(game=="purgatory"){var record=Text(Record()??"No record yet.",14,gold);record.Margin=new Thickness(0,4,0,0);text.Children.Add(record);}
                b.Content=text;
                if(reason!=null)b.Opacity=.65;
                b.MouseEnter+=(s,e)=>{if(selected!=game){selected=game;MainView();}}; // Tab chooses too, so only one option is ever lit.
                int row=i;b.GotKeyboardFocus+=(s,e)=>{if(selected!=game)Dispatcher.BeginInvoke(new Action(()=>{if(view!="main"||selected==game)return;selected=game;MainView();mainRows[row].Focus();}));};mainRows[i]=b;
                games.Children.Add(b);
            }
            playButton=Button("Play",async()=>await Play(selected));playButton.IsEnabled=Reason(selected)==null;footer.Children.Add(playButton);
            footer.Children.Add(Button("Settings",Settings));footer.Children.Add(Button("Add Discs",()=>Discs()));footer.Children.Add(Button("Exit",Close));
        }
        sealed class Setting {
            internal string Key,Title,Help;internal string[] Values,Labels;
            internal bool Slider; // a bar with a step for each value: it stops at its ends
            internal Setting(string key,string title,string help,string[] values,string[] labels){Key=key;Title=title;Help=help;Values=values;Labels=labels;}
        }
        readonly List<Button> settingButtons=new List<Button>();
        readonly List<TextBlock> settingValues=new List<TextBlock>();
        Setting[] settings,allSettings;int settingIndex,settingsPage;readonly Dictionary<int,UniformGrid> sliderBars=new Dictionary<int,UniformGrid>();TextBlock settingsHelp,controlSummary;
        void DrawSettings() {
            controlSummary=null;
            Frame("SETTINGS","Changes apply next time you play","settings");
            allSettings=new[]{
                new Setting("INTERNAL_RESOLUTION","Internal Resolution","Higher sizes show more detail but need a faster graphics card. 1280 wide is recommended; lower it if the game runs slowly.",new[]{"1","2","3","4","5","6"},Command.Resolutions(ini["ASPECT"]!="4:3",ini["ASPECT"]=="16:10")),
                new Setting("ASPECT","Aspect Ratio","Widescreen shows more of the battlefield. 16:10 fits the Steam Deck and 1280×800 screens. Purgatory Castle is always widescreen.",new[]{"16:9","16:10","4:3"},new[]{"16:9 · Widescreen","16:10 · Widescreen","4:3 · Original"}),
                new Setting("FIELD_OF_VIEW","Field of View","How much of the battlefield you see. Higher values show more, with smaller fighters. You can also change it while you play, with F1.",Command.FieldSteps,Command.FieldsOfView(ini["ASPECT"]!="4:3",ini["ASPECT"]=="16:10")),
                new Setting("HUD_4_3","Interface","Keep menus and the HUD in proportion, centered or aligned to the screen edges.",new[]{"2","1","0"},new[]{"At screen edges","Centered","Stretched"}),
                new Setting("ANTIALIASING","Antialiasing","Smooth model edges. Highest quality also raises a lower internal resolution to 2560 wide.",new[]{"0","1","2"},new[]{"Off","On · Recommended","Highest quality"}),
                new Setting("ANISOTROPIC","Anisotropic Filtering","Sharper ground and walls seen at an angle. Best with HD textures. Uses more of the graphics card.",new[]{"0","4","8","16"},new[]{"Off","4x","8x","16x"}),
                new Setting("BUTTONS","Button Symbols",GuiReady?"Xbox also uses the original Xbox shoulder-button layout.":"Xbox also uses the original Xbox shoulder-button layout. To see these symbols in the game, add sw_hd_gui_elements.zip in Add Discs.",new[]{"xbox","playstation"},new[]{"Xbox","PlayStation"}),
                new Setting("LOCK_ON","Lock-On","Press the right stick to lock on to an enemy officer. While locked, move it left or right to choose another.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("CAMERA_SPEED","Camera Speed","How fast the right stick turns the camera. 5 is normal. You can also change it while you play, with F1.",Command.SpeedSteps,Command.SpeedSteps){Slider=true},
                new Setting("CAMERA_INVERT_X","Invert Camera X","Turns the camera the other way when you move the right stick left or right.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("CAMERA_INVERT_Y","Invert Camera Y","Turns the camera the other way when you move the right stick up or down.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("SOUND","Sound","Choose stereo for headphones. 5.1 needs surround speakers configured in Windows.",new[]{"stereo","5.1"},new[]{"Stereo","5.1 Surround"}),
                new Setting("AUTO_IMPORT","Samurai Warriors Content","Extra characters, stages and modes in XL. Off also stops using the content kept from your disc.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("HD_TEXTURES","Enhanced Textures","Use the HD textures created on this PC.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("FULLSCREEN","Fullscreen","Start in full screen. F11 switches between window and full screen while playing.",new[]{"0","1"},new[]{"Off","On"})
            };
            string[][] pages={new[]{"INTERNAL_RESOLUTION","ASPECT","FIELD_OF_VIEW","HUD_4_3","ANTIALIASING","ANISOTROPIC","HD_TEXTURES","FULLSCREEN"},
                new[]{"BUTTONS","LOCK_ON","CAMERA_SPEED","CAMERA_INVERT_X","CAMERA_INVERT_Y","SOUND","AUTO_IMPORT"}};
            settings=pages[settingsPage].Select(k=>allSettings.First(s=>s.Key==k)).ToArray();
            var tabs=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(0,0,0,8)};
            for(int i=0;i<2;i++) {
                int page=i;var tab=Button(new[]{"Picture","Game & Camera"}[i],()=>ShowPage(page));tab.Style=(Style)Resources["MenuRow"];tab.Focusable=false;
                tab.Width=230;tab.Height=40;tab.Margin=new Thickness(0,0,6,0);tab.HorizontalContentAlignment=HorizontalAlignment.Center;tab.Tag=i==settingsPage?"selected":null;tabs.Children.Add(tab);
            }
            var switchHint=Text("LB / RB  ·  Page Up / Page Down",14,muted);switchHint.VerticalAlignment=VerticalAlignment.Center;switchHint.Margin=new Thickness(14,0,0,0);tabs.Children.Add(switchHint);
            DrawSettingRows().Children.Insert(0,tabs);
            footer.Children.Add(Button("Save",()=>{SaveSettings();MainView();}));
            footer.Children.Add(Button("Recommended",RecommendSettings));
            footer.Children.Add(Button("Controllers",()=>{settingIndex=0;DrawControls();}));
            footer.Children.Add(Button("Back",()=>{ini=new Ini(Path.Combine(root,"config.ini"));MainView();}));
        }
        void ShowPage(int page) {
            if(page==settingsPage)return;
            settingsPage=page;settingIndex=0;DrawSettings();UpdateLayout();settingButtons[0].Focus();
        }
        void DrawControls() {
            Frame("CONTROLS","Changes apply next time you play","controls");
            settings=new[]{
                new Setting("FIRST_CONTROLLER_PLAYER","Player 1 Controller","Changing either player swaps the controllers. One controller is never shared by both players.",new[]{"1","2"},new[]{"Controller 1","Controller 2"}),
                new Setting("FIRST_CONTROLLER_PLAYER","Player 2 Controller","Controller numbers follow the order detected by the game. Connect your main controller before starting.",new[]{"2","1"},new[]{"Controller 1","Controller 2"}),
                new Setting("KEYBOARD_PLAYER","Keyboard & Mouse","Choose which player uses the keyboard and mouse. A controller assigned to that player also keeps working.",new[]{"1","2","0"},new[]{"Player 1","Player 2","Off"})
            };
            controlSummary=null;
            var panel=DrawSettingRows();
            controlSummary=Text("",22,gold);controlSummary.Margin=new Thickness(23,26,23,0);panel.Children.Add(controlSummary);
            var help=Text("Controller 1 is the first controller detected; Controller 2 is the next.\nFor controller + keyboard co-op, assign them to different players.\nChange keyboard bindings while playing: F1 → Change keys.\nSave here or in Settings. Back returns to Settings without saving.",16,white);
            help.Margin=new Thickness(23,24,23,0);panel.Children.Add(help);RefreshSettings();
            footer.Children.Add(Button("Save",()=>{SaveSettings();DrawSettings();}));
            footer.Children.Add(Button("Defaults",()=>{ini["FIRST_CONTROLLER_PLAYER"]="1";ini["KEYBOARD_PLAYER"]="1";RefreshSettings();}));
            footer.Children.Add(Button("Back",DrawSettings));
        }
        StackPanel DrawSettingRows() {
            settingIndex=Math.Max(0,Math.Min(settingIndex,settings.Length-1));
            settingButtons.Clear();settingValues.Clear();sliderBars.Clear();
            var panel=new StackPanel();body.Children.Add(panel);
            for(int i=0;i<settings.Length;i++) {
                int row=i;var b=Button("",()=>CycleSetting(row,1));b.Style=(Style)Resources["MenuRow"];b.Height=44;b.Margin=new Thickness(0);b.Padding=new Thickness(23,0,23,0);b.HorizontalContentAlignment=HorizontalAlignment.Stretch;
                var content=new Grid();content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(360)});
                var label=Serif(settings[i].Title,25);label.VerticalAlignment=VerticalAlignment.Center;content.Children.Add(label);
                var adjustment=new Grid();
                var left=Serif("←",24);left.HorizontalAlignment=HorizontalAlignment.Left;left.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(left);
                var right=Serif("→",24);right.HorizontalAlignment=HorizontalAlignment.Right;right.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(right);
                var value=Serif("",23);value.TextAlignment=TextAlignment.Center;value.Margin=new Thickness(35,0,35,0);value.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(value);
                if(settings[i].Slider) {
                    var bar=new UniformGrid{Rows=1,Width=220,Height=22,HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(42,0,0,0),Background=Brushes.Transparent};
                    for(int n=0;n<settings[i].Values.Length;n++)bar.Children.Add(new Border{Margin=new Thickness(1.5,5,1.5,5)});
                    adjustment.Children.Add(bar);sliderBars[row]=bar;value.TextAlignment=TextAlignment.Right;value.Margin=new Thickness(35,0,42,0);
                    bar.MouseLeftButtonDown+=(s,e)=>e.Handled=true;
                    b.PreviewMouseMove+=(s,e)=>{if(bar.IsMouseCaptured)SlideTo(row,e.GetPosition(bar).X);};
                    b.PreviewMouseLeftButtonUp+=(s,e)=>{if(bar.IsMouseCaptured){bar.ReleaseMouseCapture();e.Handled=true;}};
                    b.PreviewMouseLeftButtonDown+=(s,e)=>{double at=e.GetPosition(bar).X;if(at>=-8&&at<=bar.ActualWidth+8){b.Focus();bar.CaptureMouse();SlideTo(row,at);e.Handled=true;}};
                }
                Grid.SetColumn(adjustment,1);content.Children.Add(adjustment);
                b.Content=content;b.MouseEnter+=(s,e)=>{settingIndex=row;b.Focus();RefreshSettings();};
                b.GotKeyboardFocus+=(s,e)=>{settingIndex=row;RefreshSettings();};
                b.PreviewMouseLeftButtonDown+=(s,e)=>{double x=e.GetPosition(b).X;if(x>b.ActualWidth-380&&x<b.ActualWidth-300){CycleSetting(row,-1);e.Handled=true;}};
                if(Locked(settings[i]))content.Opacity=.5;
                settingButtons.Add(b);settingValues.Add(value);panel.Children.Add(b);
            }
            settingsHelp=Text("",14,white);settingsHelp.Margin=new Thickness(23,14,20,0);panel.Children.Add(settingsHelp);RefreshSettings();
            return panel;
        }
        void RecommendSettings() {
            var defaults=new Ini("");
            foreach(var setting in allSettings)ini[setting.Key]=defaults[setting.Key];ini["FIELD_OF_VIEW"]="65";
            DrawSettings();
        }
        void RefreshSettings() {
            if(settings==null||settingValues.Count!=settings.Length)return;
            for(int i=0;i<settings.Length;i++) {
                var option=settings[i];int index=Math.Max(0,Array.IndexOf(option.Values,ini[option.Key]));
                if(option.Key=="FIELD_OF_VIEW")option.Labels=Command.FieldsOfView(ini["ASPECT"]!="4:3",ini["ASPECT"]=="16:10");
                if(option.Key=="INTERNAL_RESOLUTION")option.Labels=Command.Resolutions(ini["ASPECT"]!="4:3",ini["ASPECT"]=="16:10"); // its sizes follow the aspect ratio
                if(option.Slider&&Array.IndexOf(option.Values,ini[option.Key])<0)index=4;
                settingValues[i].Text=Locked(option)?"Not created":option.Labels[index];
                UniformGrid bar;if(sliderBars.TryGetValue(i,out bar))for(int n=0;n<bar.Children.Count;n++)((Border)bar.Children[n]).Background=n<=index?gold:new SolidColorBrush(Color.FromArgb(70,210,208,180));
                settingButtons[i].Tag=i==settingIndex?"selected":null;
            }
            settingsHelp.Text=Locked(settings[settingIndex])?"Not available yet. Choose Add Discs in the main menu to create the HD textures from your own discs.":settings[settingIndex].Help;
            if(controlSummary!=null) {
                string keyboard=ini["KEYBOARD_PLAYER"];
                controlSummary.Text="Player 1: Controller "+(ini["FIRST_CONTROLLER_PLAYER"]=="2"?"2":"1")+(keyboard=="1"?" + Keyboard & Mouse":"")+
                    "\nPlayer 2: Controller "+(ini["FIRST_CONTROLLER_PLAYER"]=="2"?"1":"2")+(keyboard=="2"?" + Keyboard & Mouse":"");
            }
        }
        bool HdReady { get { return capture?captureHd:HdPack.Installed(root); } }
        bool GuiReady { get { return capture?captureHd:HdPack.GuiInstalled(root); } }
        bool Locked(Setting s) { return s.Key=="HD_TEXTURES"&&!HdReady; }
        void SlideTo(int row,double x) {
            var option=settings[row];settingIndex=row;
            int at=(int)(x/sliderBars[row].ActualWidth*option.Values.Length);
            ini[option.Key]=option.Values[Math.Max(0,Math.Min(option.Values.Length-1,at))];RefreshSettings();
        }
        void CycleSetting(int index,int step) {
            settingIndex=index;var option=settings[index];if(Locked(option)){RefreshSettings();return;}
            int selected=Math.Max(0,Array.IndexOf(option.Values,ini[option.Key]));
            if(option.Slider&&Array.IndexOf(option.Values,ini[option.Key])<0)selected=4;
            int next=option.Slider?Math.Max(0,Math.Min(option.Values.Length-1,selected+step)):(selected+step+option.Values.Length)%option.Values.Length;
            ini[option.Key]=option.Values[next];RefreshSettings();
        }
        bool SettingsKey(Key key) {
            if(view=="settings"&&(key==Key.PageUp||key==Key.PageDown)){ShowPage(key==Key.PageUp?0:1);return true;}
            var focused=Keyboard.FocusedElement as Button;
            int foot=focused==null?-1:footer.Children.IndexOf(focused);
            if(key==Key.Up||key==Key.Down) {
                if(foot>=0)settingIndex=key==Key.Up?settings.Length-1:0;
                else if(key==Key.Up&&settingIndex==0||key==Key.Down&&settingIndex==settings.Length-1){((Button)footer.Children[0]).Focus();return true;}
                else settingIndex+=key==Key.Up?-1:1;
                RefreshSettings();settingButtons[settingIndex].Focus();return true;
            }
            if(foot>=0&&(key==Key.Left||key==Key.Right)){((Button)footer.Children[(foot+(key==Key.Left?footer.Children.Count-1:1))%footer.Children.Count]).Focus();return true;}
            if(key==Key.Left||key==Key.Right){CycleSetting(settingIndex,key==Key.Left?-1:1);return true;}
            if(key==Key.Enter&&settingButtons.Contains(Keyboard.FocusedElement as Button)){if(!settings[settingIndex].Slider)CycleSetting(settingIndex,1);return true;}return false;
        }
        bool DiscReady(string id) {
            if(id=="gui")return GuiReady;
            if(id=="hd")return capture?captureHd:HdPack.Installed(root);
            string name=id=="xl"?"SW-XL.iso":"SW1.iso";
            return File.Exists(Path.Combine(root,"discs\\"+name));
        }
        void DrawDiscs() {
            Frame("YOUR DISCS","Choose a file or drag it onto a card","discs");
            var panel=new StackPanel();
            var title=Serif("The original discs. Your collection.",29);title.Margin=new Thickness(18,0,0,9);panel.Children.Add(title);
            var intro=Text("Files are identified by their contents. Your originals are never changed.\nISO images on the same drive use no extra space.",16,white);intro.Margin=new Thickness(18,0,0,21);panel.Children.Add(intro);
            var cards=new Grid();for(int i=0;i<4;i++)cards.ColumnDefinitions.Add(new ColumnDefinition());
            for(int i=0;i<4;i++) {
                string id=new[]{"sw1","xl","gui","hd"}[i];bool gui=i==2,pack=i==3,xl=i==1,ready=DiscReady(id);
                var border=new Border{Height=251,Margin=new Thickness(i*3,0,9-i*3,0),BorderBrush=new SolidColorBrush(Color.FromArgb(160,210,208,180)),BorderThickness=new Thickness(0,1,0,1),
                    Background=new SolidColorBrush(Color.FromArgb(155,24,33,29)),Padding=new Thickness(14,18,10,16),AllowDrop=true};
                var content=new StackPanel();
                var top=new DockPanel();
                var icon=new System.Windows.Controls.Image{Source=Image(xl?"disc-xl.png":pack||gui?"disc-hd.png":"samurai.png"),Width=44,Height=44,Margin=new Thickness(0,0,10,0)};DockPanel.SetDock(icon,Dock.Left);top.Children.Add(icon);
                var labels=new StackPanel();labels.Children.Add(Serif(xl?"Xtreme Legends":pack?"HD Textures":gui?"HD Interface":"Samurai Warriors",18));labels.Children.Add(Text(xl?"USA · SLUS_210.80":pack?"Made with AI · Optional":gui?"ZIP file · Optional":"USA · SLUS_208.78",12,muted));top.Children.Add(labels);content.Children.Add(top);
                var state=Serif((ready?"●  Ready":pack?(!capture&&HdMaker.Started(root)?"○  Not finished":"○  Not created"):gui?"○  Not added":"○  Missing"),26);state.Foreground=ready?new SolidColorBrush(Color.FromRgb(193,215,142)):gold;state.Margin=new Thickness(0,18,0,8);content.Children.Add(state);
                var about=Text(xl?"Required to play Xtreme Legends and Purgatory Castle.":pack?"Sharper characters, menus and battlefields.":gui?"Sharper letters, and the symbols of your controller.":"Adds characters, stages and extra modes to Xtreme Legends.",15,white);about.MinHeight=40;content.Children.Add(about);
                var choose=Button(gui?"Choose ZIP...":!pack?"Choose ISO...":ready?"Create Again...":!capture&&HdMaker.Started(root)?"Continue...":"Create...",async()=>{
                    if(pack){HdOffer();return;}
                    var dialog=gui?new OpenFileDialog{Title="Choose sw_hd_gui_elements.zip",Filter="ZIP files (*.zip)|*.zip"}:new OpenFileDialog{Title="Choose your own USA disc image",Filter="ISO disc images (*.iso)|*.iso|All files (*.*)|*.*",Multiselect=true};
                    if(dialog.ShowDialog(this)==true)await AddDiscs(dialog.FileNames);
                });choose.HorizontalAlignment=HorizontalAlignment.Left;choose.Margin=new Thickness(-12,12,0,0);content.Children.Add(choose);
                border.Child=content;border.DragOver+=(s,e)=>{e.Effects=e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
                border.Drop+=async(s,e)=>{if(e.Data.GetDataPresent(DataFormats.FileDrop))await AddDiscs((string[])e.Data.GetData(DataFormats.FileDrop));};
                Grid.SetColumn(border,i);cards.Children.Add(border);
            }
            panel.Children.Add(cards);
            var tip=Text("Without Samurai Warriors, turn its content off in Settings to play Xtreme Legends alone.\nPurgatory Castle needs both games. Without HD textures, the original ones are used.",15,white);tip.Margin=new Thickness(18,21,18,0);panel.Children.Add(tip);body.Children.Add(panel);
            footer.Children.Add(Button("Find My Files",async()=>await SearchDiscs()));
            footer.Children.Add(Button("Back",MainView));
            footer.Children.Add(Button("Done",MainView));
        }
    }
}
