using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Samurai {
    // A picture of 8-bit red, green, blue and alpha, with the few operations the artwork needs.
    sealed class Picture {
        internal readonly int W,H; internal readonly byte[] P;
        internal Picture(int w,int h,byte[] p=null){W=w;H=h;P=p??new byte[w*h*4];}
        internal static Picture Load(Stream s) {
            using(s) {
                var f=new FormatConvertedBitmap(BitmapFrame.Create(s,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad),PixelFormats.Bgra32,null,0);
                var r=new Picture(f.PixelWidth,f.PixelHeight);f.CopyPixels(r.P,r.W*4,0);r.Swap();return r;
            }
        }
        void Swap(){for(int i=0;i<P.Length;i+=4){byte b=P[i];P[i]=P[i+2];P[i+2]=b;}}
        internal void Save(string file) {
            Directory.CreateDirectory(Path.GetDirectoryName(file));Swap();
            BitmapSource b=BitmapSource.Create(W,H,96,96,PixelFormats.Bgra32,null,P,W*4);BitmapEncoder e;
            if(file.EndsWith(".jpg")){b=new FormatConvertedBitmap(b,PixelFormats.Bgr24,null,0);e=new JpegBitmapEncoder{QualityLevel=95};}else e=new PngBitmapEncoder();
            b.Freeze();e.Frames.Add(BitmapFrame.Create(b));using(var f=File.Create(file))e.Save(f);
            Swap();
        }
        static byte Byte(double v){return (byte)(v<=0?0:v>=255?255:v+.5);}
        static double Lanczos(double x){x=Math.Abs(x);if(x<1e-9)return 1;if(x>=3)return 0;x*=Math.PI;return 3*Math.Sin(x)*Math.Sin(x/3)/(x*x);}
        static double Cubic(double x){x=Math.Abs(x);return x<1?(1.5*x-2.5)*x*x+1:x<2?((-.5*x+2.5)*x-4)*x+2:0;}
        // A part of the picture at another size. straight: colours are filtered apart from the transparency, as the console did.
        internal Picture Part(double x,double y,double w,double h,int width,int height,bool cubic=false,bool straight=false) {
            var source=new float[P.Length];
            for(int i=0;i<P.Length;i+=4){float a=P[i+3],k=straight?1:a/255;source[i]=P[i]*k;source[i+1]=P[i+1]*k;source[i+2]=P[i+2]*k;source[i+3]=a;}
            var middle=new float[width*H*4];Pass(source,W,H,middle,width,x,w,cubic,false);
            var end=new float[width*height*4];Pass(middle,H,width,end,height,y,h,cubic,true);
            var r=new Picture(width,height);
            for(int i=0;i<end.Length;i+=4){double a=end[i+3],k=straight?1:a<.5?0:255/a;r.P[i]=Byte(end[i]*k);r.P[i+1]=Byte(end[i+1]*k);r.P[i+2]=Byte(end[i+2]*k);r.P[i+3]=Byte(a);}
            return r;
        }
        internal Picture Size(int w,int h){return Part(0,0,W,H,w,h);}
        // One direction at a time: across the rows, or down the columns.
        static void Pass(float[] from,int length,int lines,float[] to,int size,double start,double span,bool cubic,bool down) {
            double scale=span/size,wide=Math.Max(1,scale),reach=(cubic?2:3)*wide;
            for(int o=0;o<size;o++) {
                double c=start+(o+.5)*scale;int first=Math.Max(0,(int)(c-reach+.5)),last=Math.Min(length,(int)(c+reach+.5));
                var k=new float[last-first];double sum=0;for(int i=first;i<last;i++)sum+=k[i-first]=(float)(cubic?Cubic((i+.5-c)/wide):Lanczos((i+.5-c)/wide));
                for(int i=0;i<k.Length;i++)k[i]/=(float)sum;
                for(int line=0;line<lines;line++) {
                    float r=0,g=0,b=0,a=0;int at=(down?first*lines+line:line*length+first)*4,step=(down?lines:1)*4;
                    for(int i=0;i<k.Length;i++,at+=step){float f=k[i];r+=from[at]*f;g+=from[at+1]*f;b+=from[at+2]*f;a+=from[at+3]*f;}
                    int d=(down?o*lines+line:line*size+o)*4;to[d]=r;to[d+1]=g;to[d+2]=b;to[d+3]=a;
                }
            }
        }
        internal double Gray(int i){return .299*P[i]+.587*P[i+1]+.114*P[i+2];}
        // Every colour through one function: red, green, blue and the gray level of the point.
        internal void Tone(Func<double,double,double> f){for(int i=0;i<P.Length;i+=4){double g=Gray(i);for(int c=0;c<3;c++)P[i+c]=Byte(f(P[i+c],g));}}
        internal void Sharpen(double radius,double amount,int threshold) {
            int n=(int)Math.Ceiling(radius*3);var k=Enumerable.Range(-n,2*n+1).Select(i=>Math.Exp(-i*i/(2*radius*radius))).ToArray();double sum=k.Sum();
            var a=new float[W*H*3];var b=new float[W*H*3];
            for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int c=0;c<3;c++){double v=0;for(int i=-n;i<=n;i++)v+=k[i+n]*P[(y*W+Math.Min(W-1,Math.Max(0,x+i)))*4+c];a[(y*W+x)*3+c]=(float)(v/sum);}
            for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int c=0;c<3;c++){double v=0;for(int i=-n;i<=n;i++)v+=k[i+n]*a[(Math.Min(H-1,Math.Max(0,y+i))*W+x)*3+c];b[(y*W+x)*3+c]=(float)(v/sum);}
            for(int i=0,j=0;i<P.Length;i+=4,j+=3)for(int c=0;c<3;c++){double d=P[i+c]-b[j+c];if(Math.Abs(d)>=threshold)P[i+c]=Byte(P[i+c]+d*amount);}
        }
        internal void Over(Picture top,int x0,int y0) {
            for(int y=0;y<top.H;y++)for(int x=0;x<top.W;x++) {
                int s=(y*top.W+x)*4,d=((y+y0)*W+x+x0)*4;double a=top.P[s+3]/255.0,under=P[d+3]/255.0,all=a+under*(1-a);if(all<=0)continue;
                for(int c=0;c<3;c++)P[d+c]=Byte((top.P[s+c]*a+P[d+c]*under*(1-a))/all);P[d+3]=Byte(all*255);
            }
        }
    }
    // The words on the pictures of the menus, drawn again with sharp edges. The HD interface ZIP brings only their shapes (how far each point is
    // from the edge of its letter, words-<picture>.png, and the strips that hold them, words.tsv, both made by recomp_tex/lettering/menu_words.py);
    // the colours, the outline and the shadow are learned here from the player's own disc.
    sealed class Words {
        readonly Picture shape; readonly List<int[]> strips;
        Words(Picture shape,List<int[]> strips){this.shape=shape;this.strips=strips;}
        internal static Words One(Picture shape,int x0,int y0,int x1,int y1){return new Words(shape,new List<int[]>{new[]{x0,y0,x1,y1}});}
        internal static Words Load(string folder,string picture) {
            string file=Path.Combine(folder,"words-"+picture+".png"),list=Path.Combine(folder,"words.tsv");if(!File.Exists(file)||!File.Exists(list))return null;
            return new Words(Picture.Load(File.OpenRead(file)),File.ReadAllLines(list).Select(l=>l.Split('\t')).Where(a=>a.Length==5&&a[0]==picture).Select(a=>a.Skip(1).Select(Int32.Parse).ToArray()).ToList());
        }
        // small: the picture of the disc. large: the same four times larger, where the words are drawn.
        internal void Draw(Picture small,Picture large) {
            if(shape.W!=small.W*4||shape.H!=small.H*4||large.W!=shape.W||large.H!=shape.H)throw new InvalidDataException("The HD interface does not fit the picture of the disc.");
            foreach(var s in strips)Strip(small,large,s[0],s[1],s[2],s[3]);
        }
        const int Far=49,Tall=13;
        void Strip(Picture small,Picture large,int x0,int y0,int x1,int y1) {
            int w=x1-x0,h=y1-y0;var far=new double[w*4,h*4];int top=h*4,end=0;
            for(int y=0;y<h*4;y++)for(int x=0;x<w*4;x++){far[x,y]=(shape.P[((y0*4+y)*shape.W+x0*4+x)*4]-128)/24.0;if(far[x,y]<0){top=Math.Min(top,y);end=Math.Max(end,y+1);}}
            if(end<=top)return;
            // the colour and transparency at each distance from the edge and each height of the letters
            var sum=new double[Far,Tall,4];var weight=new double[Far,Tall];var nearRow=new double[Tall];var wideRow=new double[Tall];
            for(int y=0;y<h;y++) {
                double v=Math.Max(0,Math.Min(1,((y+.5)*4-top)/(end-top)));
                for(int x=0;x<w;x++) {
                    double d=0;for(int i=0;i<16;i++)d+=far[x*4+i%4,y*4+i/4]/16;if(Math.Abs(d)>=3.2)continue;
                    int p=((y0+y)*small.W+x0+x)*4;double a=small.P[p+3]/255.0;
                    for(int j=0;j<Tall;j++){double t=v-j/12.0;nearRow[j]=Math.Exp(-t*t/(2*.09*.09));wideRow[j]=Math.Exp(-t*t/(2*.4*.4));}
                    for(int i=0;i<Far;i++) {
                        double u=d-(i/8.0-3),near=Math.Exp(-u*u/(2*.16*.16)),wide=1e-5*Math.Exp(-u*u/(2*.5*.5));
                        for(int j=0;j<Tall;j++) {
                            double k=near*nearRow[j]+wide*wideRow[j]+1e-12;weight[i,j]+=k;sum[i,j,3]+=k*a;
                            for(int c=0;c<3;c++)sum[i,j,c]+=k*a*small.P[p+c];
                        }
                    }
                }
            }
            for(int i=0;i<Far;i++)for(int j=0;j<Tall;j++)for(int c=0;c<4;c++)sum[i,j,c]/=weight[i,j];
            for(int y=0;y<h*4;y++) {
                double fj=Math.Min(11.999,12*Math.Max(0,Math.Min(1,(y+.5-top)/(end-top))));int j=(int)fj;fj-=j;
                for(int x=0;x<w*4;x++) {
                    double d=far[x,y],e=Math.Abs(d);e=e<.3?e*.62/.3:e<1.2?.62+(e-.3)*.58/.9:e; // a steeper edge than the console's
                    double fi=Math.Max(0,Math.Min(47.999,((d<0?-e:e)+3)*8));int i=(int)fi;fi-=i;
                    double t=Math.Max(0,Math.Min(1,(d-1.3)/.9));int p=((y0*4+y)*large.W+x0*4+x)*4;double under=large.P[p+3]/255.0,a=0;var q=new double[3];
                    for(int c=0;c<4;c++) {
                        double v=(sum[i,j,c]*(1-fi)+sum[i+1,j,c]*fi)*(1-fj)+(sum[i,j+1,c]*(1-fi)+sum[i+1,j+1,c]*fi)*fj;
                        v=v*(1-t)+(c<3?large.P[p+c]*under:under)*t;if(c<3)q[c]=v;else a=v;
                    }
                    for(int c=0;c<3;c++)large.P[p+c]=(byte)(a<1/512.0?0:Math.Max(0,Math.Min(255,q[c]/a+.5)));large.P[p+3]=(byte)Math.Max(0,Math.Min(255,a*255+.5));
                }
            }
        }
    }
    // Everything that is drawn by the games is taken from the player's discs, at installation time.
    // Our own pieces (flames, signs) are made by own_pieces.py.
    sealed class Artwork {
        // Table of {sector, sectors} inside each program, and the container it describes.
        static readonly Dictionary<string,string[]> Tables=new Dictionary<string,string[]>{{"sw1",new[]{"SLUS_208.78","2266B0","LINKDATA.BNS"}},{"xl",new[]{"SLUS_210.80","2396F0","LDAT_NA.BNS"}}};
        // The colour sets of the picture with the button symbols, and the name each one has while the game runs.
        const string Sheets="048c6f5ce4aef577:22 092a77ea8070df40:7 10208b81263cdef2:36 1039b89a44dcbe8e:26 1342dffa27ff4d6f:33 1694e5d3735572d3:50 1a82e5c495d08d67:60 1d5f2b6cc11945e4:3 2251f0ba2f64fd8d:5 30d50638d1b82031:16 "+
            "3ce083726f2e33e4:53 53c3669f64e99f37:34 5b95ecb7b7ac3380:21 5d67af3496786d60:35 5f0f5c724f51b459:37 72a069182ce3bb2e:0 889d19efc4978e35:11 8e256a1a14429967:2 98916c280694c905:1 997679243914bc60:18 "+
            "a64542686758da4e:44 c97237761ccea92d:9 da491c357a68ed92:65 dd8d84058d05e364:20 e70fb964a17c9f70:19 eb6995c77cdcc623:12 f411adb6769199b9:31 f47d22bafe0262f2:4 f4ab2f69a48ada57:78";
        internal static readonly string[] Sets={"xbox","shapes"};
        readonly Stream sw1,xl; readonly string art,textures;
        // art: where the launcher's pictures go. textures: the folder of that name being installed.
        internal Artwork(Stream sw1,Stream xl,string art,string textures){this.sw1=sw1;this.xl=xl;this.art=art;this.textures=textures;}
        internal void Run(CancellationToken cancel) {
            foreach(var step in new Action[]{()=>Portrait(4593,"846714e8ecccc062c3893baf4bf3787883772557","art-xl.png",950,1600),()=>Portrait(4606,"a776be3f1abad4d6d8ee0c70812c7be396ce6739","art-sw1.png",1100,1037),
                Castle,Paper,Highlight,Logos,Signs}){cancel.ThrowIfCancellationRequested();step();}
        }
        static uint U(byte[] b,int at){return BitConverter.ToUInt32(b,at);}
        // entry and part of a container; the picture is checked against the original disc.
        static byte[] Find(Stream disc,string game,int entry,int part,string sha1) {
            var table=Tables[game];long program=0,data=0;
            byte[] volume=Disc.Read(disc,16*2048,2048),dir=Disc.Read(disc,U(volume,158)*2048L,(int)U(volume,166));
            for(int i=0;i<dir.Length;) {
                if(dir[i]==0){i=(i/2048+1)*2048;continue;}
                string name=Encoding.ASCII.GetString(dir,i+33,dir[i+32]).Split(';')[0];
                if(name==table[0])program=U(dir,i+2)*2048L;else if(name==table[2])data=U(dir,i+2)*2048L;
                i+=dir[i];
            }
            long at=data+U(Disc.Read(disc,program+Convert.ToInt32(table[1],16)+8*entry,8),0)*2048L;
            if(part>=0)at+=U(Disc.Read(disc,at+4+4*part,4),0);
            byte[] head=Disc.Read(disc,at,32);long size=16+(long)U(head,16);
            if(size>4*1024*1024)size=32;
            byte[] b=Disc.Read(disc,at,(int)size);
            using(var sha=new SHA1Cng())if(BitConverter.ToString(sha.ComputeHash(b)).Replace("-","").ToLowerInvariant()!=sha1)
                throw new InvalidDataException("The "+(game=="xl"?"Xtreme Legends":"Samurai Warriors")+" disc image does not match the original USA disc. It may be damaged or modified. Please create the ISO again from your own disc.");
            return b;
        }
        static Picture Decode(byte[] b,int palette=0) {
            int pixels=(int)U(b,24),start=16+BitConverter.ToUInt16(b,28),w=BitConverter.ToUInt16(b,36),h=BitConverter.ToUInt16(b,38);bool eight=b[35]==5;
            int colours=eight?256:16,table=start+pixels+palette*colours*4;var r=new Picture(w,h);
            for(int i=0;i<w*h;i++) {
                int n=eight?b[start+i]:b[start+i/2]>>(i%2*4)&15;
                if(eight&&((n&24)==8||(n&24)==16))n^=24; // the console keeps these two groups of eight swapped
                for(int c=0;c<3;c++)r.P[i*4+c]=b[table+n*4+c];r.P[i*4+3]=(byte)Math.Min(255,b[table+n*4+3]*2);
            }
            return r;
        }
        static double Clip(double v){return v<0?0:v>1?1:v;}
        static double Smooth(double v){v=Clip(v);return v*v*(3-2*v);}
        void Portrait(int entry,string sha1,string name,int w,int h) {
            var a=Decode(Find(xl,"xl",entry,14,sha1));int x0=a.W,y0=a.H,x1=0,y1=0;
            for(int y=0;y<a.H;y++)for(int x=0;x<a.W;x++)if(a.P[(y*a.W+x)*4+3]>0){x0=Math.Min(x0,x);x1=Math.Max(x1,x+1);y0=Math.Min(y0,y);y1=Math.Max(y1,y+1);}
            a=a.Part(x0,y0,x1-x0,y1-y0,w,h);
            a.Tone((v,g)=>v*1.38);a.Tone((v,g)=>g+(v-g)*1.12);a.Sharpen(2.6,1.1,2);
            // they fade out before the bar at the bottom
            for(int y=0;y<h;y++){double f=Smooth((.835-y/(h-1.0))/.10);for(int x=0;x<w;x++){int i=(y*w+x)*4+3;a.P[i]=(byte)(a.P[i]*f);}}
            a.Save(Path.Combine(art,name));
        }
        void Paper() {
            var a=Decode(Find(xl,"xl",17,0,"f5b240986e7834e14dad86d866ab7b3f564c4639"));for(int i=3;i<a.P.Length;i+=4)a.P[i]=255;a=a.Size(1280,840);
            double[] dark={13,18,16},light={108,103,77};double sum=0;
            for(int i=0;i<a.P.Length;i+=4){double g=a.Gray(i)/255;for(int c=0;c<3;c++)a.P[i+c]=(byte)(dark[c]+(light[c]-dark[c])*g);sum+=a.Gray(i);}
            double mean=Math.Round(sum/(a.W*a.H));a.Tone((v,g)=>mean+(v-mean)*1.18);
            a.Save(Path.Combine(art,"menu-paper.jpg"));
        }
        void Castle() {
            const int w=840,h=720;var a=Decode(Find(xl,"xl",70,-1,"a7b8209e31bb25a13521cd5f61cbddaec1b2799e"));for(int i=3;i<a.P.Length;i+=4)a.P[i]=255;
            double part=a.H*(double)w/h;a=a.Part((a.W-part)*.5,0,part,a.H,w,h);
            var count=new int[256];for(int i=0;i<a.P.Length;i+=4)count[(int)a.Gray(i)]++;
            int low=0,high=255,cut=w*h/100;for(int n=0;low<255&&(n+=count[low])<=cut;)low++;for(int n=0;high>low+1&&(n+=count[high])<=cut;)high--;
            var fire=Picture.Load(Resources.Open("flames.png"));var glow=Picture.Load(Resources.Open("glow.png")).Part(0,0,210,180,w,h,true);
            double[] tone={95,140,205},add={4,9,24},light={8,50,120};
            for(int y=0;y<h;y++)for(int x=0;x<w;x++) {
                int i=(y*w+x)*4;double g=Math.Pow(Clip((Math.Floor(a.Gray(i))-low)/(high-low)),1.25),l=glow.P[i]/255.0,f=fire.P[i+3]/255.0;
                for(int c=0;c<3;c++){double v=(g*tone[c]+add[c])*(1+l*.9)+l*light[c];a.P[i+c]=(byte)Math.Max(0,Math.Min(255,v*(1-f)+fire.P[i+c]*f));}
                a.P[i+3]=(byte)(255*Smooth(x/(double)w/.42)*Smooth((y-5)/170.0)*Clip((575-y)/45.0));
            }
            a.Save(Path.Combine(art,"art-purgatory.png"));
        }
        // The light behind the selected option in the game's own menus, stretched so its bright core sits just left of the text.
        void Highlight() {
            const int w=2048,h=160;const double core=.24;var a=Decode(Find(xl,"xl",11,0,"e26b37b3b55224b7e155b79e978e89d5133ef5cb"));
            var k=Enumerable.Range(0,13).Select(i=>Math.Exp(-Math.Pow(-2+i/3.0,2))).ToArray();double sum=k.Sum();var line=new Picture(w,32);
            for(int y=0;y<32;y++) {
                var soft=new double[512,4]; // along the streaks, never across
                for(int x=0;x<512;x++)for(int i=0;i<13;i++){int from=x+i-6;if(from<0||from>511)continue;int p=(y*512+from)*4;for(int c=0;c<4;c++)soft[x,c]+=k[i]/sum*a.P[p+c]*(c<3?a.P[p+3]/255.0:1);}
                for(int x=0;x<w;x++) {
                    double u=x/(w-1.0),s=(u<core?u/core*.5:.5+(u-core)/(1-core)*.5)*511;int n=Math.Min(510,(int)s);double t=s-n,alpha=soft[n,3]*(1-t)+soft[n+1,3]*t;
                    for(int c=0;c<3;c++){double v=soft[n,c]*(1-t)+soft[n+1,c]*t;line.P[(y*w+x)*4+c]=(byte)Math.Min(255,alpha>.5?v*255/alpha+.5:new[]{24,94,235}[c]);}
                    line.P[(y*w+x)*4+3]=(byte)Math.Min(255,alpha+.5);
                }
            }
            var r=line.Part(0,0,w,32,w,h,true);
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){double u=x/(w-1.0),v=y/(h-1.0);int i=(y*w+x)*4+3;r.P[i]=(byte)(r.P[i]*Clip(u/.06)*Clip((1-u)/.08)*Clip(v/.06)*Clip((1-v)/.06)+.5);}
            r.Save(Path.Combine(art,"highlight.png"));
        }
        void Logos() {
            Decode(Find(sw1,"sw1",13,0,"ef197b87ce220cd85774c36487a2266f147d31b7")).Part(13,0,613,220,613,220).Save(Path.Combine(art,"logo.png"));
            // the brushed steel X of the Xtreme Legends logo, on a plate like the other icons
            var x=Decode(Find(xl,"xl",16,0,"717204d2e08fb988e8a9f8ca244bf1577ba21250")).Part(0,5,131,167.5,301,385);
            var keep=Picture.Load(Resources.Open("disc-mask.png"));for(int i=0;i<x.P.Length;i+=4)x.P[i+3]=(byte)(x.P[i+3]*keep.P[i]/255);
            var plate=Picture.Load(Resources.Open("disc-plate.png"));plate.Over(x,(512-301)/2,66);plate.Size(256,256).Save(Path.Combine(art,"disc-xl.png"));
        }
        // Purgatory Castle's army names are ours.
        void Signs() {
            Directory.CreateDirectory(Path.Combine(textures,"purgatory"));
            foreach(string key in new[]{"f55f756805698c46","6116c08179e62a1c"})Resources.Export("sign-"+key+".png",Path.Combine(textures,"purgatory\\purgatory_"+key+".png"));
        }
        // The game's picture with letters and button symbols, four times larger and with our icons in the places of the originals.
        // With HD textures the icons go on those pictures instead. The icons come in the HD interface ZIP (HdPack).
        internal static readonly string[] SheetKeys=Sheets.Split(' ').Select(s=>s.Split(':')[0]).ToArray();
        // The colour sets that hold no buttons: of the same picture (3), and of the one with the words of the menus (4).
        const string WordSheets="81d473364631af58:4:2 9ef827ddce4c428a:4:3 aa24bb0be3fb45d4:4:4 7ffcf6034c59c792:4:8 7db53bf083dda1d1:4:12 a3740a1202242916:4:14 83a49afab4b25b5e:4:15 86667ec6dcbac95c:4:18 82b0df825ee59efa:4:19 b9b44814e741f486:4:20 "+
            "3a4cddd16ccb56cf:4:21 1cdec0c2113bd00c:4:29 0b6127ad95679770:4:30 2e00ca1434e9754f:3:14 9c1dcc5b1c4bb603:3:17 39724a559c9a58c8:3:24 93f07367a6c2c921:3:25 91d1390c9bdeb759:3:28 ab4a44a56f4cf961:3:29 "+
            "8da7ced65280dff7:3:32 b6266c2cd328b260:3:38 03094760df4ddd60:3:39 4864167e4695ae46:3:40 6d6cfd0b2539282b:3:41 0bbcf7314f341ee3:3:42 3786a121bd8fab38:3:51 9a7e8140c8dcb0ac:3:52 32b756bbbae3fb4c:3:55 0e34551425321441:3:56 "+
            "39d9587281d65cb8:3:57 b7272fd46fd4cfda:3:58 7717ef0a75bb3fa3:3:62 f92d8c1f6416b693:3:68 ce69741f9fe3daf3:3:70 ead287c844c48094:3:71 93b6244d67bfe11d:3:72 a044fa937f4d38f2:3:73 041871d045cac12a:3:76 cfb7f1bf5d2a6e54:3:77";
        internal static readonly string[][] WordKeys=WordSheets.Split(' ').Select(s=>s.Split(':')).ToArray(); // name, entry, palette
        internal static void Lettering(Stream xl,string folder,string to,CancellationToken cancel) {
            foreach(string entry in new[]{"3","4"}) {
                var words=Words.Load(folder,entry=="3"?"hud":"menu");if(words==null)continue;
                byte[] atlas=Find(xl,"xl",Int32.Parse(entry),-1,entry=="3"?"358b8d62d98050148607a9423761803d84df31ca":"aa12ba5e1000f575ec1115d229ba78e7c56f04ea");
                Parallel.ForEach(WordKeys.Where(k=>k[1]==entry),new ParallelOptions{MaxDegreeOfParallelism=Math.Min(4,Environment.ProcessorCount),CancellationToken=cancel},k=>{
                    var small=Decode(atlas,Int32.Parse(k[2]));var large=small.Part(0,0,small.W,small.H,small.W*4,small.H*4,true,true);words.Draw(small,large);large.Save(Path.Combine(to,k[0]+".png"));
                });
            }
        }
        // The words that are pictures of their own (titles, names, battles): labels.tsv says where each one is on the discs, labels-<n>.png hold their
        // shapes; both are made by recomp_tex/lettering/package_labels.py. Returns their rows for the list of pictures.
        internal static List<string[]> Labels(string folder) {
            string list=Path.Combine(folder,"labels.tsv");if(!File.Exists(list))return new List<string[]>();
            var size=new Dictionary<string,string[]>();var rows=new List<string[]>();
            foreach(var a in File.ReadAllLines(list).Select(l=>l.Split('\t')))if(a[0]=="L")size[a[1]]=new[]{a[9],a[10]};else if(a[0]=="K")rows.Add(new[]{a[1],size[a[2]][0],size[a[2]][1],"0","0",a[1]+".png"});
            return rows;
        }
        internal static void Label(Func<string,Stream> disc,string folder,string to,CancellationToken cancel,Action<double> progress) {
            string list=Path.Combine(folder,"labels.tsv");if(!File.Exists(list))return;
            var lines=File.ReadAllLines(list).Select(l=>l.Split('\t')).ToList();var keys=lines.Where(a=>a[0]=="K").ToLookup(a=>a[2]);int done=0,all=lines.Count(a=>a[0]=="L");
            var sources=new Dictionary<string,Stream>();
            try {
                foreach(string name in new[]{"xl","sw1"})sources[name]=disc(name);
                foreach(var page in lines.Where(a=>a[0]=="L").GroupBy(a=>a[2])) {
                    var shapes=Picture.Load(File.OpenRead(Path.Combine(folder,"labels-"+page.Key+".png")));
                    Parallel.ForEach(page,new ParallelOptions{MaxDegreeOfParallelism=Environment.ProcessorCount,CancellationToken=cancel},a=>{
                        var n=a.Skip(3).Select(Int32.Parse).ToArray();int w=n[6],h=n[7],wide=(n[4]-n[2])*4,tall=(n[5]-n[3])*4; // px py x0 y0 x1 y1 w h
                        var shape=new Picture(w*4,h*4);for(int i=0;i<shape.P.Length;i++)shape.P[i]=255;
                        for(int y=0;y<tall;y++)Buffer.BlockCopy(shapes.P,((n[1]+y)*shapes.W+n[0])*4,shape.P,((n[3]*4+y)*shape.W+n[2]*4)*4,wide*4);
                        var words=Words.One(shape,n[2],n[3],n[4],n[5]);
                        foreach(var k in keys[a[1]]) {
                            var source=sources[k[3]];if(source==null)continue;byte[] b;long at=Convert.ToInt64(k[4],16);
                            lock(source){byte[] head=Disc.Read(source,at,48);if(Encoding.ASCII.GetString(head,0,4)!="TIM2"||BitConverter.ToUInt16(head,36)!=w||BitConverter.ToUInt16(head,38)!=h)throw new InvalidDataException("A disc image does not match the original USA disc. It may be damaged or modified. Please create the ISO again from your own disc.");b=Disc.Read(source,at,16+(int)U(head,16));}
                            var small=Decode(b,Int32.Parse(k[5]));var large=small.Part(0,0,w,h,w*4,h*4,true,true);words.Draw(small,large);large.Save(Path.Combine(to,k[1]+".png"));
                        }
                        progress(Interlocked.Increment(ref done)/(double)all);
                    });
                }
            } finally {foreach(var s in sources.Values)if(s!=null)s.Dispose();}
        }
        internal static void Buttons(Stream xl,string icon,string textures,string hd,CancellationToken cancel) {
            byte[] atlas=Find(xl,"xl",3,-1,"358b8d62d98050148607a9423761803d84df31ca");var plain=Decode(atlas);var words=Words.Load(icon,"hud");
            var icons=Sets.ToDictionary(s=>s,s=>Picture.Load(File.OpenRead(Path.Combine(icon,"icons-"+s+".png"))));
            // four at a time: each one takes about 40 MB
            Parallel.ForEach(Sheets.Split(' '),new ParallelOptions{MaxDegreeOfParallelism=Math.Min(4,Environment.ProcessorCount),CancellationToken=cancel},item=>{
                string key=item.Split(':')[0];int palette=Int32.Parse(item.Split(':')[1]);var original=Decode(atlas,palette);
                string better=hd==null?null:Path.Combine(hd,key+".png");Picture sheet=null;
                if(better!=null&&File.Exists(better)){sheet=Picture.Load(File.OpenRead(better));if(sheet.W!=2048||sheet.H!=1024)sheet=null;}
                if(sheet==null){sheet=original.Part(0,0,512,256,2048,1024,true,true);if(words!=null)words.Draw(original,sheet);}
                // what each gray of the plain picture becomes in this colour set, learned around the buttons
                var seen=new SortedDictionary<int,List<int>>();
                for(int y=128;y<168;y++)for(int x=0;x<120;x++){int i=(y*512+x)*4;if(plain.P[i+3]<=200)continue;List<int> at;if(!seen.TryGetValue(plain.P[i],out at))seen[plain.P[i]]=at=new List<int>();at.Add(i);}
                var level=seen.Keys.ToArray();var tint=new double[256,4];
                var middle=level.Select(l=>Enumerable.Range(0,4).Select(c=>{var v=seen[l].Select(i=>(int)original.P[i+c]).OrderBy(n=>n).ToArray();return (v[(v.Length-1)/2]+v[v.Length/2])/2.0;}).ToArray()).ToArray();
                for(int g=0;g<256;g++) {
                    int n=0;while(n<level.Length&&level[n]<g)n++;
                    double[] low=middle[Math.Max(0,n-1)],high=middle[Math.Min(n,level.Length-1)];
                    double t=n==0||n==level.Length?0:(g-level[n-1])/(double)(level[n]-level[n-1]);
                    for(int c=0;c<4;c++)tint[g,c]=low[c]+(high[c]-low[c])*t;
                }
                foreach(string set in Sets) {
                    var from=icons[set];var r=new Picture(2048,1024,(byte[])sheet.P.Clone());
                    Action<int,int,int,int,bool> cell=(sx,sy,x0,y0,tinted)=>{
                        for(int y=0;y<80;y++)for(int x=0;x<80;x++) {
                            int s=((sy+y)*320+sx+x)*4,d=((y0*4+y)*2048+x0*4+x)*4,g=from.P[s];
                            for(int c=0;c<3;c++)r.P[d+c]=tinted?(byte)tint[g,c]:from.P[s+c];r.P[d+3]=tinted?(byte)(tint[g,3]*from.P[s+3]/255):from.P[s+3];
                        }
                    };
                    for(int i=0;i<4;i++) {
                        bool own=palette==i+1; // each face is drawn in its own colours with one of the sets
                        cell(i*80,own?0:80,i*20,128,!own);
                        if(set=="xbox")cell(i*80,160,new[]{80,100,0,20}[i],i<2?128:148,true);
                    }
                    for(int x0=0;x0<320;x0+=160) { // start and back, over the ground this set has there
                        int b=(169*512+x0/4+1)*4;double ground=original.P[b+3];
                        for(int y=0;y<80;y++)for(int x=0;x<160;x++) {
                            int s=((240+y)*320+x0+x)*4,d=((168*4+y)*2048+x0+x)*4;double m=from.P[s+3]/255.0;
                            for(int c=0;c<3;c++)r.P[d+c]=(byte)(ground<8?from.P[s+c]:from.P[s+c]*m+original.P[b+c]*(1-m));r.P[d+3]=(byte)Math.Min(255,from.P[s+3]+ground*(1-m));
                        }
                    }
                    r.Save(Path.Combine(textures,"buttons_"+set+"\\"+key+".png"));
                }
            });
        }
    }
}
