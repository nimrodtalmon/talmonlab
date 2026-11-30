# Build appbot, the Grassroots Bot (servers/appbot of the GLP fork, branch appbot-deploy, which carries the
# compiled mini-apps and the Windows libsodium prebuilt): its Dart packages.
$ErrorActionPreference = 'Continue'
Set-Location 'C:\sites\appbot\servers\appbot'
& 'C:\tools\dart-sdk\bin\dart.exe' pub get
if ($LASTEXITCODE -ne 0) { throw "dart pub get failed ($LASTEXITCODE)" }
'build-appbot: done'
