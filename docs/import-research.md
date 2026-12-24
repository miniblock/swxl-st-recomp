# IMPORT de SW1 en XL (SLUS_210.80) - analisis estatico

Direcciones = vaddr del ELF XL (vaddr = offset_archivo + 0x100000 - 0x800). gp = 0x364AF0 (CONFIRMADO: `move $gp,$a0` en 0x1001C0, a0 = lui 0x36 + 0x4AF0).
Metodo: desensamblado con capstone (work\re\mipsdis.py), cadenas, referencias lui/addiu, lectura de los ISO reales en Python, y codigo fuente del PCSX2 parcheado (tools\pcsx2-src). No se arranco PCSX2.

## 1. Flujo IMPORT (todo CONFIRMADO por desensamblado salvo lo marcado)

| Direccion | Funcion |
|---|---|
| 0x1FF798 | caso del automata de menus (0x1FF600) que llama a la pantalla IMPORT |
| 0x2FD5F0 | pantalla IMPORT: crea 2 ventanas, bucle `0x2FD6F0` (dialogo) -> `0x2FD8F0` (hilo de comprobacion/carga); al final `0x139C60` y devuelve estado 0xB |
| 0x2FD6F0 | dialogo: estado en struct+0xC (0 = "Data will be loaded from the SW disc... Proceed?", 1/2 = confirmaciones/cancelar); tras el hilo muestra segun struct+0x10: 0 -> "No disc has been inserted", 1 -> "The wrong disc has been inserted", otro -> "An error occurred while loading" |
| 0x2FD8F0 | crea y arranca un hilo (CreateThread 0x110820, entrada 0x2FDA20, pila 0x2000) y espera struct+0x14 (1 = ok, 2 = fallo/cancelado). Si struct+0x14==1 y struct+8==0 llama **0x1618C0** (marca "importado") |
| 0x2FDA20 | hilo: maquina de estados 0..3 (ver abajo) |
| 0x2FDE20 | sonda de disco: `GetDiskType` + `SearchFile` |
| 0x2FD510/0x2FD4D0.. | getters de mensajes (tabla de punteros 0x354400 = mensajes IMPORT; indices 0..12) |
| 0x2FDF30 | cargador generico de "item" del archivo actual: tabla 0x354DA0 (3957 entradas de 8 B = {sector, n_sectores}), 0x139E30 lee del disco |
| 0x139CE0 | "fija archivo activo": `0x1475A0(&fileinfo,nombre)`, guarda LSN en `gp-0x7970` (0x35D180) y el nombre en 0x36CDE0 |
| 0x139C60 | idem para "ldat_na.bns" (0x338E10); restaura el archivo activo de XL (tambien en 0x140998 al arrancar) |

Wrappers libcdvd identificados (CONFIRMADO por RPC/cadenas "NEW DiskReady Call", "Libcdvd bind err CdDiskReady"):
- 0x108FE0 = sceCdGetDiskType (RPC cmd 3); 0x109078 = envoltorio que devuelve 0 si -1.
- 0x109138 = sceCdStatus (RPC cmd 0xC); 0x1089D8 = sceCdDiskReady; 0x107CB0/0x107FB0 = sceCdSearchFile (0x107FB0 = con a2=0); 0x1475A0 = busqueda con 5 reintentos que usa 0x1476B0 para formar "\NOMBRE;1" (cadena "\%s;1" en 0x343BD8).
- NO se usa sceCdTrayReq ni sceCdRead directo en el IMPORT: solo GetDiskType, Status, DiskReady, SearchFile y lecturas via 0x1473F0/0x139E30 (pila de archivos del juego).

