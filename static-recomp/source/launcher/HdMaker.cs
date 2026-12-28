using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace Samurai {
    // Makes the high-detail textures on this PC: takes the originals from the player's discs and enlarges them with AI on the graphics card.
    // Finished textures wait in .hd-work, so stopping loses only the group in progress.
    sealed class HdMaker {
        internal const string WorkName=".hd-work",Tools="bin\\upscaler"; internal const long Space=1500L*1024*1024;
        const int Pad=16,Group=32;
        sealed class Item {internal string Key,Sum;internal int W,H,Scale,X,Y;}
        sealed class Source {
            internal string Game;internal long At,PaletteAt;internal int Palette,X,Y,W,H;internal readonly List<Item> Items=new List<Item>();
            internal int Border{get{return Math.Min(Pad,Math.Min(W,H));}}
            internal long Pixels{get{return (W+2L*Border)*(H+2L*Border);}}
        }
        static List<Source> Sources() {
            var all=new Dictionary<string,Source>();
            foreach(string line in Resources.Text("hd-map.tsv").Split('\n')) {
                string[] a=line.TrimEnd('\r').Split('\t');if(a.Length!=15)continue;
                string id=String.Join(" ",a.Skip(4).Take(8));Source s;
                if(!all.TryGetValue(id,out s))all[id]=s=new Source{Game=a[4],At=Hex(a[5]),Palette=Int32.Parse(a[6]),PaletteAt=Hex(a[7]),X=Int32.Parse(a[8]),Y=Int32.Parse(a[9]),W=Int32.Parse(a[10]),H=Int32.Parse(a[11])};
                s.Items.Add(new Item{Key=a[0],W=Int32.Parse(a[1]),H=Int32.Parse(a[2]),Scale=Int32.Parse(a[3]),X=Int32.Parse(a[12]),Y=Int32.Parse(a[13]),Sum=a[14]});
            }
            return all.Values.ToList();
        }
        static long Hex(string s){return Int64.Parse(s,NumberStyles.HexNumber,CultureInfo.InvariantCulture);}
        // --- Pictures of the discs: TIM2, and the pictures inside character models (tm3)
        static byte[] Colours(byte[] b,int at,int n,int kind) {
            var r=new byte[n*4];
            for(int i=0;i<n;i++) {
                int d=n==256&&((i&24)==8||(i&24)==16)?i^24:i;
                if(kind==1){int v=BitConverter.ToUInt16(b,at+i*2);r[d*4]=(byte)((v&31)<<3);r[d*4+1]=(byte)((v>>5&31)<<3);r[d*4+2]=(byte)((v>>10&31)<<3);r[d*4+3]=(byte)((v>>15)*255);}
                else{for(int c=0;c<3;c++)r[d*4+c]=b[at+i*4+c];r[d*4+3]=(byte)Math.Min(255,b[at+i*4+3]*2);}
            }
            return r;
        }
        sealed class Raw {internal int W,H;internal byte[] Index,Direct;internal Func<int,byte[]> Palette;}
        static Raw Open(Stream disc,long at) {
            byte[] head=Disc.Read(disc,at,64);
            if(head[0]=='t'&&head[1]=='m'&&head[2]=='3')return Model(disc,at);
            if(head[0]!='T'||head[1]!='I'||head[2]!='M'||head[3]!='2')throw Wrong();
            int colours=BitConverter.ToInt32(head,20),pixels=BitConverter.ToInt32(head,24),start=16+BitConverter.ToUInt16(head,28),kind=head[34]&7,type=head[35];
            var r=new Raw{W=BitConverter.ToUInt16(head,36),H=BitConverter.ToUInt16(head,38)};long total=(long)start+pixels+colours;
            if(colours<0||pixels<0||total>16*1024*1024)throw Wrong();
            byte[] b=Disc.Read(disc,at,(int)total);
            if(type==3){r.Direct=new byte[r.W*r.H*4];Array.Copy(b,start,r.Direct,0,r.Direct.Length);for(int i=3;i<r.Direct.Length;i+=4)r.Direct[i]=(byte)Math.Min(255,r.Direct[i]*2);return r;}
            int n=type==4?16:256;r.Palette=p=>Colours(b,start+pixels+p*n*(kind==1?2:4),n,kind);
            if(type==4||type==5){r.H=Math.Min(r.H,pixels*(type==4?2:1)/Math.Max(1,r.W));r.Index=new byte[r.W*r.H];for(int i=0;i<r.Index.Length;i++)r.Index[i]=type==5?b[start+i]:(byte)(b[start+i/2]>>(i%2*4)&15);}
            return r;
        }
        static Raw Model(Stream disc,long at) {
            byte[] b=Disc.Read(disc,at,(int)Math.Min(4*1024*1024,disc.Length-at));int p=0x20;var set=new ulong[256];
            var images=new List<int[]>(); // width, height, place
            while(p+16<b.Length&&b[p+15]==0x50&&images.Count<16) {
                int q=p+16,end=q+BitConverter.ToUInt16(b,p+12)*16;
                while(q<end) {
                    ulong lo=BitConverter.ToUInt64(b,q);int n=(int)(lo&0x7FFF),flag=(int)(lo>>58&3);q+=16;
                    if(flag==0)for(int i=0;i<n;i++,q+=16)set[b[q+8]]=BitConverter.ToUInt64(b,q);
                    else if(flag==2){images.Add(new[]{(int)(set[0x52]&0xFFFFFFFF),(int)(set[0x52]>>32),q});q+=n*16;}
                    else throw Wrong();
                }
                p=end;
            }
            if(images.Count<2)throw Wrong();
            var r=new Raw{W=images[0][0],H=images[0][1]};r.Index=new byte[r.W*r.H];Array.Copy(b,images[0][2],r.Index,0,r.Index.Length);
            r.Palette=wanted=>{
                foreach(var image in images.Skip(1))for(int x=0;x<image[0];x+=16)if(wanted--==0) { // 16 x 16 colours each, side by side
                    var t=new byte[1024];for(int y=0;y<16;y++)Array.Copy(b,image[2]+(y*image[0]+x)*4,t,y*64,64);return Colours(t,0,256,3);
                }
                throw Wrong();
            };
            return r;
        }
        static Exception Wrong(){return new InvalidDataException("A picture on the disc image is damaged. Please create the ISO again from your own disc.");}
        static Picture Take(Stream disc,Source s) {
            var raw=Open(disc,s.At);var r=new Picture(s.W,s.H);
            byte[] palette=raw.Direct!=null?null:(s.PaletteAt==s.At?raw:Open(disc,s.PaletteAt)).Palette(s.Palette);
            if(s.X+s.W>raw.W||s.Y+s.H>raw.H)throw Wrong();
            for(int y=0;y<s.H;y++)for(int x=0;x<s.W;x++){int from=(s.Y+y)*raw.W+s.X+x;if(palette!=null)Array.Copy(palette,raw.Index[from]*4,r.P,(y*s.W+x)*4,4);else Array.Copy(raw.Direct,from*4,r.P,(y*s.W+x)*4,4);}
            using(var sha=new SHA1Cng())if(BitConverter.ToString(sha.ComputeHash(r.P)).Replace("-","").Substring(0,12).ToLowerInvariant()!=s.Items[0].Sum)throw Wrong();
            return r;
        }
        // Colour spreads under the transparent parts so no dark edges appear, and the border repeats the other side: most textures are tiled.
        static Picture Prepare(Picture a,int border) {
            var known=new bool[a.W*a.H];var rgb=(byte[])a.P.Clone();int left=0;for(int i=0;i<known.Length;i++)if(a.P[i*4+3]>0)known[i]=true;else left++;
            int[] dy={1,-1,0,0,1,-1,1,-1},dx={0,0,1,-1,1,-1,-1,1};
            if(left<known.Length)while(left>0) {
                var next=(bool[])known.Clone();
                for(int y=0;y<a.H;y++)for(int x=0;x<a.W;x++){int i=y*a.W+x;if(known[i])continue;for(int k=0;k<8;k++){int j=(y-dy[k]+a.H)%a.H*a.W+(x-dx[k]+a.W)%a.W;if(!known[j])continue;for(int c=0;c<3;c++)rgb[i*4+c]=rgb[j*4+c];next[i]=true;left--;break;}}
                known=next;
            }
            var r=new Picture(a.W+2*border,a.H+2*border);
            for(int y=0;y<r.H;y++)for(int x=0;x<r.W;x++){int from=((y-border+a.H)%a.H*a.W+(x-border+a.W)%a.W)*4,to=(y*r.W+x)*4;for(int c=0;c<3;c++)r.P[to+c]=rgb[from+c];r.P[to+3]=255;}
            return r;
        }
        // --- The upscaler: Real-ESRGAN for any graphics card with Vulkan, UltraMix Balanced model
        [DllImport("kernel32.dll")] static extern uint SetErrorMode(uint mode);
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint state);
        static bool Vulkan{get{return File.Exists(Path.Combine(Environment.SystemDirectory,"vulkan-1.dll"));}}
        static void Empty(string dir) {
            Directory.CreateDirectory(dir);
            foreach(string f in Directory.GetFiles(dir))for(int n=0;;n++)try{File.Delete(f);break;}catch(IOException){if(n>20)throw;Thread.Sleep(100);}catch(UnauthorizedAccessException){if(n>20)throw;Thread.Sleep(100);}
        }
        static bool Enlarge(string tools,string input,string output,int tile,CancellationToken cancel,Action poll) {
            var s=new ProcessStartInfo(Path.Combine(tools,"realesrgan-ncnn-vulkan.exe"),"-i "+Command.Quote(input)+" -o "+Command.Quote(output)+" -m models -n ultramix-balanced-4x -s 4 -f png"+(tile>0?" -t "+tile:"")){WorkingDirectory=tools,UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true};
            if(!Vulkan)return false;
            SetErrorMode(3); // a driver that fails ends the tool, without a window to close
            using(var p=new Process{StartInfo=s}) {
                p.OutputDataReceived+=(o,e)=>{};p.ErrorDataReceived+=(o,e)=>{};p.Start();p.BeginOutputReadLine();p.BeginErrorReadLine();
                try{p.PriorityClass=ProcessPriorityClass.BelowNormal;}catch(InvalidOperationException){}
                while(!p.WaitForExit(400)) {
                    if(cancel.IsCancellationRequested){try{p.Kill();}catch(InvalidOperationException){}p.WaitForExit();cancel.ThrowIfCancellationRequested();}
                    if(poll!=null)poll();
                }
                return p.ExitCode==0;
            }
        }
        // Minutes this PC needs, from a short trial with our own pictures. Null when the graphics card cannot do it.
        internal static double? Estimate(string tools,string scratch,CancellationToken cancel) {
            if(!Vulkan)return null;Directory.CreateDirectory(scratch);string input=Path.Combine(scratch,"in"),output=Path.Combine(scratch,"out");
            try {
                Func<int,double> trial=n=>{
                    Empty(input);Empty(output);
                    var own=Picture.Load(Resources.Open("disc-hd.png")).Size(160,160);for(int i=0;i<own.P.Length;i+=4)own.P[i+3]=255;
                    for(int i=0;i<n;i++)own.Save(Path.Combine(input,i+".png"));
                    var clock=Stopwatch.StartNew();if(!Enlarge(tools,input,output,0,cancel,null)||Directory.GetFiles(output).Length!=n)return -1;
                    return Mean(Picture.Load(File.OpenRead(Path.Combine(output,"0.png"))))<1?-1:clock.Elapsed.TotalSeconds;
                };
                double one=trial(1);if(one<0)return null;double many=trial(17);if(many<0)return null;
                double perPixel=Math.Max(.1,many-one)/(16*160*160);
                return (Sources().Sum(s=>s.Pixels)*perPixel*1.15+60)/60;
            }finally{try{Directory.Delete(scratch,true);}catch(IOException){}catch(UnauthorizedAccessException){}}
        }
        static double Mean(Picture p){long n=0;for(int i=0;i<p.P.Length;i+=4)n+=p.P[i]+p.P[i+1]+p.P[i+2];return n/(p.P.Length*.75);}
        internal static string Scratch(){return Path.Combine(Path.GetTempPath(),"SamuraiWarriors-HD-"+Guid.NewGuid().ToString("N"));}
        internal static string Say(double minutes){return minutes<1.5?"about a minute":"about "+Math.Ceiling(minutes)+" minutes";}
        internal static bool Started(string root){return Directory.Exists(Path.Combine(root,WorkName));}
        internal static string Folder(string root){return Path.Combine(root,WorkName+"\\textures");}
        internal static void Clean(string root) {
            string work=Path.Combine(root,WorkName);if(!Directory.Exists(work))return;
            foreach(string f in Directory.GetFiles(work,"*",SearchOption.AllDirectories)){SafePath.Check(root,f);File.Delete(f);}
            Install.RemoveEmpty(work);
        }
        // Leaves every texture and their list in Folder(root).
        internal static void Make(string root,CancellationToken cancel,Action<double,string> progress) {
            SetThreadExecutionState(0x80000001); // the PC does not go to sleep half way
            try{Work(root,cancel,progress);}finally{SetThreadExecutionState(0x80000000);}
        }
        static void Work(string root,CancellationToken cancel,Action<double,string> progress) {
            root=Path.GetFullPath(root);string tools=Path.Combine(root,Tools),work=Path.Combine(root,WorkName),done=Folder(root),input=Path.Combine(work,"in"),output=Path.Combine(work,"out");
            if(!File.Exists(Path.Combine(tools,"realesrgan-ncnn-vulkan.exe")))throw new FileNotFoundException("The texture tools are missing. Please run Setup again.");
            if(Install.Free(root)<Space)throw new IOException("The HD textures need "+Disc.Size(Space)+" of free space.");
            SafePath.Check(root,done);Directory.CreateDirectory(done);
            var all=Sources();long total=all.Sum(s=>s.Pixels),ready=0;
            var left=all.Where(s=>s.Items.Any(i=>!File.Exists(Path.Combine(done,i.Key+".png")))).OrderBy(s=>s.At).ToList();ready=total-left.Sum(s=>s.Pixels);
            var clock=Stopwatch.StartNew();long before=ready;
            Action<long> tell=now=>{
                string time="";if(clock.Elapsed.TotalSeconds>20&&now>before){double minutes=clock.Elapsed.TotalMinutes*(total-now)/(now-before);time=minutes<1?" - less than a minute left":" - about "+Math.Ceiling(minutes)+" min left";}
                progress((double)now/total,"Creating HD textures: "+(int)(100.0*now/total)+"%"+time);
            };
            using(var sw1=Disc.OpenSource(Path.Combine(root,"discs\\SW1.iso")))using(var xl=Disc.OpenSource(Path.Combine(root,"discs\\SW-XL.iso")))
            for(int g=0;g<left.Count;) {
                cancel.ThrowIfCancellationRequested();tell(ready);
                var group=new List<Source>();long size=0;while(g<left.Count&&group.Count<Group&&size<1500000){size+=left[g].Pixels;group.Add(left[g++]);}
                Empty(input);Empty(output);
                var original=new Picture[group.Count];var small=new Picture[group.Count];
                for(int i=0;i<group.Count;i++){original[i]=Take(group[i].Game=="xl"?xl:sw1,group[i]);(small[i]=Prepare(original[i],group[i].Border)).Save(Path.Combine(input,i+".png"));}
                Enlarge(tools,input,output,0,cancel,()=>{int n=Directory.GetFiles(output,"*.png").Length;tell(ready+size*n/group.Count);});
                Check(tools,work,input,output,small,cancel);
                Parallel.For(0,group.Count,new ParallelOptions{MaxDegreeOfParallelism=Math.Min(4,Environment.ProcessorCount),CancellationToken=cancel},i=>{
                    var s=group[i];var big=Picture.Load(File.OpenRead(Path.Combine(output,i+".png")));int b=s.Border;
                    if(big.W!=(s.W+2*b)*4||big.H!=(s.H+2*b)*4)throw new InvalidDataException("The graphics card returned a wrong picture. Update its driver and try again.");
                    foreach(int scale in s.Items.Select(t=>t.Scale).Distinct()) {
                        var part=big.Part(b*4,b*4,s.W*4,s.H*4,s.W*scale,s.H*scale);
                        if(original[i].P.Where((v,n)=>n%4==3).Any(v=>v<255)){var alpha=original[i].Part(0,0,s.W,s.H,part.W,part.H,false,true);for(int n=3;n<part.P.Length;n+=4)part.P[n]=alpha.P[n];}
                        foreach(var t in s.Items.Where(t=>t.Scale==scale)) {
                            var whole=part;
                            if(t.X!=0||t.Y!=0||t.W!=s.W||t.H!=s.H){whole=new Picture(t.W*scale,t.H*scale);int width=Math.Min(part.W,whole.W-t.X*scale)*4;for(int y=0;y<part.H&&y+t.Y*scale<whole.H;y++)Array.Copy(part.P,y*part.W*4,whole.P,((y+t.Y*scale)*whole.W+t.X*scale)*4,width);}
                            string file=Path.Combine(done,t.Key+".png"),half=Path.Combine(work,t.Key+".half.png");whole.Save(half);if(File.Exists(file))File.Delete(file);File.Move(half,file);
                        }
                    }
                });
                ready+=size;
            }
            foreach(string d in new[]{"in","out","again","better"})Empty(Path.Combine(work,d));
            File.WriteAllText(Path.Combine(done,"textures_index.tsv"),"# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path\n"+String.Join("\n",all.SelectMany(s=>s.Items).OrderBy(t=>t.Key,StringComparer.Ordinal).Select(t=>t.Key+"\t"+t.W+"\t"+t.H+"\t0\t0\t"+t.Key+".png"))+"\n");
            File.Copy(Path.Combine(root,"textures\\purgatory\\textures_check.tsv"),Path.Combine(done,"textures_check.tsv"),true);
            progress(1,"HD textures ready");
        }
        // Graphics cards sometimes return noise or a black picture, above all when they are busy with something else.
        // A good result shrunk to the original size is the original again: compared as a whole and in squares of 16 points.
        static bool Good(Picture small,string file) {
            if(!File.Exists(file))return false;
            Picture big;try{big=Picture.Load(File.OpenRead(file));}catch(FileFormatException){return false;}catch(NotSupportedException){return false;}catch(IOException){return false;}
            if(big.W!=small.W*4||big.H!=small.H*4)return false;
            int across=(small.W+15)/16;var square=new double[across*((small.H+15)/16)];double all=0;
            for(int y=0;y<small.H;y++)for(int x=0;x<small.W;x++) {
                double d=0;for(int c=0;c<3;c++){int sum=0;for(int v=0;v<4;v++)for(int u=0;u<4;u++)sum+=big.P[((y*4+v)*big.W+x*4+u)*4+c];d+=Math.Abs(sum/16.0-small.P[(y*small.W+x)*4+c]);}
                all+=d/3;square[y/16*across+x/16]+=d/3;
            }
            return all/(small.W*small.H)<=8&&square.Max()/256<=25;
        }
        // Every picture that is not good is made again. The few that never are get a plain enlargement.
        static void Check(string tools,string work,string input,string output,Picture[] small,CancellationToken cancel) {
            string again=Path.Combine(work,"again"),better=Path.Combine(work,"better");
            Func<IEnumerable<int>,List<int>> wrong=list=>list.AsParallel().WithDegreeOfParallelism(Math.Min(4,Environment.ProcessorCount)).Where(i=>!Good(small[i],Path.Combine(output,i+".png"))).ToList();
            var bad=wrong(Enumerable.Range(0,small.Length));bool any=bad.Count<small.Length;
            foreach(int tile in new[]{0,0,128,64}) {
                if(bad.Count==0)break;
                Empty(again);Empty(better);foreach(int i in bad)File.Copy(Path.Combine(input,i+".png"),Path.Combine(again,i+".png"));
                Enlarge(tools,again,better,tile,cancel,null);
                foreach(int i in bad){string f=Path.Combine(better,i+".png");if(File.Exists(f))File.Copy(f,Path.Combine(output,i+".png"),true);}
                bad=wrong(bad);any|=bad.Count<small.Length;Repeated++;
            }
            if(!any&&small.Length>3)throw new InvalidOperationException("The graphics card could not create the HD textures. Close other programs that use it, or update its driver, and try again. The game works without them.");
            foreach(int i in bad){small[i].Part(0,0,small[i].W,small[i].H,small[i].W*4,small[i].H*4,true).Save(Path.Combine(output,i+".png"));Plain++;}
        }
        internal static int Repeated,Plain;
    }
}
