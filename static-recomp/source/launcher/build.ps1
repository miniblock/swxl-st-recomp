param([string]$Output = "$PSScriptRoot\..\..\..\recomp_tex\work\launcher\bin")
$ErrorActionPreference = 'Stop'
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Force $Output | Out-Null
if (!(Test-Path "$PSScriptRoot\resources\samurai.ico")) {
    & C:\Python39\python.exe "$PSScriptRoot\assets.py"
    if ($LASTEXITCODE) { throw 'Could not prepare embedded resources.' }
}
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$wpf = "$fx\WPF"
$writer = New-Object System.Resources.ResourceWriter("$Output\Samurai Warriors.g.resources")
Get-ChildItem "$PSScriptRoot\resources\*.ttf" -File | ForEach-Object {
    $writer.AddResource("resources/$($_.Name.ToLowerInvariant())", [IO.File]::OpenRead($_.FullName), $true)
}
$writer.Generate()
$writer.Close()
$argsCsc = @('/nologo','/target:winexe','/platform:x64','/optimize+','/langversion:5',
    "/out:$Output\Samurai Warriors.exe", "/win32manifest:$PSScriptRoot\app.manifest",
    "/win32icon:$PSScriptRoot\resources\samurai.ico",
    '/r:System.dll','/r:System.Core.dll','/r:System.Xml.dll','/r:System.Xaml.dll',
    '/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
    "/r:$wpf\WindowsBase.dll","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll",
    '/r:System.Windows.Forms.dll','/r:Microsoft.CSharp.dll')
$argsCsc += "/resource:$Output\Samurai Warriors.g.resources,Samurai Warriors.g.resources"
Get-ChildItem "$PSScriptRoot\resources" -File | Where-Object {$_.Extension -ne '.ttf'} | ForEach-Object { $argsCsc += "/resource:$($_.FullName),resources/$($_.Name)" }
$argsCsc += (Get-ChildItem "$PSScriptRoot\*.cs").FullName
& "$fx\csc.exe" @argsCsc
if ($LASTEXITCODE) { throw 'Launcher compilation failed.' }
Remove-Item -LiteralPath "$Output\Samurai Warriors.g.resources"
Copy-Item "$PSScriptRoot\resources\*.ico" $Output -Force
Write-Host "Version $((Get-Item -LiteralPath "$Output\Samurai Warriors.exe").VersionInfo.ProductVersion)"  # from Version.cs
Write-Output "$Output\Samurai Warriors.exe"
