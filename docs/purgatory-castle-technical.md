# Purgatory Castle: base técnica (XL, SLUS_210.80)

Investigación estática del 2026-12-22; resultados de ejecución al final. Diseño: `C:\sw-port\gdd_purgatory_castle_samurai_warriors.md`.
Decisiones del usuario: `.exe` aparte con el mismo juego recompilado; primera versión solo con Yukimura; antes van HUD, botones y antialiasing.
Las rutas `unit_XXXX.cpp` son de `ps2-native-recomp/generated/swxl/`.

## Base recomendada: Free Mode, Odawara Infiltration (entrada `e144`)
Ya encadena pisos sin salir al menú y admite a Yukimura. Para la prueba: un solo archivo de batalla generado, con dos pisos.

## Leído en el código
- **Entrada**: `*0x5211F0=1` (Free) en `0x149CEC -> 0x172200`. Personaje: `0x172210(jugador,id)` escribe `0x5211F4`; Yukimura = 0, sin segundo jugador = 34.
  Ruta: `0x1E3740` (selector) -> `0x14ADC0` (preparación) -> `0x1E7C40` -> `0x14BAF0` -> `0x17FCC0`; luego `0x14AEF0 -> 0x14B710 -> 0x14BC70` (actores) y `0x14BFC0` (combate).
- **Archivo de batalla**: `idx_(452+entrada)` (no 457): `0x17AF68` suma `0x1C4`, carga con `0x140AC0`. `e144` = `idx_0596`. Entrada en `*0x521460`.
- **Gancho**: `0x17AF90`, al volver del cargador: cambiar `v0` antes de guardarlo en `0x521458` (`0x17AF98`) y de la reubicación (`0x17B040`). El búfer debe ser escribible y con offsets relativos.
  Unidades: `0x18B6D0` publica las tablas, `0x197A60 -> 0x197B60` las crea. Eventos: `0x17B3C0`.
- **Fin de piso**: la acción A41 (`0x178570`) escribe `*0x521430`: `0xC` jugando, A41[2] -> 0 victoria, A41[3] -> 3 derrota, **A41[6] -> 9 siguiente piso**.
  `0x14BFC0` lo lee en `0x14C040`; la rama de `0x14B730` limpia, llama `0x14B9D0 -> 0x171660(6) -> 0x15F560 -> 0x17FDE0` y vuelve al bucle en `0x14B720`. `0x18BA90(1)` activa el bloque del piso nuevo.
- **Survival**: modo 5; la torre (subtipo 3) también encadena, pero cada tercer piso va al estado 8 y el descanso restaura vida.
- **Vida y Musou**: objeto del jugador 0 en `*(0x4F8530)`; máximos `+0x270/+0x276`, actuales `+0x272/+0x278` (x16). `0x171660(6)` los guarda en `0x521250+8*j` y `0x1562C0 -> 0x205E50` los restaura en el piso nuevo.
- **Límites**: 148 objetos de `0x2E0` en `0x4DB0A0`, 128 controladores de actores y 24 plazas de modelo a la vez con un jugador (30 con `*0x521224 & 0x300000`), contando jugador y tropas.

## Verificado en el ejecutable
- Free Mode usa **escenario 104** en `0x521210`; `0x172980` resuelve eso a la **entrada 144** en `0x521460`. Escribir 144 como escenario no selecciona la entrada 144.
- El arranque omite los diálogos de guardado, conserva los valores iniciales y pasa por el init y el auto-IMPORT. Libera el recurso temporal de inicio con `0x1FFCD0`, prepara con `0x14BAF0`, espera las lecturas y carga el equipo antes de `0x14AEF0`. Con solo los campos de escena y personaje, el arranque inicial se caía durante la preparación.
- El gancho `0x17AF90` ejecuta antes de la reubicación. `idx_0596` empieza en el sector relativo `0x84E3` de `LDAT_NA.BNS` y solicita **9 sectores (18 432 bytes)** mediante la tabla en `0x338EF0`. La copia idéntica produce las mismas capturas de introducción y combate (`recomp_tex/purgatory/test/e144-prep`, `e144-juego`, `e144-copia`).
- El piso en Free Mode es `*0x521218 + 1`. Los máximos en `+0x270/+0x276` están en unidades enteras; solo los valores actuales en `+0x272/+0x278` están multiplicados por 16. El log compara ambos en x16.
- `integral/run.log`: desde arranque en frío con la copia idéntica, en `f1030` se ajustaron vida y Musou a la mitad y se invocó **A41[6]**; el juego escribió `0x9` en el piso 1 y volvió a `0xC` en el piso 2 (`f1139`), con `1200/2400` de vida y `1360/2720` de Musou en ambos pisos. Las capturas `integral/cap/frame_01028.png` y `frame_01308.png` muestran la batalla antes y después.

