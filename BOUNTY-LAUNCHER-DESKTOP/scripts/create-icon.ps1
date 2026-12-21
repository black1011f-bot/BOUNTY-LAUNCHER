$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$sourceIcon = Join-Path $projectRoot "..\BountyLauncher\Resources\BOUNTY-LAUNCHER.ico"
$outputDirectory = Join-Path $projectRoot "build"
$outputIcon = Join-Path $outputDirectory "BOUNTY-LAUNCHER.ico"

if (-not (Test-Path -LiteralPath $sourceIcon)) {
    throw "The original BOUNTY icon was not found: $sourceIcon"
}

[System.IO.Directory]::CreateDirectory($outputDirectory) | Out-Null
$iconBytes = [System.IO.File]::ReadAllBytes($sourceIcon)
if ($iconBytes.Length -lt 22) {
    throw "The original BOUNTY icon is invalid or truncated."
}

$count = [BitConverter]::ToUInt16($iconBytes, 4)
$bestEntry = $null
$bestArea = 0

for ($i = 0; $i -lt $count; $i++) {
    $entryOffset = 6 + (16 * $i)
    $width = [int]$iconBytes[$entryOffset]
    $height = [int]$iconBytes[$entryOffset + 1]
    if ($width -eq 0) { $width = 256 }
    if ($height -eq 0) { $height = 256 }

    $imageSize = [BitConverter]::ToUInt32($iconBytes, $entryOffset + 8)
    $imageOffset = [BitConverter]::ToUInt32($iconBytes, $entryOffset + 12)
    if ($imageSize -gt 0 -and $imageOffset -ge 22 -and ($imageOffset + $imageSize) -le $iconBytes.Length) {
        $area = $width * $height
        if ($area -gt $bestArea) {
            $bestArea = $area
            $bestEntry = @{
                Offset = [int]$imageOffset
                Size = [int]$imageSize
            }
        }
    }
}

if ($null -eq $bestEntry) {
    throw "No valid image entry was found in the original BOUNTY icon."
}

[byte[]]$imageData = $iconBytes[$bestEntry.Offset..($bestEntry.Offset + $bestEntry.Size - 1)]
$sourceStream = New-Object System.IO.MemoryStream(,$imageData)
$sourceImage = [System.Drawing.Image]::FromStream($sourceStream, $true, $true)
$bitmap = New-Object System.Drawing.Bitmap(256, 256, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)

try {
    $graphics.Clear([System.Drawing.Color]::Transparent)
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    $graphics.DrawImage($sourceImage, 0, 0, 256, 256)

    $pngStream = New-Object System.IO.MemoryStream
    $bitmap.Save($pngStream, [System.Drawing.Imaging.ImageFormat]::Png)
    [byte[]]$pngBytes = $pngStream.ToArray()

    # Build a valid single-image ICO containing a 256x256 PNG.
    [byte[]]$icoBytes = New-Object byte[] (22 + $pngBytes.Length)
    $icoBytes[0] = 0
    $icoBytes[1] = 0
    $icoBytes[2] = 1
    $icoBytes[3] = 0
    $icoBytes[4] = 1
    $icoBytes[5] = 0

    # Width and height are both encoded as zero for 256 pixels.
    $icoBytes[6] = 0
    $icoBytes[7] = 0
    $icoBytes[8] = 0
    $icoBytes[9] = 0
    $icoBytes[10] = 1
    $icoBytes[11] = 0
    $icoBytes[12] = 32
    $icoBytes[13] = 0

    [Array]::Copy([BitConverter]::GetBytes([uint32]$pngBytes.Length), 0, $icoBytes, 14, 4)
    [Array]::Copy([BitConverter]::GetBytes([uint32]22), 0, $icoBytes, 18, 4)
    [Array]::Copy($pngBytes, 0, $icoBytes, 22, $pngBytes.Length)
    [System.IO.File]::WriteAllBytes($outputIcon, $icoBytes)
    Write-Host "Created high-resolution BOUNTY icon: $outputIcon"
}
finally {
    if ($graphics) { $graphics.Dispose() }
    if ($bitmap) { $bitmap.Dispose() }
    if ($sourceImage) { $sourceImage.Dispose() }
    if ($sourceStream) { $sourceStream.Dispose() }
}