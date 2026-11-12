$ErrorActionPreference='Stop'
$packageRoot=$PSScriptRoot
$javaCandidates=@()
if ($env:JAVA_HOME) {$javaCandidates+=Join-Path $env:JAVA_HOME 'bin/java.exe'}
$javaCommand=Get-Command java.exe -ErrorAction SilentlyContinue
if ($javaCommand) {$javaCandidates+=$javaCommand.Source}
$javaCandidates+='C:/Program Files/Java/jdk-21/bin/java.exe'
$javaCandidates+='C:/Program Files/Microsoft/jdk-21*/bin/java.exe'
$javaCandidates+='C:/Program Files/Eclipse Adoptium/jdk-21*/bin/java.exe'
$javaCandidates+=Join-Path $env:LOCALAPPDATA 'Packages/Microsoft.4297127D64EC6_8wekyb3d8bbwe/LocalCache/Local/runtime/java-runtime-delta/windows-x64/java-runtime-delta/bin/java.exe'
$javaCandidates+=Join-Path $env:LOCALAPPDATA 'Packages/Microsoft.4297127D64EC6_8wekyb3d8bbwe/LocalCache/Local/runtime/java-runtime-epsilon/windows-x64/java-runtime-epsilon/bin/java.exe'
$javaExe=$null
foreach ($candidate in $javaCandidates) {
    $resolved = Resolve-Path -Path $candidate -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($resolved -and (Test-Path -LiteralPath $resolved.Path)) {$javaExe=$resolved.Path;break}
}
if (-not $javaExe) {throw 'Install Java 21 or later and set JAVA_HOME.'}
$versionInfo=New-Object System.Diagnostics.ProcessStartInfo
$versionInfo.FileName=$javaExe
$versionInfo.Arguments='-version'
$versionInfo.UseShellExecute=$false
$versionInfo.CreateNoWindow=$true
$versionInfo.RedirectStandardError=$true
$versionInfo.RedirectStandardOutput=$true
$versionProcess=[System.Diagnostics.Process]::Start($versionInfo)
$versionOutput=$versionProcess.StandardError.ReadToEnd()+$versionProcess.StandardOutput.ReadToEnd()
$versionProcess.WaitForExit()
$versionMatch=[regex]::Match($versionOutput,'version "([0-9]+)')
if (-not $versionMatch.Success -or [int]$versionMatch.Groups[1].Value -lt 21) {throw 'Java 21 or later is required. Set JAVA_HOME.'}
$env:DB_URL='jdbc:h2:mem:preview;DB_CLOSE_DELAY=-1'
$env:DB_USERNAME='sa'
$env:DB_PASSWORD=''
$env:KBO_CSV_PATH='./seed/kbo_ppi_2025.csv'
$env:KBO_IMPORT_SEASON='2025'
Set-Location -LiteralPath (Join-Path $packageRoot 'kbo')
Write-Host 'Open http://127.0.0.1:8081/data-players.html after startup. Press Ctrl+C to stop.'
& $javaExe -jar build/libs/kbo-0.0.1-SNAPSHOT.jar --server.port=8081 --server.address=127.0.0.1 --kbo.dataset.path=../data --spring.web.resources.static-locations=file:./src/main/resources/static/,classpath:/static/