## Modo v2: cajas, General en la puerta y CHAOS (2026-12-22)
Sustituye a la versión con oro y tienda.
- **Reglas**: `runtime/src/purgatory.cpp` (`run`, `place_boxes`, `step_boxes`, `finish`). **Dibujo** de cajas y letreros: `purgatory_scene.cpp` + `purgatory_font.hpp`; `gs/gif.cpp` guarda la cámara de la VU1 (`note_camera`) e inserta el paquete justo antes de la placa del retrato (`holds_battle_hud`), con la profundidad real de la escena.
- **Pisos**: `purgatory-generator/castle.py <cantidad> <salida>`: guarnición original de los pisos 1 y 2 de e144 (35 y 36 grupos), tipos barajados y General (unidad 15 o 14) ante la puerta. El piso termina con General vencido y puerta cruzada (`C17` + `C4[5]` o `C4[76]` -> `A41[6]`).
- **Soldados quietos**: el campo 14 de la fila de unidad es su objetivo; la versión 1 ponía a su propio capitán. Ahora es 188 (el jugador).
- **CHAOS**: `*0x521230 = 4` en `purgatory_battle`, antes de crear enemigos; el juego no lo cambia después.
- **Combos**: los decide el arma, byte 6 de su fila en la tabla `*0x35D29C` (4, 5 o 6); con 6 salen los 8 golpes y todas las cargas. No dependen del nivel ni de las habilidades.
- **Estadísticas de base**: daño = potencia x (ataque / defensa)^2. Con las de nivel 0, un soldado de CHAOS pegaba x7; `kFloorStats` pone vida 200, ataque 260 y defensa 150.
- **Mover al jugador**: hay que escribir todas las copias de su posición (`move_player`).
- **Montón**: `0x13B050` reserva, `0x13AE20` libera; cabecera de 0x20 {anterior, siguiente, datos, bytes}; libre total en `0x36D35C`. Cada piso dejaba sin dueño un paquete `tm3 ` de 67 680 bytes; `free_lost_textures` lo libera un piso después. 34 pisos seguidos con el mismo espacio libre (6 177 792).
- Aviso "Floor N Start!": el texto ya armado está en `0x521E6C`.
- **Pruebas**: `recomp_tex/purgatory/run_tests.ps1`; `PS2_PURGATORY_TEST_AUTO`, `_WEAK`, `_BOX=<cuadros>`, `_NEXT=<cuadro>`, `_AI`, `_WARP=<piso>/<cuadros>:<x>:<z>,...`. 18 pisos seguidos con el mismo espacio libre desde el piso 3 (6 128 272).

## Objetos, HUD y pausa (2026-12-22)
- **Objetos rompibles:** grupos 9 a 23 del mapa, tipo `0x1E`. En los castillos el juego se salta su lista suelta (`0x695810`); el gancho de `0x277D00` pone una lista propia en `0xFF400` (`purgatory_place`). Al romperse, el byte `+0x74` del objeto pasa a 1. Las posiciones de la lista van con 4000 menos que las del mundo.
- **ITEM y WEAPON** (`0x11`, `0x12`): el gancho de `0x2B22DC` los cambia al crearse por vida, Musou, ataque x2 o dano a la mitad.
- **Pausa:** necesita lo que carga `0x1E83E0` (mapa 3D, `0x6B5140`), antes de `0x14BAF0` y conservando `a0`. Sin eso la lista de dibujo lleva un UNPACK de 0 elementos y toda la pantalla sale en negro (`[vif1] lost the stream` en el registro). La pausa esta abierta cuando `0x521440 & 0x8000`.
- **Letra:** con triangulos; el motor ajusta los SPRITE a pixeles de PS2 y se pierden trazos.
- Pruebas: `PS2_PURGATORY_TEST_PROPS=1` (12 objetos por piso), `PS2_PURGATORY_TEST_LOOT=1` (los objetos sueltan ITEM y WEAPON).

