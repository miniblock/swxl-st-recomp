using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Shell;

namespace Samurai {
    // The window has no Windows frame: the olive band at the top is the title bar.
    sealed partial class Shell {
        const double CanvasWidth=1100,CanvasHeight=720,BandBottom=98,Edge=6;
        readonly WindowChrome chrome=new WindowChrome{CaptionHeight=BandBottom,ResizeBorderThickness=new Thickness(Edge),GlassFrameThickness=new Thickness(0,0,0,1),CornerRadius=new CornerRadius(0),UseAeroCaptionButtons=false};
        Grid overlay,shellGrid; bool closeWhenStopped,confirmStop; string stopText=StopInstall;
        const string StopInstall="Everything goes back to how it was before. Your saves and disc images are safe.",StopPack="The game stays installed, without the new HD textures. You can add them later.";
        void InstallChrome() {
            Width=CanvasWidth;Height=CanvasHeight;MinWidth=720;MinHeight=472;
            WindowChrome.SetWindowChrome(this,chrome);
            SizeChanged+=(s,e)=>FitCaption();
            StateChanged+=(s,e)=>FitCaption();LocationChanged+=(s,e)=>{if(WindowState==WindowState.Maximized)FitCaption();};
            SourceInitialized+=(s,e)=>{
                // Windows 11 draws its own line around every window. Windows 10 does not know this setting and ignores it.
                try{int none=unchecked((int)0xFFFFFFFE);DwmSetWindowAttribute(new WindowInteropHelper(this).Handle,34,ref none,4);}catch(DllNotFoundException){}catch(EntryPointNotFoundException){}
                // A small screen or a large scale: start as large as the desktop allows, in the same proportion.
                Rect area=SystemParameters.WorkArea;
                double scale=Math.Min(1,Math.Min(area.Width*.96/CanvasWidth,area.Height*.96/CanvasHeight));
                if(scale<1&&!capture) {
                    Width=CanvasWidth*scale;Height=CanvasHeight*scale;
                    if(WindowStartupLocation==WindowStartupLocation.CenterScreen){Left=area.Left+(area.Width-Width)/2;Top=area.Top+(area.Height-Height)/2;}
                }
            };
        }
        // The page scales with the window, and so does the part that drags it.
        void FitCaption() {
            Thickness hidden=Hidden();
            if(shellGrid!=null)shellGrid.Margin=hidden;
            double width=ActualWidth-hidden.Left-hidden.Right,height=ActualHeight-hidden.Top-hidden.Bottom;
            if(width<1||height<1)return;
            double scale=Math.Min(width/CanvasWidth,height/CanvasHeight);
            chrome.CaptionHeight=Math.Max(1,hidden.Top+(height-CanvasHeight*scale)/2+BandBottom*scale-Edge);
        }
        // Windows places the edges of a maximized window outside the work area of its monitor: keep the page inside it.
        Thickness Hidden() {
            var source=PresentationSource.FromVisual(this) as HwndSource;
            if(WindowState!=WindowState.Maximized||source==null)return new Thickness(0);
            var info=new MonitorInfo{Size=Marshal.SizeOf(typeof(MonitorInfo))};Box window;
            if(!GetWindowRect(source.Handle,out window)||!GetMonitorInfo(MonitorFromWindow(source.Handle,2),ref info))return new Thickness(0);
            Matrix scale=source.CompositionTarget.TransformFromDevice;
            return new Thickness(Math.Max(0,info.Work.Left-window.Left)*scale.M11,Math.Max(0,info.Work.Top-window.Top)*scale.M22,
                Math.Max(0,window.Right-info.Work.Right)*scale.M11,Math.Max(0,window.Bottom-info.Work.Bottom)*scale.M22);
        }
        [StructLayout(LayoutKind.Sequential)]struct Box{public int Left,Top,Right,Bottom;}
        [StructLayout(LayoutKind.Sequential)]struct MonitorInfo{public int Size;public Box Monitor,Work;public uint Flags;}
        [DllImport("user32.dll")]static extern IntPtr MonitorFromWindow(IntPtr window,uint flags);
        [DllImport("user32.dll")]static extern bool GetMonitorInfo(IntPtr monitor,ref MonitorInfo info);
        [DllImport("user32.dll")]static extern bool GetWindowRect(IntPtr window,out Box box);
        [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr window,int attribute,ref int value,int size);
        Button TitleButton(string name,string shape,Action action) {
            var b=new Button{Width=38,Height=38,MinWidth=0,Padding=new Thickness(0),Margin=new Thickness(4,0,0,0),
                Content=new System.Windows.Shapes.Path{Data=Geometry.Parse(shape),Stroke=new SolidColorBrush(Color.FromRgb(240,238,221)),StrokeThickness=1.7,Width=16,Height=16,StrokeStartLineCap=PenLineCap.Round,StrokeEndLineCap=PenLineCap.Round}};
            b.Click+=(s,e)=>action();
            AutomationProperties.SetName(b,name);KeyboardNavigation.SetTabIndex(b,1000);WindowChrome.SetIsHitTestVisibleInChrome(b,true);
            return b;
        }
        StackPanel TitleButtons() {
            var panel=new StackPanel{Orientation=Orientation.Horizontal,HorizontalAlignment=HorizontalAlignment.Right,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(0,0,-9,0)};
            panel.Children.Add(TitleButton("Minimize","M 1,11 L 15,11",()=>WindowState=WindowState.Minimized));
            panel.Children.Add(TitleButton("Close","M 2,2 L 14,14 M 14,2 L 2,14",Close));
            return panel;
        }
        // Close and Cancel ask the same question while files are being installed.
        void AskStop(bool close) {
            if(operation==null)return;
            if(!confirmStop){Stop(close);return;}
            if(overlay!=null){closeWhenStopped|=close;return;}
            closeWhenStopped=close;
            overlay=new Grid{Margin=new Thickness(-2000),Background=new SolidColorBrush(Color.FromArgb(190,5,9,9))};
            KeyboardNavigation.SetTabNavigation(overlay,KeyboardNavigationMode.Cycle);
            var box=new Border{Width=640,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center,Background=new SolidColorBrush(Color.FromRgb(35,41,24)),
                BorderBrush=new SolidColorBrush(Color.FromRgb(196,197,172)),BorderThickness=new Thickness(0,1,0,1),Padding=new Thickness(28,22,28,18)};
            var content=new StackPanel();content.Children.Add(Serif("Stop before it is finished?",30));
            var text=Text(stopText,16,white);text.Margin=new Thickness(0,12,0,18);content.Children.Add(text);
            var row=new StackPanel{Orientation=Orientation.Horizontal,Margin=new Thickness(-14,0,0,0)};
            var keep=Button("Keep Going",CloseOverlay);row.Children.Add(keep);row.Children.Add(Button("Stop",()=>Stop(closeWhenStopped)));
            content.Children.Add(row);box.Child=content;overlay.Children.Add(box);canvas.Children.Add(overlay);keep.Focus();
        }
        void CloseOverlay() {if(overlay!=null){canvas.Children.Remove(overlay);overlay=null;}closeWhenStopped=false;}
        void Stop(bool close) {
            CloseOverlay();closeWhenStopped=close;
            if(operation!=null){operation.Cancel();if(subtitle!=null)subtitle.Text="Stopping safely. Please wait...";}
        }
        // Called when the work has ended and nothing is pending. True when the player had asked to close.
        bool ClosedAfterStop() {if(!closeWhenStopped)return false;closeWhenStopped=false;Close();return true;}
    }
}
