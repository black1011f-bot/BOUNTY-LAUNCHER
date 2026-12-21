$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$sourceIcon = Join-Path $projectRoot "..\BountyLauncher\Resources\BOUNTY-LAUNCHER.ico"
$outputDirectory = Join-Path $projectRoot "assets"
$outputIcon = Join-Path $outputDirectory "BOUNTY-LAUNCHER.ico"

if (-not (Test-Path -LiteralPath $sourceIcon)) {
    throw "The original BOUNTY icon was not found: $sourceIcon"
}

[System.IO.Directory]::CreateDirectory($outputDirectory) | Out-Null

# Ask Windows to render the existing BOUNTY ICO at 256x256.
# This preserves the user's actual icon while adding the resolution required by Windows packaging.
$sourceIconObject = [System.Drawing.Icon]::new($sourceIcon, [System.Drawing.Size]::new(256, 256))
$sourceImage = $sourceIconObject.ToBitmap()
$bitmap = New-Object System.Drawing.Bitmap(256, 256, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$pngStream = New-Object System.IO.MemoryStream

try {
    $graphics.Clear([System.Drawing.Color]::Transparent)
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    $graphics.DrawImage($sourceImage, 0, 0, 256, 256)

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
    if ($sourceIconObject) { $sourceIconObject.Dispose() }
    if ($pngStream) { $pngStream.Dispose() }
}