## Guardianes, oficiales y salidas (2026-12-23)
- **Unidad vencida**: `0x522820 + k*0x70 + 0x6C`, bit 4 (`& 4`). Es lo que miran la condicion 17 y la puerta; el bit `0x100000` no la abre.
- **Salida del bloque 2**: su primer objeto es -1, no trae puerta. `purgatory.cpp` escribe 1 en `0x69B954` (marca de la condicion 4) cuando el guardian cayo y z > 22800.
- **Puntos de salida** (letrero NEXT FLOOR): (20850,22999), (23150,5001), (9000,22950), (5000,20850) para los bloques 0 a 3.
- **Jefes**: 5 por partida, en los tipos 0, 1, 2, 6 y 15. Memoria libre 3.7 MB, estable en 34 pisos.
- **Pausa**: la frase de victoria se cambia en el puntero `0x3299A8`. El evento 0 (accion 40) no da la frase, sino la fila de `0x34ECF0` (24 bytes: frase, nombres que pide, marca en el mapa, x, z, lugar): `tower.py` usa la 47, que `purgatory_texts` llena. Si la fila pide nombres de oficiales que no estan, el juego deja la frase vacia. Los nombres de los ejercitos son texturas (`f55f756805698c46`, `6116c08179e62a1c`): `recomp_tex/purgatory/army_names.py`, que se corre despues de `button_icons.py`.
- **Prueba**: `PS2_PURGATORY_TEST_BEAT=<cuadro>` da por vencidos al guardian y a los oficiales.

## Arreglos del runtime de la misma fecha
- `gif.cpp`: con zoom (L2) las mallas del minimapa se anclaban en lugares distintos y se separaban de los marcadores. Ahora toda malla de 6 vertices o mas del mapa va a la derecha.
- `gpu.cpp`: al llenarse el espacio de texturas mejoradas, las nuevas pisaban las que el envio pendiente aun leia (ruido blanco). El espacio se reinicia solo entre envios.

## Personaje, guardian del bloque 3 y Lu Bu (2026-12-23)
- **Arranque**: el pnach llama a la seleccion de personaje (`0x1DF3C0`) y al mapa previo (`0x14ADC0(0x17,0x14)`) hasta START; luego `0x14AEF0`. `purgatory_boot` abre los 19 personajes (`0x35D2C0`) y sus segundos atuendos (`0x501353`, bits 4 a 22).
- **Rectangulos**: mundo = (unidad - origen del rectangulo) * 40 + 4000. La unidad 6 en (375,1025) es (5000,21000), junto a la salida.
- **Byte 16 de la unidad = 1**: refuerzo que espera un evento original. `castle.py` lo pasa a 0 (byte 17 = 99); por eso faltaba el guardian del bloque 3.
- **Tipo, bytes 6 a 9**: `(5,4,1,0)` va a pie; `(5,3,4,1)` a caballo.
- **Salida del bloque 3**: `0x69B954` = 1 con el guardian vencido y el jugador a menos de 200 de (5000,20760). Si el guardian no existe tras 600 cuadros en la salida, se da por vencido.
- **Letrero del piso**: texto en `0x521E6C` y bit 4 de `0x35D2E8`.
- **Nombres**: punteros en `0x3287E0` (nombre) y `0x328260` (apellido) por personaje; armas en `0x3291E0`, seis por personaje. Clase de cuerpo: byte 8 de cada ficha de 36 bytes en `*(gp-0x77CC)`.
- **Lu Bu** es el personaje 19, clase 25, con modelo propio. Entra en el sorteo de jefes. Los oficiales 23, 24 y 26 usan cuerpos de jugables y quedan fuera; desde el 196 no tienen nombre.
- Pruebas: `PS2_PURGATORY_TEST_WHO=<personaje>` fuerza al jefe del piso 1 con `_TEST_BOSS=1`.

## Enemigos sin arma y RAGE (2026-12-23)
- **Sin arma**: el arma de cada enemigo sale de `0x144CC0` -> `0x1568D0(clase, rango)` = `clase * 6 + rango`. El gancho de `0xFFB00` daba el rango al azar del guardian a las clases 0 a 21; las 19 a 21 son de tropa y solo tienen cargados los rangos 0 y 2 (y 3). Con los rangos 1, 4 o 5 (114 a 131) el modelo no existe: no se ve ni atacan. Ahora el gancho solo actua en las clases 0 a 18. Comprobacion: modelo en `0x4F85B0 + arma * 0x80 + 8` distinto de 0.
- **RAGE**: si la vida de un enemigo sube, se le devuelve la anterior y gana 25% de ataque y defensa por 600 cuadros. Prueba: `PS2_PURGATORY_TEST_CURE=<cuadro de juego>`. `PS2_PURGATORY_TEST_SAFE=1` recupera la vida del jugador en cada cuadro.
- Compilar y probar aparte: `compilar3.ps1` y `probar3.ps1` (`salida\pur3`).

