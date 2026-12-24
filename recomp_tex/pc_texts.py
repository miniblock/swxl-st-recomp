"""Genera los pnach propios de PC (textos sin consola y FMV siempre saltables): python pc_texts.py"""
import struct
from pathlib import Path
R=Path(__file__).resolve().parents[1]; F=R/'static-recomp/source'; BASE=0x100000-0x800
XL={0x253dc0:'Checking saved data...',0x253e10:'The save file is no longer available.',0x253e70:'Unable to set up the save file.',
0x253ed0:'Game saved.',0x253f20:'Saved data loaded.',
0x253f80:'The Samurai Warriors Xtreme Legends saved data is corrupted. Load failed.',
0x254010:'The Samurai Warriors Xtreme Legends saved data is corrupted. Save failed.',
0x2540a0:'Setup cancelled.',0x254100:'The save file has not been set up.',0x254150:'There is no saved data.',
0x254210:'Setting up the save file...',0x254260:'Saving...',0x2542a0:'Loading saved data...',0x2542e0:'The save file is damaged.',
0x254330:'\nDo you wish to reset it and create new data?',0x2543c0:'\nDo not close the game.',
0x254420:'\nPlease check the save file and try again.',0x2544f0:'There is not enough free space in the save file.',
0x254560:'Unable to access the save file.',
0x2545b0:'There is Samurai Warriors saved data. Do you wish to create Samurai Warriors Xtreme Legends data using these character stats, weapons and items?',
0x254690:'The Samurai Warriors saved data is corrupted. You cannot use this data with Samurai Warriors Xtreme Legends.',
0x254a00:'Data will be loaded from "Samurai Warriors".\n',0x254a40:'The wrong game data was found.\n',0x254a70:'No game data was found.\n',
0x254ac0:'Press F6 to switch games.',0x254ae0:'Switching to "Samurai Warriors".',0x254b10:'Switching to "Samurai Warriors Xtreme Legends".',
0x254b50:'\nPlease wait...',0x254b70:'Checking game data...',0x254ba0:'\nPlease do not close the game.'}
SW={0x232e50:XL[0x253dc0],0x232ea0:XL[0x253e10],0x232f00:XL[0x253e70],0x232f60:XL[0x253ed0],0x232fb0:XL[0x253f20],
0x233010:'The saved data is corrupted.\nUnable to load.',0x233080:'The saved data is corrupted.\nUnable to save.',
0x2330f0:XL[0x2540a0],0x233150:XL[0x254100],0x2331a0:XL[0x254150],0x233200:'There is saved data.',0x233260:XL[0x254210],
0x2332b0:XL[0x254260],0x2332f0:XL[0x2542a0],0x233330:XL[0x2542e0],0x233390:'\nReset it and create new game data?',
0x233440:XL[0x2543c0],0x2334a0:XL[0x254420],0x233560:XL[0x2544f0],0x2335d0:XL[0x254560]}
for juego,prog,iso,textos,salto,original,sal in (
    ('Samurai Warriors: Xtreme Legends (NTSC-U) (SLUS-21080)','SLUS_210.80',30001,XL,0x1CEC10,0x10400003,'SLUS-21080_0442B1BD_pc.pnach'),
    ('Samurai Warriors (NTSC-U) (SLUS-20878)','SLUS_208.78',650001,SW,0x1BF970,0x10400003,'SLUS-20878_CF11CD83_pc.pnach')):
    with open(R/'static-recomp/discos'/('SW-XL.iso' if iso==30001 else 'SW1.iso'),'rb') as f: f.seek(iso*2048); d=f.read(2500000)
    o=['gametitle='+juego,'// Generado por recomp_tex/pc_texts.py. No editar a mano.',
       '// FMV: el juego solo acepta START si el video ya se vio (mapa de bits); se quita ese salto. El video se sigue marcando como visto.']
    assert struct.unpack_from('<I',d,salto-BASE)[0]==original,hex(struct.unpack_from('<I',d,salto-BASE)[0])
    o.append(f'patch=0,EE,{salto:08X},word,00000000')
    for a,t in textos.items():
        fin=d.index(b'\0',a); viejo=d[a:fin]; assert a%4==0 and d[a-1]==0 and len(t)<=len(viejo),(hex(a),len(t),len(viejo),viejo)
        hueco=(len(viejo)+4)&~3; b=t.encode('ascii').ljust(hueco,b'\0')
        o.append('// '+t.replace('\n','\\n'))
        o+= [f'patch=0,EE,{BASE+a+i:08X},word,{struct.unpack_from("<I",b,i)[0]:08x}' for i in range(0,hueco,4)]
    (F/sal).write_bytes(('\n'.join(o)+'\n').encode('ascii')); print(sal,len(textos),'textos',len(o),'lineas')
