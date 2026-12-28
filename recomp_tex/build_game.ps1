# Traduce y compila una variante; deja el resultado en recomp_tex\output\<variante>\
param([Parameter(Mandatory)][ValidateSet('xl-16x9', 'xl-4x3', 'sw1-16x9', 'sw1-4x3', 'purgatory')][string]$Variante)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot
$repo = "$raiz\ps2-native-recomp"
$t = "$repo\tools\portable"
$env:Path = @("$t\llvm-mingw\bin", "$t\cmake\bin", "$t\ninja", "$t\python", 'C:\Program Files\Git\cmd',
    'C:\Program Files\Git\usr\bin', "$t\busybox", "$env:SystemRoot\System32") -join ';'
$f = '../static-recomp/source'
$ancho = '--pnach-section "Widescreen 16:9"'
$juego, $programa, $pnach = switch ($Variante) {
    'xl-16x9' { 'swxl', 'SLUS_210.80', "--pnach $f/SLUS-21080_0442B1BD.pnach --pnach $f/SLUS-21080_0442B1BD_autoimport.pnach --pnach $f/SLUS-21080_0442B1BD_whistle.pnach --pnach $f/SLUS-21080_0442B1BD_pc.pnach --pnach $f/SLUS-21080_0442B1BD_aspect.pnach $ancho" }
    'purgatory' { 'swxl', 'SLUS_210.80', "--pnach $f/SLUS-21080_0442B1BD.pnach --pnach $f/SLUS-21080_0442B1BD_autoimport.pnach --pnach $f/SLUS-21080_0442B1BD_whistle.pnach --pnach $f/SLUS-21080_0442B1BD_purgatory.pnach --pnach $f/SLUS-21080_0442B1BD_pc.pnach --pnach $f/SLUS-21080_0442B1BD_aspect.pnach $ancho" }
    'xl-4x3' { 'swxl', 'SLUS_210.80', "--pnach $f/SLUS-21080_0442B1BD_autoimport.pnach --pnach $f/SLUS-21080_0442B1BD_whistle.pnach --pnach $f/SLUS-21080_0442B1BD_pc.pnach" }
    'sw1-4x3' { 'sw1', 'SLUS_208.78', "--pnach $f/SLUS-20878_CF11CD83_whistle.pnach --pnach $f/SLUS-20878_CF11CD83_pc.pnach" }
    'sw1-16x9' { 'sw1', 'SLUS_208.78', "--pnach $f/SLUS-20878_CF11CD83.pnach --pnach $f/SLUS-20878_CF11CD83_whistle.pnach --pnach $f/SLUS-20878_CF11CD83_pc.pnach --pnach $f/SLUS-20878_CF11CD83_aspect.pnach $ancho" }
}
# Icono propio del juego (Purgatory tiene el suyo); se toca el .rc para que se vuelva a incrustar
$icono = if ($Variante -eq 'purgatory') { 'purgatory.ico' } else { 'samurai.ico' }
Copy-Item "$raiz\static-recomp\source\launcher\resources\$icono" "$repo\assets\icon.ico" -Force
(Get-Item "$repo\host\ps2run.rc").LastWriteTime = Get-Date
Push-Location $repo
try {
    & 'C:\Program Files\Git\bin\bash.exe' -c "bash scripts/port.sh $juego games/$juego/disc.iso --native-only --no-explore $pnach && bash scripts/pack_runner.sh $juego"
    if ($LASTEXITCODE) { throw "la compilacion fallo ($LASTEXITCODE)" }
    $Output = "$PSScriptRoot\output\$Variante"
    New-Item -ItemType Directory -Force $Output | Out-Null
    Copy-Item "build\pack-$juego\ps2run.exe" $Output -Force
    if ($pnach) {
        Copy-Item "games\$juego\patched\$programa" $Output -Force
        Copy-Item "games\$juego\patches.txt" "$Output\parches.txt" -Force
    }
    Get-ChildItem $Output | Select-Object Length, LastWriteTime, Name
} finally { Pop-Location }