### Maquina de estados del hilo 0x2FDA20 (+0xC = disco objetivo: 1 = SW1, 2 = XL; +0x10 = resultado de la sonda; +0x14 = resultado final)
- Estado 0 "abrir bandeja": muestra msg4 "Please open the disc tray." Bucle: `0x146310` (espera vsync) + `sceCdStatus`; avanza cuando **status == 1 (SCECdStatShellOpen)**. Exige ver la bandeja ABIERTA al menos una vez.
- Estado 1 "insertar": msg5 (objetivo 1: "Please insert the 'Samurai Warriors' disc and close the tray") o msg6 (objetivo 2: "...Xtreme Legends..."). Avanza cuando **status != 1**.
- Estado 2 "comprobando": msg8 "Now checking the disc...". Llama `sceCdDiskReady(1)`; solo si devuelve 2 (SCECdComplete) ejecuta la sonda 0x2FDE20; si no, vuelve a mirar status (==1 -> regresa a estado 1).
- Sonda 0x2FDE20 (CONFIRMADO):
  - `t = GetDiskType()` en bucle hasta t != 1 (1 = detectando). t==0 -> struct+0x10 = 0 (sin disco). t==**0x14 (PS2 DVD)** -> sigue. Cualquier otro valor (0x10-0x13 CD, 0x2-0x5, 0xFE...) -> struct+0x10 = 1 ("wrong disc").
  - Con t==0x14: struct+0x10 = 1 y luego `sceCdSearchFile(&buf, "\SLUS_208.78;1")` si objetivo 1 (cadena 0x35C960), o `"\SLUS_210.80;1"` si objetivo 2 (0x35C970). Si encuentra -> struct+0x10 = 3 (SW1) o 4 (XL). Si no -> queda en 1 ("wrong disc").
  - Es decir, el unico criterio de "disco correcto" es: tipo 0x14 + existencia del archivo de arranque en la raiz con nombre exacto `\SLUS_208.78;1`. NO comprueba SYSTEM.CNF, LBA concreto, tamano, hash, region ni ID. (CONFIRMADO: no hay mas lecturas de metadatos en 0x2FDE20.)
- Tras sonda con objetivo 1: si +0x10==3 -> estado 3 (carga); si no -> struct+0x14 = 2 (fallo) y el hilo termina (aparece el mensaje de error del dialogo, sin reintento).
  Tras sonda con objetivo 2: si +0x10==4 -> struct+0x14 = 1 (exito); si no -> struct+0x14=3 y vuelve a estado 0 (reintenta, pide abrir bandeja otra vez).
- Estado 3 "carga": msg9 "Loading data..." + msg10 "Please do not open the disc tray."; `0x13DB70` (stub), **`0x139CE0("linkdata.bns")`**, ejecuta 5 cargadores (tabla 0x334310): 0x1C7430, 0x3069F0, 0x2ED790, 0x1FF4F0, 0x2E7890; pone struct+8 = 0, struct+0xC = 2 y vuelve al estado 0 con objetivo XL.

Mensajes: msg0 "Data will be loaded from the 'Samurai Warriors' disc." / msg1 wrong disc / msg2 no disc / msg3 error / msg4-7 bandeja / msg8-10 / msg11 "Proceed?" / msg12 "Cancel the import procedure?" (0x354200-0x3543E0).

## 2. Que lee XL del disco SW1

CONFIRMADO: durante el estado 3 (y solo ahi) XL lee **elementos de LINKDATA.BNS de SW1** usando la tabla de indices 0x354DA0 (es una copia de la tabla de SW1: los 64 bytes en el indice 2753 aparecen en SLUS_208.78 en 0x32B4B8). Lectura por LBA: LSN de "\LINKDATA.BNS;1" (651444 en el ISO base) + sector del item (0x139E30 -> 0x1473F0). Se copia a RAM:
- Cargador 0x1C7430: item 0xD (sector 855, 676 sec), 6 subitems (ids tabla 0x345E90 = 0x1F,0x17,0xD,0x22,0x1A,0x10), 0x30 B cada uno -> 0x52F800 + i*0x30.
- 0x3069F0: item 0x1A (sector 9072, 2786 sec), 6 x 0x30 B -> 0x6BAA10.
- 0x2ED790: item 0x22 (sector 15262, 388 sec), 2 x 0x30 B -> 0x6B52C0.
- 0x2E7890: item 0x21 (sector 14854, 408 sec), 2 x 0x30 B -> 0x6B5260.
- 0x1FF4F0: 145 ids (tabla 0x31E670, valores 2753..~2897, 32 entradas = 0xF75 "ninguna"); cada uno copia 0x60 B -> 0x5E47B0 + (id-2753)*0x60.
HIPOTESIS (media): son tablas de parametros de personajes/armas/stages de SW1 que XL sobrescribe (los destinos son bloques de 0x30/0x60 B). El significado exacto no esta resuelto.

Tras cargar, XL pide volver a poner SU disco (objetivo 2): comprueba `\SLUS_210.80;1` y ejecuta `0x139C60` (archivo activo = ldat_na.bns). **No necesita el disco SW1 durante el juego** (CONFIRMADO: ninguna otra ruta fija el archivo a linkdata.bns; el registro se restaura con 0x139C60). No se copia nada a memory card. La memoria es solo RAM: por eso "hay que importar cada vez" (FAQ). El estado dura toda la sesion: el unico reset es el init global 0x1FF840 -> 0x161820 (una vez al arrancar, desde 0x1FF610) y el shutdown 0x1FF930 -> 0x2FD5B0 (recarga las 5 tablas de XL con 0x1C7390,0x306950,0x2ED6F0,0x1FF420,0x2E77F0).

