# Build gbot, the Grassroots Bot (servers/gbot of the GLP fork, branch gbot-deploy, which carries the certified
# chess.glpw and the Windows libsodium prebuilt): its Dart packages.
$ErrorActionPreference = 'Continue'
Set-Location 'C:\sites\gbot\servers\gbot'
& 'C:\tools\dart-sdk\bin\dart.exe' pub get
if ($LASTEXITCODE -ne 0) { throw "dart pub get failed ($LASTEXITCODE)" }
'build-gbot: done'