## Fondo de la seleccion de personaje

- El fondo del menu usa dos imagenes (punteros `0x69B704` y `0x69B708`) que carga `0x266E70` y libera `0x266F40`. Purgatory no pasa por el menu principal: se llama a `0x266E70` en `0xFF3B8`, antes de `0x1DF3C0`.
- El mapa (`0x14ADC0`) las libera cuando aun se ven. El gancho `0x14AE48` -> `0xFFB40` dibuja tres cuadros sin fondo y luego las libera.
- No retrasar esa liberacion hasta despues del mapa: en la prueba, el juego se colgo al cargar el combate (lecturas sin fin en `0x1F24A0`).

## Torre de 20 pisos (2026-12-23)
- **Archivo**: `datos/purgatory/torre.bin` (`TRRE`, registros `Stage` de 164 bytes, 20 pisos x 6 variantes). Lo genera `tower.py` con `pisos.json` (suelo, paredes, alturas, salida e inicio, medidos en el juego con `PS2_PURGATORY_TEST_DOORS=1`).
- **Castillos** 0 a 4: entradas de infiltracion 119, 128, 133, 138 y 144, con 5, 3, 4, 4 y 4 pisos. Entre pisos se desmonta la batalla entera y se prepara otra.
- **Orden**: `next_stage` baraja los 20 pisos y no repite hasta agotarlos. Los ultimos 12 primeros pisos se guardan en `progreso.txt` (`Primeros pisos:`). Con 3 guardianes o mas, solo castillos 1 y 4 (memoria: cada cuerpo cuesta 0.8 a 1 MB).
- **Memoria libre minima medida**: 1.8 MB con 2 guardianes (3.1), 2.1 MB con 3 a 5 (castillo 1).
- **Mapa de la IA**: `0x52C5A0`; el pnach (`0x19E070`) lee la entrada desde `0xFFE48`. Antes cargaba siempre Odawara y sacaba a las tropas del mapa.
- **Alturas**: tabla `0x326960`, positivo hacia abajo. Indices 13 y 14 (-1500 y -3000) son vacio. Los fosos con puas estan 200 mas abajo.
- **Puertas**: las de la tabla `0x69B948` desde el local 11 se abren al entrar. Las corredizas de la antesala (controladores `0x2C0600` y `0x2C0840`) no estan en la tabla y hay que abrirlas aparte.
- **0.2** sale por la corrediza (19000,15960): su puerta original da a una escalera sin suelo medido. En **4.0** todo va del lado sur de la zanja con corriente (`zanja` en `pisos.json`).
- **Huida**: si cae el comandante de un oficial, este huye y el juego lo cuenta como vencido (`0x1997F0`, `0x199CB0`). Por eso cada oficial es su propio comandante (`u16` en +10 de la unidad).
- **Cajas intangibles**: `*0x35D3EC + grupo * 16`, byte 0 = tipo. Donde falta el modelo vale 0 y la caja sale sin choque. Solo se usan grupos con tipo `0x1E`.
- **Dos jugadores (1.0.5)**: cada uno abre una caja y la tercera desaparece (`hit_chests`). Las mejoras se guardan una vez para el equipo (`team`) y se aplican a los dos; cada uno recibe el arma de su personaje con el mismo rango y elemento. La curacion por KO sigue siendo de quien hace el KO.
- **GAME OVER y RETRY**: la pagina `over` de `host/quickmenu.cpp` sale 240 cuadros despues de caer. Yes carga el estado en memoria tomado en `purgatory_boot` (`checkpoint` en `system.cpp`) y `purgatory_restart` limpia la partida; todo dato que dure entre cuadros va en `Memory`.
- **Sonido**: `PS2_MUSIC=off` quita la musica de la mezcla y `only` deja solo la musica (voces 22 y 23 del nucleo 1 del SPU2).
- **Pruebas**: `recomp_tex/work/pisos/recorrer.py` (cada piso), `largo.py` (partidas de muchos pisos), `dones.py` (mejoras), `PS2_PURGATORY_TEST_SMASH=1` (cajas), `_TEST_PEACE=1` (solo guardianes).
- **Elementos**: 1 fuego, 2 rayo, 3 hielo (congela solo a veces), 4 tinte ambar casi invisible, 5 llamas azules. BLUE FIRE usa el 5.
