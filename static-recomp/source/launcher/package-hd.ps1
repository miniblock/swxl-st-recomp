<# Creates "Samurai Warriors HD Pack.zip" from static-recomp\texturas (read only).
   The launcher recognizes it by the manifest inside (hd-pack.tsv), not by its name. #>
param(
    [string]$Origen = "$PSScriptRoot\..\..\texturas",
    [string]$Output = "$PSScriptRoot\..\..\..\recomp_tex\work\launcher\dist",
    [string]$Version = (Get-Date -Format 'yyyy.MM.dd')
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
$Origen = [IO.Path]::GetFullPath($Origen).TrimEnd('\')
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Force $Output | Out-Null
$utf8 = New-Object Text.UTF8Encoding($false)
$clock = [Diagnostics.Stopwatch]::StartNew()
# Only the textures named in the main index: no backups, leftovers, button symbols or Purgatory Castle signs (those are in Setup).
$pngs = @(Get-Content "$Origen\textures_index.tsv" | Where-Object {$_ -and !$_.StartsWith('#')} | ForEach-Object {$_.Split("`t")[5]} | Sort-Object -Unique)
$wrong = @($pngs | Where-Object {$_ -notmatch '^[0-9a-f]{16}\.png$' -or !(Test-Path "$Origen\$_")})
if (!$pngs.Count -or $wrong.Count) { throw "The texture index has missing or unexpected files: $($wrong -join ', ')" }
$names = @('textures_index.tsv','textures_check.tsv') + $pngs
$list = New-Object 'Collections.Generic.List[string]'
$list.Add('# Samurai Warriors HD Pack: do not edit. Path, size and SHA-256 of every file.')
$list.Add("format`t1"); $list.Add("product`tSamurai Warriors HD Pack"); $list.Add("version`t$Version")
[long]$total = 0
foreach ($name in $names) {
    $file = Get-Item -LiteralPath "$Origen\$name"; $total += $file.Length
    $list.Add("textures/$name`t$($file.Length)`t$((Get-FileHash $file -Algorithm SHA256).Hash -replace '(..)(?!$)','$1-')")
}
$readme = @"
SAMURAI WARRIORS HD PACK

Optional high-detail textures for the Samurai Warriors collection.

Keep this ZIP as it is: do not unpack it.
In Setup, or later in the game launcher (Add Discs), choose it or drag it onto
the HD Texture Pack card. The launcher checks every file before using it.

To turn the textures off or on: Settings > Enhanced Textures.
Personal use only.
"@ -replace '\r?\n',"`r`n"
$target = Join-Path $Output 'Samurai Warriors HD Pack.zip'
$temp = "$target.new"
$stream = [IO.File]::Create($temp)
$zip = New-Object IO.Compression.ZipArchive($stream,[IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($text in @(@('hd-pack.tsv',(($list -join "`r`n")+"`r`n")),@('README.txt',$readme))) {
        $out = $zip.CreateEntry($text[0]).Open(); $bytes = $utf8.GetBytes($text[1])
        try { $out.Write($bytes,0,$bytes.Length) } finally { $out.Dispose() }
    }
    foreach ($name in $names) {
        # PNG files are already compressed.
        $level = if ($name.EndsWith('.png')) { [IO.Compression.CompressionLevel]::NoCompression } else { [IO.Compression.CompressionLevel]::Optimal }
        $out = $zip.CreateEntry("textures/$name",$level).Open(); $in = [IO.File]::OpenRead("$Origen\$name")
        try { $in.CopyTo($out) } finally { $in.Dispose(); $out.Dispose() }
    }
} finally { $zip.Dispose(); $stream.Dispose() }
Move-Item -LiteralPath $temp -Destination $target -Force
[ordered]@{Zip=$target;Bytes=(Get-Item $target).Length;Files=$names.Count;TextureBytes=$total;Version=$Version;Seconds=[math]::Round($clock.Elapsed.TotalSeconds,1)}
