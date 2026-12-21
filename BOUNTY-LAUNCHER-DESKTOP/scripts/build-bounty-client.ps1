$ErrorActionPreference = "Stop"

$clientRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$tempRoot = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }
$workDir = Join-Path $tempRoot "Wurst7-BOUNTY"
$upstreamCommit = "3fc9e15dd83ac1cd32e7511dc831d9578f1ce249"

if (Test-Path $workDir) {
  Remove-Item $workDir -Recurse -Force
}

Write-Host "Cloning pinned Wurst Client source..."
git clone --filter=blob:none https://github.com/Wurst-Imperium/Wurst7.git $workDir
if ($LASTEXITCODE -ne 0) { throw "Git clone failed." }

git -C $workDir checkout $upstreamCommit
if ($LASTEXITCODE -ne 0) { throw "Could not check out pinned Wurst source." }

$patch = Join-Path $clientRoot "client\wurst-bounty.patch"
git -C $workDir apply --check $patch
if ($LASTEXITCODE -ne 0) { throw "BOUNTY Client patch check failed." }
git -C $workDir apply $patch
if ($LASTEXITCODE -ne 0) { throw "Could not apply BOUNTY Client patch." }

$properties = Join-Path $workDir "gradle.properties"
$content = Get-Content -Raw $properties
$content = [regex]::Replace($content, '(?m)^minecraft_version=.*$', 'minecraft_version=26.4.1')
$content = [regex]::Replace($content, '(?m)^fabric_api_version=.*$', 'fabric_api_version=0.169.5+26.4.1')
$content = [regex]::Replace($content, '(?m)^mod_version=.*$', 'mod_version=v7.58-BOUNTY-MC26.4.1')
Set-Content -Path $properties -Value $content -Encoding utf8

Write-Host "Building BOUNTY Client for Minecraft 26.4.1 with Java 25..."
Push-Location $workDir
try {
  & .\gradlew.bat build --no-daemon
  if ($LASTEXITCODE -ne 0) { throw "Wurst Gradle build failed." }
} finally {
  Pop-Location
}

$jar = Get-ChildItem (Join-Path $workDir "build\libs") -Filter "Wurst-Client-*.jar" |
  Where-Object { $_.Name -notmatch '(sources|dev|javadoc)' } |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1
if (-not $jar) { throw "Remapped Wurst Client JAR was not created." }

$clientOutput = Join-Path $clientRoot "client"
New-Item -ItemType Directory -Force -Path $clientOutput | Out-Null
Copy-Item $jar.FullName (Join-Path $clientOutput "Wurst-Client.jar") -Force
Copy-Item (Join-Path $workDir "LICENSE.txt") (Join-Path $clientOutput "WURST-LICENSE.txt") -Force

Write-Host "Bundled $($jar.Name) into $clientOutput"
