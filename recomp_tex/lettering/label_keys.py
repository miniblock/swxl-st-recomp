"""Claves del motor (gpu.cpp) calculadas sin jugar: content_key, clut_tex_key y la de los rotulos (label_key)."""
import struct
M=(1<<64)-1
def mix64(a,b):
    z=a^((b+0x9E3779B97F4A7C15+((a<<6)&M)+(a>>2))&M); z=((z^(z>>30))*0xBF58476D1CE4E5B9)&M; z=((z^(z>>27))*0x94D049BB133111EB)&M; return z^(z>>31)
def content_key(p):
    n=len(p); h=(n*0x9E3779B97F4A7C15)&M
    def mix(h,v): h^=(v+0x9E3779B97F4A7C15+((h<<6)&M)+(h>>2))&M; return (h*0xBF58476D1CE4E5B9)&M
    st=max(8,(n//64)&~7)
    for i in range(0,n-7,st): h=mix(h,struct.unpack_from('<Q',p,i)[0])
    return mix(h,int.from_bytes(p[n-min(n,8):],'little'))
def con_paleta(base,pal):
    h=0xcbf29ce484222325
    for e in pal: h=((h^int(e))*0x100000001b3)&M
    c=mix64(base,h); return c if c not in(0,1) else base
def bytes_id(p):
    n=len(p); h=mix64(0xB17E5,n); k=n//8
    for v in struct.unpack_from(f'<{k}Q',p,0): h=mix64(h,v)
    return mix64(h,int.from_bytes(p[k*8:],'little'))|1
def rotulo(p,w,h): return mix64(bytes_id(p),(w<<32)|h)
