using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace Samurai {
    // The optional texture pack: a plain ZIP the player provides, recognized by the manifest inside it, never by its name.
    sealed class HdPack {
        internal const string ManifestName="hd-pack.tsv",ReadmeName="README.txt",Product="Samurai Warriors HD Pack";
        const int Format=1,MaxFiles=20000; const long MaxFile=64L*1024*1024,MaxTotal=4L*1024*1024*1024;
        internal const string Index="textures\\textures_index.tsv",Check="textures\\textures_check.tsv";
        static readonly Regex Allowed=new Regex(@"^textures\\([0-9a-f]{16}\.png|textures_index\.tsv|textures_check\.tsv)$");
        static readonly string[] Variants={"","_xbox","_shapes"};
        internal string FileName,Version; internal long Expanded;
        internal readonly Dictionary<string,KeyValuePair<long,string>> Files=new Dictionary<string,KeyValuePair<long,string>>(StringComparer.OrdinalIgnoreCase);

        // The index is written last on installation and removed first, so its presence means a usable pack.
        internal static bool Installed(string root) { return File.Exists(Path.Combine(root,Index)); }
        internal static bool Owns(string rel) { return Allowed.IsMatch(rel.Replace('/','\\')); }
        internal static bool LooksLikeZip(string path) {
            using(var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)) return f.ReadByte()=='P'&&f.ReadByte()=='K';
        }
        internal static HdPack Inspect(string path) {
            ZipArchive zip;
            try { zip=ZipFile.OpenRead(path); }
            catch(InvalidDataException) { throw new InvalidDataException("This ZIP file is incomplete or damaged. Please copy or download it again."); }
            using(zip) return Inspect(zip,path);
        }
        static HdPack Inspect(ZipArchive zip,string path) {
            const string damaged="The HD Texture Pack is incomplete or damaged. Please copy or download it again.";
            ZipArchiveEntry list=null;
            try { list=zip.GetEntry(ManifestName); }
            catch(InvalidDataException) { throw new InvalidDataException(damaged); }
            if(list==null) throw new InvalidDataException("This ZIP file is not the "+Product+". Choose the original ZIP, without unpacking or repacking it.");
            if(list.Length>8*1024*1024) throw new InvalidDataException(damaged);
            var pack=new HdPack{FileName=Path.GetFullPath(path)};
            string[] lines;
            try {
                using(var input=list.Open()) lines=new UTF8Encoding(false,true).GetString(ReadAll(input,list.Length)).Split('\n').Select(s=>s.TrimEnd('\r')).ToArray();
            } catch(ArgumentException) { throw new InvalidDataException(damaged); }
            int format=0;string product=null;
            foreach(string line in lines) {
                if(line.Length==0||line[0]=='#') continue;
                string[] a=line.Split('\t');
                if(a.Length==2) { if(a[0]=="format")Int32.TryParse(a[1],out format);else if(a[0]=="product")product=a[1];else if(a[0]=="version")pack.Version=a[1];continue; }
                if(product!=Product) throw new InvalidDataException("This ZIP file is not the "+Product+".");
                if(format!=Format) throw new InvalidDataException("This HD Texture Pack was made for a different version of Samurai Warriors. Please update the game first.");
                long size;string rel=a[0].Replace('/','\\');
                if(a.Length!=3||!Int64.TryParse(a[1],out size)||size<0||size>MaxFile||!Regex.IsMatch(a[2],"^([0-9A-F]{2}-){31}[0-9A-F]{2}$")) throw new InvalidDataException(damaged);
                if(!Allowed.IsMatch(rel)) throw new InvalidDataException("This HD Texture Pack contains an unexpected file and was not used: "+a[0]);
                if(pack.Files.ContainsKey(rel)||pack.Files.Count>=MaxFiles||(pack.Expanded+=size)>MaxTotal) throw new InvalidDataException(damaged);
                pack.Files[rel]=new KeyValuePair<long,string>(size,a[2]);
            }
            if(!pack.Files.ContainsKey(Index)||!pack.Files.ContainsKey(Check)) throw new InvalidDataException(damaged);
            // Every entry of the ZIP must be announced, with its size: nothing extra, missing or repeated.
            var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach(var e in zip.Entries) {
                if(e.FullName==ManifestName||e.FullName==ReadmeName) continue;
                string rel=e.FullName.Replace('/','\\');KeyValuePair<long,string> expected;
                if(!pack.Files.TryGetValue(rel,out expected)) throw new InvalidDataException("This HD Texture Pack contains an unexpected file and was not used: "+e.FullName);
                if(!seen.Add(rel)||e.Length!=expected.Key) throw new InvalidDataException(damaged);
            }
            if(seen.Count!=pack.Files.Count) throw new InvalidDataException(damaged);
            return pack;
        }
        static byte[] ReadAll(Stream input,long length) {
            var bytes=new byte[length];int n=0,k;
            while(n<length&&(k=input.Read(bytes,n,(int)length-n))>0) n+=k;
            if(n!=length) throw new InvalidDataException("The HD Texture Pack is incomplete or damaged. Please copy or download it again.");
            return bytes;
        }
        internal void Extract(string stage,CancellationToken cancel,Action<double,string> progress) {
            using(var zip=ZipFile.OpenRead(FileName)) {
                var now=Inspect(zip,FileName); // the file may have changed since it was chosen
                Files.Clear();foreach(var f in now.Files)Files[f.Key]=f.Value;Expanded=now.Expanded;
                long done=0;var buffer=new byte[1024*1024];int count=0;
                foreach(var e in zip.Entries) {
                    cancel.ThrowIfCancellationRequested();
                    if(e.FullName==ManifestName||e.FullName==ReadmeName) continue;
                    string rel=e.FullName.Replace('/','\\');var expected=Files[rel];
                    string dest=SafePath.Under(stage,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));
                    string hash;long written=0;
                    try {
                        using(var sha=new SHA256Cng())using(var input=e.Open())using(var output=new FileStream(dest,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                            int n;
                            while((n=input.Read(buffer,0,buffer.Length))>0) {
                                cancel.ThrowIfCancellationRequested();
                                if((written+=n)>expected.Key) break; // never more than announced
                                output.Write(buffer,0,n);sha.TransformBlock(buffer,0,n,null,0);done+=n;
                            }
                            sha.TransformFinalBlock(buffer,0,0);hash=BitConverter.ToString(sha.Hash);
                        }
                    } catch(InvalidDataException) { hash=null; }
                    if(written!=expected.Key||hash!=expected.Value) throw new InvalidDataException("The HD Texture Pack is damaged ("+e.FullName+"). Please copy or download it again.");
                    progress((double)done/Math.Max(1,Expanded),"Adding HD textures ("+(++count)+" of "+Files.Count+")");
                }
            }
        }
        // The other indexes are always rebuilt from their parts: pack textures, then Purgatory Castle's signs, then the button symbols.
        // `index` is the pack's own index; buttons and signs come from the first folder that has them. Returns the files written.
        internal static List<string> BuildIndexes(string index,string stage,params string[] roots) {
            Func<string,string> find=rel=>roots.Select(r=>Path.Combine(r,rel)).FirstOrDefault(File.Exists);
            Func<string,string,List<string[]>> rows=(file,prefix)=>file==null?new List<string[]>():File.ReadAllLines(file)
                .Where(s=>s.Length>0&&s[0]!='#').Select(s=>s.Split('\t')).Where(a=>a.Length==6)
                .Select(a=>{a[5]=prefix+a[5];return a;}).ToList();
            var pack=rows(index,"");
            if(pack.Count==0) throw new InvalidDataException("The HD texture list is damaged.");
            var signs=rows(find("textures\\purgatory\\textures_index.tsv"),"purgatory/");
            var written=new List<string>();
            foreach(string variant in Variants)foreach(bool purgatory in new[]{false,true}) {
                if(variant==""&&!purgatory) continue;
                var merged=new Dictionary<string,string[]>(StringComparer.OrdinalIgnoreCase);
                var buttons=variant==""?new List<string[]>():rows(find("textures\\buttons"+variant+"\\textures_index.tsv"),"buttons"+variant+"/");
                foreach(var row in pack.Concat(purgatory?signs:new List<string[]>()).Concat(buttons)) merged[row[0]]=row;
                string rel="textures\\textures_index"+(purgatory?"_purgatory":"")+variant+".tsv",dest=Path.Combine(stage,rel);
                Directory.CreateDirectory(Path.GetDirectoryName(dest));
                File.WriteAllText(dest,"# key_hex\twidth\theight\tmtime_ns\tsize_bytes\trel_path\n"+String.Join("\n",merged.Values.Select(r=>String.Join("\t",r)))+"\n",new UTF8Encoding(false));
                written.Add(rel);
            }
            return written;
        }
    }
}
