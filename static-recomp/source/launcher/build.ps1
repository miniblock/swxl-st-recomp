# The program of Setup. The same code, with the artwork taken from the discs, is the launcher: Setup compiles it (Forge.cs).
param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference = 'Stop'
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Force $Output | Out-Null
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$wpf = "$fx\WPF"
$argsCsc = @('/nologo','/target:winexe','/platform:x64','/optimize+','/langversion:5',
    "/out:$Output\Samurai Warriors.exe", "/win32manifest:$PSScriptRoot\app.manifest",
    "/win32icon:$PSScriptRoot\resources\samurai.ico",
    '/r:System.dll','/r:System.Core.dll','/r:System.Xml.dll','/r:System.Xaml.dll',
    '/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
    "/r:$wpf\WindowsBase.dll","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll",
    '/r:System.Windows.Forms.dll','/r:Microsoft.CSharp.dll')
Get-ChildItem "$PSScriptRoot\resources" -File | Where-Object {$_.Extension -ne '.ttf'} | ForEach-Object { $argsCsc += "/resource:$($_.FullName),resources/$($_.Name)" }
$argsCsc += (Get-ChildItem "$PSScriptRoot\*.cs").FullName
& "$fx\csc.exe" @argsCsc
if ($LASTEXITCODE) { throw 'Launcher compilation failed.' }
Write-Host "Version $((Get-Item -LiteralPath "$Output\Samurai Warriors.exe").VersionInfo.ProductVersion)"  # from Version.cs
Write-Output "$Output\Samurai Warriors.exe"
