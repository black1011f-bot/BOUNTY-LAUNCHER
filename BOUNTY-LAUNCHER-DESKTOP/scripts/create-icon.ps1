$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$sourcePng = Join-Path $projectRoot "..\BOUNTY-LAUNCHER-MOBILE\app\src\main\res\mipmap-nodpi\ic_launcher.png"
$outputDirectory = Join-Path $projectRoot "assets"
$outputIcon = Join-Path $outputDirectory "BOUNTY-LAUNCHER.ico"

if (-not (Test-Path -LiteralPath $sourcePng)) {
    throw "The BOUNTY avatar PNG was not found: $sourcePng"
}

[System.IO.Directory]::CreateDirectory($outputDirectory) | Out-Null
$sourceImage = [System.Drawing.Image]::FromFile($sourcePng)
$bitmap = [System.Drawing.Bitmap]::new(256, 256, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$pngStream = [System.IO.MemoryStream]::new()
$icoStream = $null
$writer = $null

try {
    $graphics.Clear([System.Drawing.Color]::Transparent)
    $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
    $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality

    $sourceSize = [Math]::Min($sourceImage.Width, $sourceImage.Height)
    $sourceX = [int](($sourceImage.Width - $sourceSize) / 2)
    $sourceY = [int](($sourceImage.Height - $sourceSize) / 2)
    $graphics.DrawImage(
        $sourceImage,
        [System.Drawing.Rectangle]::new(0, 0, 256, 256),
        $sourceX,
        $sourceY,
        $sourceSize,
        $sourceSize,
        [System.Drawing.GraphicsUnit]::Pixel
    )

    $bitmap.Save($pngStream, [System.Drawing.Imaging.ImageFormat]::Png)
    [byte[]]$pngBytes = $pngStream.ToArray()

    # Build a valid ICO containing one 256x256, 32-bit PNG image.
    $icoStream = [System.IO.MemoryStream]::new()
    $writer = [System.IO.BinaryWriter]::new($icoStream)
    $writer.Write([UInt16]0)
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]1)
    $writer.Write([Byte]0)
    $writer.Write([Byte]0)
    $writer.Write([Byte]0)
    $writer.Write([Byte]0)
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]32)
    $writer.Write([UInt32]$pngBytes.Length)
    $writer.Write([UInt32]22)
    $writer.Write($pngBytes)
    $writer.Flush()

    [System.IO.File]::WriteAllBytes($outputIcon, $icoStream.ToArray())
    Write-Host "Created high-resolution BOUNTY icon: $outputIcon"
}
finally {
    if ($writer) { $writer.Dispose() }
    if ($icoStream) { $icoStream.Dispose() }
    if ($pngStream) { $pngStream.Dispose() }
    if ($graphics) { $graphics.Dispose() }
    if ($bitmap) { $bitmap.Dispose() }
    if ($sourceImage) { $sourceImage.Dispose() }
}