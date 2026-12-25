using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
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
            footer.Children.Add(Button("Settings",Settings));footer.Children.Add(Button("Add Discs",()=>Discs(false)));footer.Children.Add(Button("Exit",Close));
        }
        sealed class Setting {
            internal string Key,Title,Help;internal string[] Values,Labels;
            internal Setting(string key,string title,string help,string[] values,string[] labels){Key=key;Title=title;Help=help;Values=values;Labels=labels;}
        }
        readonly List<Button> settingButtons=new List<Button>();
        readonly List<TextBlock> settingValues=new List<TextBlock>();
        Setting[] settings;int settingIndex;TextBlock settingsHelp,controlSummary;
        void DrawSettings() {
            controlSummary=null;
            Frame("SETTINGS","Changes apply next time you play","settings");
            settings=new[]{
                new Setting("INTERNAL_RESOLUTION","Internal Resolution","Choose 3D detail. 2× is recommended; lower it if the game runs slowly.",new[]{"1","2","3","4"},new[]{"1× · Original","2× · Recommended","3× · Sharp","4× · Highest"}),
                new Setting("ASPECT","Aspect Ratio","Widescreen shows more of the battlefield. Purgatory Castle always uses 16:9.",new[]{"16:9","4:3"},new[]{"16:9 · Widescreen","4:3 · Original"}),
                new Setting("HUD_4_3","Interface","Keep menus and the HUD in proportion, centered or aligned to the screen edges.",new[]{"2","1","0"},new[]{"At screen edges","Centered","Stretched"}),
                new Setting("ANTIALIASING","Antialiasing","Smooth model edges. Highest quality also forces internal resolution to 4×.",new[]{"0","1","2"},new[]{"Off","On · Recommended","Highest quality"}),
                new Setting("BUTTONS","Button Symbols","Xbox also uses the original Xbox shoulder-button layout.",new[]{"xbox","shapes","classic"},new[]{"Xbox","Shapes · Modern","Shapes · Classic"}),
                new Setting("SOUND","Sound","Choose stereo for headphones. 5.1 needs surround speakers configured in Windows.",new[]{"stereo","5.1"},new[]{"Stereo","5.1 Surround"}),
                new Setting("AUTO_IMPORT","Samurai Warriors Content","Extra characters, stages and modes in XL. Off also stops using the content kept from your disc.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("HD_TEXTURES","Enhanced Textures","Use the high-detail textures of the HD Texture Pack.",new[]{"0","1"},new[]{"Off","On"}),
                new Setting("FULLSCREEN","Fullscreen","Start in full screen. F11 switches between window and full screen while playing.",new[]{"0","1"},new[]{"Off","On"})
            };
            DrawSettingRows();
            footer.Children.Add(Button("Save",()=>{SaveSettings();MainView();}));
            footer.Children.Add(Button("Recommended",RecommendSettings));
            footer.Children.Add(Button("Controls",()=>{settingIndex=0;DrawControls();}));
            footer.Children.Add(Button("Back",()=>{ini=new Ini(Path.Combine(root,"config.ini"));MainView();}));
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
            settingButtons.Clear();settingValues.Clear();
            var panel=new StackPanel();body.Children.Add(panel);
            for(int i=0;i<settings.Length;i++) {
                int row=i;var b=Button("",()=>CycleSetting(row,1));b.Style=(Style)Resources["MenuRow"];b.Height=44;b.Margin=new Thickness(0);b.Padding=new Thickness(23,0,23,0);b.HorizontalContentAlignment=HorizontalAlignment.Stretch;
                var content=new Grid();content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(360)});
                var label=Serif(settings[i].Title,25);label.VerticalAlignment=VerticalAlignment.Center;content.Children.Add(label);
                var adjustment=new Grid();
                var left=Serif("←",24);left.HorizontalAlignment=HorizontalAlignment.Left;left.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(left);
                var right=Serif("→",24);right.HorizontalAlignment=HorizontalAlignment.Right;right.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(right);
                var value=Serif("",23);value.TextAlignment=TextAlignment.Center;value.Margin=new Thickness(35,0,35,0);value.VerticalAlignment=VerticalAlignment.Center;adjustment.Children.Add(value);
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
            foreach(var setting in settings)ini[setting.Key]=defaults[setting.Key];
            DrawSettings();
        }
        void RefreshSettings() {
            if(settings==null||settingValues.Count!=settings.Length)return;
            for(int i=0;i<settings.Length;i++) {
                var option=settings[i];int index=Math.Max(0,Array.IndexOf(option.Values,ini[option.Key]));
                settingValues[i].Text=Locked(option)?"Pack not added":option.Labels[index];
                settingButtons[i].Tag=i==settingIndex?"selected":null;
            }
            settingsHelp.Text=Locked(settings[settingIndex])?"Not available yet: this needs the optional HD Texture Pack (ZIP). Choose Add Discs in the main menu to add it.":settings[settingIndex].Help;
            if(controlSummary!=null) {
                string keyboard=ini["KEYBOARD_PLAYER"];
                controlSummary.Text="Player 1: Controller "+(ini["FIRST_CONTROLLER_PLAYER"]=="2"?"2":"1")+(keyboard=="1"?" + Keyboard & Mouse":"")+
                    "\nPlayer 2: Controller "+(ini["FIRST_CONTROLLER_PLAYER"]=="2"?"1":"2")+(keyboard=="2"?" + Keyboard & Mouse":"");
            }
        }
        bool HdReady { get { return capture?captureHd:HdPack.Installed(root); } }
        bool Locked(Setting s) { return s.Key=="HD_TEXTURES"&&!HdReady; }
        void CycleSetting(int index,int step) {
            settingIndex=index;var option=settings[index];if(Locked(option)){RefreshSettings();return;}
            int selected=Math.Max(0,Array.IndexOf(option.Values,ini[option.Key]));
            ini[option.Key]=option.Values[(selected+step+option.Values.Length)%option.Values.Length];RefreshSettings();
        }
        bool SettingsKey(Key key) {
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
            if(key==Key.Enter&&settingButtons.Contains(Keyboard.FocusedElement as Button)){CycleSetting(settingIndex,1);return true;}return false;
        }
        void DrawWelcome() {
            Frame("WELCOME","Samurai Warriors Setup","welcome");
            var panel=new StackPanel{Width=650,HorizontalAlignment=HorizontalAlignment.Left};
            panel.Children.Add(new System.Windows.Controls.Image{Source=Image("logo.png"),Width=500,Height=132,Stretch=Stretch.Uniform,HorizontalAlignment=HorizontalAlignment.Left});
            var title=Serif("Your battlefield awaits.",34);title.Margin=new Thickness(16,12,0,12);panel.Children.Add(title);
            var intro=Text("Three adventures. One collection. Bring your own USA disc images (ISO) — Setup takes care of the rest.",17,white);intro.Margin=new Thickness(18,0,20,14);panel.Children.Add(intro);
            foreach(string[] game in new[]{new[]{"Complete version","The complete SW + XL experience."},new[]{"Samurai Warriors","The original stories of Japan's legendary warriors."},new[]{"Purgatory Castle","An endless ascent with Japan's mightiest warriors."}}) {
                var row=new StackPanel{Margin=new Thickness(18,4,0,5)};row.Children.Add(Serif(game[0],25));row.Children.Add(Text(game[1],14,white));panel.Children.Add(row);
            }
            var note=Text("No administrator password. Existing saves are kept safe.",14,muted);note.Margin=new Thickness(18,12,0,0);panel.Children.Add(note);body.Children.Add(panel);
            footer.Children.Add(Button("Next",Folder));footer.Children.Add(Button("Cancel",Close));
        }
        bool DiscReady(string id,bool setup) {
            string where=setup?destination:root;
            if(id=="hd")return capture?captureHd:hdPack!=null||HdPack.Installed(where)||File.Exists(Path.Combine(where,"texturas\\textures_index.tsv"));
            string name=id=="xl"?"SW-XL.iso":"SW1.iso";
            return discs.ContainsKey(id)||File.Exists(Path.Combine(where,"discs\\"+name))||File.Exists(Path.Combine(where,"discos\\"+name));
        }
        void DrawDiscs(bool setup) {
            Frame("YOUR DISCS",setup?"Your own USA disc images (ISO)":"Choose a file or drag it onto a card","discs");
            var panel=new StackPanel();
            var title=Serif("The original discs. Your collection.",29);title.Margin=new Thickness(18,0,0,9);panel.Children.Add(title);
            var intro=Text("Files are identified by their contents. Your originals are never changed.\nISO images on the same drive use no extra space.",16,white);intro.Margin=new Thickness(18,0,0,21);panel.Children.Add(intro);
            var cards=new Grid();for(int i=0;i<3;i++)cards.ColumnDefinitions.Add(new ColumnDefinition());
            for(int i=0;i<3;i++) {
                string id=i==0?"sw1":i==1?"xl":"hd";bool pack=i==2,xl=i==1,ready=DiscReady(id,setup);
                var border=new Border{Height=251,Margin=new Thickness(i*6,0,12-i*6,0),BorderBrush=new SolidColorBrush(Color.FromArgb(160,210,208,180)),BorderThickness=new Thickness(0,1,0,1),
                    Background=new SolidColorBrush(Color.FromArgb(155,24,33,29)),Padding=new Thickness(18,18,16,16),AllowDrop=true};
                var content=new StackPanel();
                var top=new DockPanel();
                var icon=new System.Windows.Controls.Image{Source=Image(xl?"disc-xl.png":pack?"disc-hd.png":"samurai.png"),Width=50,Height=50,Margin=new Thickness(0,0,13,0)};DockPanel.SetDock(icon,Dock.Left);top.Children.Add(icon);
                var labels=new StackPanel();labels.Children.Add(Serif(xl?"Xtreme Legends":pack?"HD Texture Pack":"Samurai Warriors",24));labels.Children.Add(Text(xl?"USA · SLUS_210.80 · Required":pack?"ZIP · Optional":"USA · SLUS_208.78 · Recommended",13,muted));top.Children.Add(labels);content.Children.Add(top);
                var state=Serif((ready?"●  Ready":pack?"○  Not added":"○  Missing"),26);state.Foreground=ready?new SolidColorBrush(Color.FromRgb(193,215,142)):gold;state.Margin=new Thickness(0,18,0,8);content.Children.Add(state);
                var about=Text(xl?"Required to play Xtreme Legends and Purgatory Castle.":pack?"Sharper characters, menus and battlefields.":"Adds characters, stages and extra modes to Xtreme Legends.",15,white);about.MinHeight=40;content.Children.Add(about);
                var choose=Button(pack?"Choose ZIP...":"Choose ISO...",async()=>{
                    var dialog=new OpenFileDialog{Title=pack?"Choose the Samurai Warriors HD Pack":"Choose your own USA disc image",Filter=(pack?"HD Texture Pack (*.zip)|*.zip":"ISO disc images (*.iso)|*.iso")+"|All files (*.*)|*.*",Multiselect=!pack};
                    if(dialog.ShowDialog(this)==true)await AddDiscs(dialog.FileNames,setup);
                });choose.HorizontalAlignment=HorizontalAlignment.Left;choose.Margin=new Thickness(-12,12,0,0);content.Children.Add(choose);
                border.Child=content;border.DragOver+=(s,e)=>{e.Effects=e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
                border.Drop+=async(s,e)=>{if(e.Data.GetDataPresent(DataFormats.FileDrop))await AddDiscs((string[])e.Data.GetData(DataFormats.FileDrop),setup);};
                Grid.SetColumn(border,i);cards.Children.Add(border);
            }
            panel.Children.Add(cards);
            var tip=Text("Without Samurai Warriors, turn its content off in Settings to play Xtreme Legends alone.\nPurgatory Castle needs both games. Without the HD pack, the original textures are used.",15,white);tip.Margin=new Thickness(18,21,18,0);panel.Children.Add(tip);body.Children.Add(panel);
            footer.Children.Add(Button("Find My Files",async()=>await SearchDiscs(setup)));
            footer.Children.Add(Button("Back",setup?(Action)Folder:MainView));
            footer.Children.Add(Button(setup?"Install":"Done",async()=>{if(setup)await StartInstall();else MainView();}));
        }
        void DrawDone(int warnings,string packProblem) {
            Frame("READY TO PLAY","Samurai Warriors is installed","done");
            var panel=new StackPanel{Width=810,HorizontalAlignment=HorizontalAlignment.Left};
            var banner=new DockPanel{Margin=new Thickness(17,5,0,18)};
            var icon=new System.Windows.Controls.Image{Source=Image("samurai.png"),Width=87,Height=87,Margin=new Thickness(0,0,24,0)};DockPanel.SetDock(icon,Dock.Left);banner.Children.Add(icon);
            var title=new StackPanel{VerticalAlignment=VerticalAlignment.Center};title.Children.Add(Serif("Ready for battle.",39));title.Children.Add(Text("Your collection. Your next legend.",18,white));banner.Children.Add(title);panel.Children.Add(banner);
            foreach(string[] g in new[]{new[]{"Complete version","The complete SW + XL experience."},new[]{"Samurai Warriors","Original stories, characters and battles."},new[]{"Purgatory Castle","An endless ascent with Japan's mightiest warriors."}}) {
                var row=new StackPanel{Margin=packProblem==null?new Thickness(22,5,0,10):new Thickness(22,2,0,5)};row.Children.Add(Serif(g[0],26));row.Children.Add(Text(g[1],15,muted));panel.Children.Add(row);
            }
            var location=Text("Open Samurai Warriors from your desktop or Start menu.",16,white);location.Margin=new Thickness(22,10,0,7);panel.Children.Add(location);
            playNow=new CheckBox{Content="Play now",IsChecked=true,Foreground=white,Margin=new Thickness(12,3,0,0)};panel.Children.Add(playNow);
            if(packProblem!=null){var hd=Text("The HD Texture Pack was not added. "+packProblem+" You can add it later with Add Discs.",14,gold);hd.Margin=new Thickness(22,7,0,0);panel.Children.Add(hd);}
            if(warnings>0){var note=Text("Old files were kept for safety. Details: migration-notes.txt in the game folder.",14,muted);note.Margin=new Thickness(22,7,0,0);panel.Children.Add(note);}
            body.Children.Add(panel);
            footer.Children.Add(Button("Finish",()=>{if(playNow.IsChecked==true)Process.Start(new ProcessStartInfo(Path.Combine(root,"Samurai Warriors.exe")){WorkingDirectory=root,UseShellExecute=true});Close();}));
        }
    }
}