## 3. Que desbloquea / ruta sin cambio de disco

CONFIRMADO:
- Flag "importado": palabra en **0x35D2C4** (gp-0x782C). Arranque (0x161820): 0xFFED. Import OK (0x1618C0, unico escritor con 0x161830): **0x100B6**. `IsImported()` = 0x161940 = (word == 0x100B6). Llamadores: 0x1C34E0, 0x1C38E4, 0x1C4174, 0x1C4670, 0x2E4D4C, 0x2E5028, 0x2E9BA0, 0x2E9DA4 (menus de seleccion/carga, p. ej. 0x1C3510 cambia ramas del menu).
- Mascara de 20 bits en **0x35D2C0..0x35D2C2** (gp-0x7830): `SetBit(n)` 0x161A60, `TestBit(n)` 0x161AC0 (llamadores 0x1494D0, 0x149548, 0x149778, 0x1E04E4, 0x1E0588, 0x1EA270...). 0x1618C0 pone los bits 0..19. Al iniciar solo se ponen unos pocos (0x1D2770..0x1D2788: bits 0x10,0x11,0x12 + uno mas -> coincide con los 4 personajes iniciales de XL; HIPOTESIS: bit n = personaje n seleccionable).
- Cargar un guardado que requiere SW1: en 0x1C4174: si !IsImported() y `0x161960(id_stage_del_guardado)` != 0 -> msg "You must select IMPORT before you can play this saved data. Select IMPORT now?" (tabla 0x3530B0 idx 4). 0x161960 devuelve 0 (no requiere SW1) para ids [0x60,0x7C), 0x8E, 0x92-0x94 (HIPOTESIS: contenido exclusivo de XL) y 1 para el resto.
- **Camino alternativo (CONFIRMADO que el flag y la mascara son suficientes para "activar" el contenido; HIPOTESIS que falten datos)**: escribir 0x100B6 en 0x35D2C4 y bits 0..19 (0xFF,0xFF,0x0F) en 0x35D2C0 tras el init (0x161820) equivale a 0x1618C0 (se puede simplemente llamar a 0x1618C0). No hay flag en memory card ni guardado de este estado (CONFIRMADO: los unicos stores a gp-0x782C estan en 0x161830 y 0x1618D4). PERO los 5 cargadores no se ejecutarian: las tablas de RAM listadas en seccion 2 quedarian con los valores XL, lo que puede diferir de lo que da el import real (no verificado en vivo).

## 4. Por que el ISO base podria fallar (diagnostico)

Verificado en los ISO reales (Python):
- ISO base: 2 125 440 sectores, PVD volumen = 2 125 440 (monocapa, no dual: `FindLayer1Start` de PCSX2 no encuentra capa 1), raiz LBA 261, contiene `SLUS_208.78;1` (LBA 650001), `SYSTEM.CNF;1` (650000, "BOOT2 = cdrom0:\SLUS_208.78;1"), `LINKDATA.BNS;1` (651444, 778 199 040 B). Nombre exacto coincide con la cadena que busca XL.
- Segun el codigo de PCSX2 (CDVDcommon.cpp DetectDiskType/FindDiskType/CheckDiskTypeFS) este ISO se clasifica como **0x14 (PS2DVD)** (>452849 sectores, SYSTEM.CNF con "BOOT2").
- Conclusion: por criterio estatico el ISO deberia pasar (tipo 0x14 + `\SLUS_208.78;1` existe). El rechazo "wrong disc" tiene que venir de que, EN EL MOMENTO de la sonda, o `GetDiskType` != 0x14 o `SearchFile` fallo. NO se pudo reproducir (PCSX2 prohibido). Causa mas probable (HIPOTESIS, no confirmada):
  1. Sonda ejecutada en un estado transitorio de PCSX2: tras cambiar de disco, PCSX2 devuelve en el registro de tipo 0x01 (DETECTING, el juego reintenta), luego **0x03/0x04 (DETCTDVDS/D) durante SEEKING (2 s)**, y solo 0x14 cuando la bandeja pasa a ENGAGED (CDVD.cpp ~1745-1755, cdvdUpdateTrayState). El juego solo reintenta con 0x01; 0x03/0x04 cuenta como "wrong disc" (struct+0x10 = 1). Mitigado por el `sceCdDiskReady(1)==2` previo, pero si la BIOS/cdvdman da Complete antes de ENGAGED, falla.
  2. SearchFile (IOP, BIOS LLE) fallido por cache de directorio obsoleta del disco anterior (XL) si el cambio no genero el ciclo abrir->cerrar que cdvdman espera; el intento aislado del juego no reintenta (0x107FB0 una sola vez, a diferencia de 0x1475A0 con 5 reintentos).
  Experimento sugerido (barato, para quien tenga PCSX2 libre): activar log de CDVD ("Close virtual disk tray", "Media ready to use", `cdvdRead0F` en CDVD.cpp con CDVD_LOG) y esperar >8 s con la bandeja "cerrada" en el dialogo antes de aceptar; o cambiar el disco justo cuando el juego muestre msg5, no antes.
