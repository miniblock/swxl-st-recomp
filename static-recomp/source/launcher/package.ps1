param(
    [string]$Origen = "$PSScriptRoot\..\..",
    [string]$Output = "$PSScriptRoot\..\..\..\recomp_tex\work\launcher\package",
    [string]$Launcher = "$PSScriptRoot\..\..\..\recomp_tex\work\launcher\bin\Samurai Warriors.exe",
    [switch]$Split
)
$ErrorActionPreference = 'Stop'
if(!$PSBoundParameters.ContainsKey('Launcher')) {
    & "$PSScriptRoot\build.ps1" | Write-Host
}
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Origen = [IO.Path]::GetFullPath($Origen).TrimEnd('\')
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Force $Output | Out-Null
$map = @{}
Get-Content "$PSScriptRoot\resources\names.tsv" -Encoding UTF8 | Where-Object {$_ -and !$_.StartsWith('#')} | ForEach-Object { $a=$_.Split("`t"); $map[$a[0]]=$a[1] }
function Translate-Path([string]$relative) { (($relative -split '[\\/]') | ForEach-Object { if($map.ContainsKey($_)){$map[$_]}else{$_} }) -join '/' }
$zipPath = Join-Path $Output 'Samurai Warriors.data.zip'
$setup = Join-Path $Output 'Samurai Warriors Setup.exe'
$clock = [Diagnostics.Stopwatch]::StartNew()
$hashes = New-Object 'Collections.Generic.List[string]'
$utf8 = New-Object Text.UTF8Encoding($false)
$stream = [IO.File]::Create($zipPath)
$zip = New-Object IO.Compression.ZipArchive($stream,[IO.Compression.ZipArchiveMode]::Create,$true)
function Add-Bytes([string]$name,[byte[]]$bytes) {
    $entry=$zip.CreateEntry($name,[IO.Compression.CompressionLevel]::Optimal)
    $out=$entry.Open()
    try{$out.Write($bytes,0,$bytes.Length)}finally{$out.Dispose()}
    $sha=[Security.Cryptography.SHA256]::Create()
    try{$hash=[BitConverter]::ToString($sha.ComputeHash($bytes))}finally{$sha.Dispose()}
    $hashes.Add("$name`t$hash")
}
try {
    # The HD textures are not included: see package-hd.ps1.
    foreach($dir in @('bin','datos','texturas\botones_xbox','texturas\botones_ps5')) {
        Get-ChildItem (Join-Path $Origen $dir) -File -Recurse | ForEach-Object {
            $rel=$_.FullName.Substring($Origen.Length+1)
            if($rel -match '(^|\\)[^\\]*\.bak(\\|$)' -or $_.Name -match '(?i)\.(log|ps2|sav)(\.|$)' -or $_.Name -in @('progreso.txt','progress.txt','keys.ini','import-sw1.dat')) { return }
            # Headers the game writes by itself, and a printer library the live compiler never uses.
            if($rel -match '-live\\include\\' -or $_.Name -like '*ps5ui*') { return }
            $name=Translate-Path $rel
            if($_.Extension -eq '.tsv' -or $_.Name -eq 'parches.txt') {
                $text=[IO.File]::ReadAllText($_.FullName)
                foreach($k in $map.Keys) {
                    # Paths inside texture indexes use slash or backslash.
                    $text=$text.Replace("$k/","$($map[$k])/").Replace("$k\","$($map[$k])\")
                }
                if($_.Name -eq 'parches.txt') {
                    # Patch files contain ASCII commands; strip non-command Spanish comments.
                    $text=(($text -split '\r?\n') | Where-Object {!$_.TrimStart().StartsWith('//') -and !$_.TrimStart().StartsWith('#')}) -join "`r`n"
                }
                Add-Bytes $name $utf8.GetBytes($text)
            } else {
                $entry=$zip.CreateEntry($name,[IO.Compression.CompressionLevel]::Optimal)
                $input=[IO.File]::OpenRead($_.FullName);$out=$entry.Open()
                try{$input.CopyTo($out)}finally{$out.Dispose();$input.Dispose()}
                # Match the C# digest presentation, including separators.
                $hashes.Add("$name`t$((Get-FileHash $_.FullName -Algorithm SHA256).Hash -replace '(..)(?!$)','$1-')")
            }
        }
    }
    # Purgatory Castle's own signs, usable without the HD pack: alone or with each set of button symbols.
    $header="# key_hex`twidth`theight`tmtime_ns`tsize_bytes`trel_path"
    $signs=@(Get-Content "$Origen\texturas\textures_index_purgatory.tsv" | Where-Object {$_ -match "`tpurgatory_[0-9a-f]{16}\.png$"})
    if(!$signs.Count) { throw 'The Purgatory Castle signs were not found.' }
    foreach($row in $signs) { $png=$row.Split("`t")[5]; Add-Bytes "textures/purgatory/$png" ([IO.File]::ReadAllBytes("$Origen\texturas\$png")) }
    foreach($set in @('','xbox','shapes')) {
        $rows=@($signs)
        if($set) {
            $folder=if($set -eq 'shapes'){'botones_ps5'}else{'botones_xbox'}
            $rows+=@(Get-Content "$Origen\texturas\$folder\textures_index.tsv" | Where-Object {$_ -and !$_.StartsWith('#')} | ForEach-Object {$a=$_.Split("`t");$a[5]="../buttons_$set/$($a[5])";$a -join "`t"})
        }
        $suffix=if($set){"_$set"}else{''}
        Add-Bytes "textures/purgatory/textures_index$suffix.tsv" $utf8.GetBytes((@($header)+$rows -join "`n")+"`n")
    }
    Add-Bytes 'textures/purgatory/textures_check.tsv' ([IO.File]::ReadAllBytes("$Origen\texturas\textures_check.tsv"))
    Add-Bytes 'Samurai Warriors.exe' ([IO.File]::ReadAllBytes($Launcher))
    Add-Bytes 'samurai.ico' ([IO.File]::ReadAllBytes("$PSScriptRoot\resources\samurai.ico"))
    Add-Bytes 'purgatory.ico' ([IO.File]::ReadAllBytes("$PSScriptRoot\resources\purgatory.ico"))
    $config=([IO.File]::ReadAllText("$PSScriptRoot\resources\default.ini") -replace '\r?\n',"`r`n")
    $readme=([IO.File]::ReadAllText("$PSScriptRoot\resources\README.txt") -replace '\r?\n',"`r`n")
    Add-Bytes 'config.ini' $utf8.GetBytes($config)
    Add-Bytes 'README.txt' $utf8.GetBytes($readme)
    $entry=$zip.CreateEntry('package-sha256.tsv')
    $out=$entry.Open()
    try{$bytes=$utf8.GetBytes(($hashes -join "`r`n")+"`r`n");$out.Write($bytes,0,$bytes.Length)}finally{$out.Dispose()}
} finally { $zip.Dispose();$stream.Dispose() }
$dataBytes=(Get-Item $zipPath).Length
if($Split) {
    Copy-Item -LiteralPath $Launcher -Destination $setup -Force
    Move-Item -LiteralPath $zipPath -Destination (Join-Path $Output 'Samurai Warriors.data') -Force
} else {
    $exe=[IO.File]::OpenRead($Launcher)
    $data=[IO.File]::OpenRead($zipPath)
    $out=[IO.File]::Create($setup)
    try {
        $exe.CopyTo($out)
        $offset=$out.Position
        $data.CopyTo($out)
        $out.Write([Text.Encoding]::ASCII.GetBytes('SWXLPACK'),0,8)
        $out.Write([BitConverter]::GetBytes([long]$offset),0,8)
        $out.Write([BitConverter]::GetBytes([long]$data.Length),0,8)
    }finally{$exe.Dispose();$data.Dispose();$out.Dispose()}
    Remove-Item -LiteralPath $zipPath
}
$size=(Get-Item $setup).Length
if($size -ge 4GB) {throw 'Single-file setup is too large (4 GB or more). Use a separate data package.'}
$report=[ordered]@{Version=(Get-Item -LiteralPath $setup).VersionInfo.ProductVersion;Setup=$setup;Bytes=$size;MiB=[math]::Round($size/1MB,2);DataBytes=$dataBytes;Split=[bool]$Split;Seconds=[math]::Round($clock.Elapsed.TotalSeconds,2);Files=$hashes.Count}
$report | ConvertTo-Json | Set-Content "$Output\packaging-result.json" -Encoding UTF8
$report