- Region/version: no hay comprobacion (CONFIRMADO). ISO base USA y XL USA; no hay mas ID.

## 5. Recomendacion para el runtime recompilado (CDVD emulado)

Opcion A (recomendada, fiable): HLE a nivel de funcion, sin disco SW1 "vivo".
1. Interceptar 0x2FD8F0 (lanzador del hilo) o el hilo 0x2FDA20 y no emular bandeja. Reproducir solo el estado 3: `0x139CE0("linkdata.bns")` + los 5 cargadores (0x1C7430, 0x3069F0, 0x2ED790, 0x1FF4F0, 0x2E7890) + `0x139C60` + `0x1618C0`; poner struct+0x14 = 1, struct+8 = 0 y devolver.
2. Para que los cargadores funcionen, el backend CDVD debe resolver `sceCdSearchFile("\LINKDATA.BNS;1")` -> {lsn=651444, size=778199040} del ISO base y servir `sceCdRead` de LSN 651444+sector (0x1473F0/0x139E30) desde el ISO SW1 (o desde LINKDATA.BNS extraido: `extracted\ps2_sw_base\LINKDATA.BNS`, offset = sector*2048). El LSN base es la unica dependencia de direccion.
3. Si se quiere solo "desbloquear" sin datos SW1: llamar 0x1618C0 tras 0x1FF840 (incompleto, ver seccion 3).

Opcion B (emulacion fiel del dialogo, para que el IMPORT acepte el ISO): el CDVD debe devolver, por llamada del juego:
- `sceCdStatus` (0x109138 -> RPC 0xC): **1 (shell abierta)** durante >= unos frames al empezar el estado 0 (en cada ronda: dos veces, para SW1 y para XL), luego un valor != 1 (p.ej. 0x02 stop / 0x0A pause).
- `sceCdDiskReady(1)`: 6 (not ready) 1-2 frames tras cerrar, despues **2 (SCECdComplete)**.
- `sceCdGetDiskType`: devolver **0x01** (DETCT) mientras se simula deteccion, nunca 0x02-0x05 y luego **0x14** estable. Para el ISO base y el de XL.
- `sceCdSearchFile`: devolver 1 con el registro del archivo para `\SLUS_208.78;1` cuando el "disco actual" es SW1 (y `\SLUS_210.80;1` cuando es XL); rellenar sceCdlFILE {lsn, size, name[16], date[8]} (LSN en +0, usado por 0x139D0C como `lw 0x20($sp)`; para `\LINKDATA.BNS;1` lsn 651444).
- Mantener "disco actual" conmutable: tras el estado 3 el juego vuelve a pedir abrir bandeja; hay que presentar XL de nuevo (2 ciclos abrir/cerrar en total) y servir `ldat_na.bns` por 0x139C60.
Orden de eventos que el runtime debe garantizar: [abrir (status 1)] -> [cerrar, disk ready, tipo 0x14, SW1] -> carga por LSN -> [abrir (status 1)] -> [cerrar, ready, 0x14, XL].
Para PCSX2 (si se sigue probando): dar tiempo; el ciclo completo del cambio dura ~8 s (eject 3 + detecting 3 + seeking 2).

## Pendiente / no verificado
- Causa exacta del "wrong disc" en PCSX2 (hipotesis 1/2, sin reproducir).
- Significado de los bloques copiados (tablas 0x52F800, 0x6B5260, 0x6B52C0, 0x6BAA10, 0x5E47B0) y de cada bit de la mascara de 20.
- Funcion 0x253BD0.. (nombre de carpeta de memory card `BASLUS-20878XXXXXXXX` / `BASLUS-21080-------%d`, cadenas 0x348B90/0x348B30): XL tambien referencia la carpeta del guardado de SW1; no se analizo si la importa (la tarjeta del usuario contiene ambas carpetas).
