$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$encodedPath = Join-Path $root "assets\source-icon.b64"
$encoded = (Get-Content -Raw -Path $encodedPath).Trim()
$sourceBytes = [Convert]::FromBase64String($encoded)
$sourceStream = [System.IO.MemoryStream]::new($sourceBytes)

# Ask GDI+ to load the existing BOUNTY icon at 256x256, using the icon's own
# artwork and transparency rather than substituting another logo.
$icon = [System.Drawing.Icon]::new($sourceStream, [System.Drawing.Size]::new(256, 256))
$sourceBitmap = $icon.ToBitmap()
$bitmap = [System.Drawing.Bitmap]::new(256, 256, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$graphics.Clear([System.Drawing.Color]::Transparent)
$graphics.DrawImage(
    $sourceBitmap,
    [System.Drawing.Rectangle]::new(0, 0, 256, 256),
    0,
    0,
    $sourceBitmap.Width,
    $sourceBitmap.Height,
    [System.Drawing.GraphicsUnit]::Pixel
)
$bitmapStream = [System.IO.MemoryStream]::new()
$bitmap.Save($bitmapStream, [System.Drawing.Imaging.ImageFormat]::Png)
$pngBytes = $bitmapStream.ToArray()

$outputDirectory = Join-Path $root "assets"
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
$outputPath = Join-Path $outputDirectory "BOUNTY-LAUNCHER.ico"

# An ICO directory containing a 256x256 PNG image (valid modern ICO encoding).
$icoStream = [System.IO.MemoryStream]::new()
$writer = [System.IO.BinaryWriter]::new($icoStream)
$writer.Write([UInt16]0)       # reserved
$writer.Write([UInt16]1)       # icon type
$writer.Write([UInt16]1)       # image count
$writer.Write([Byte]0)         # width: 0 means 256
$writer.Write([Byte]0)         # height: 0 means 256
$writer.Write([Byte]0)         # color count
$writer.Write([Byte]0)         # reserved
$writer.Write([UInt16]1)       # color planes
$writer.Write([UInt16]32)      # bits per pixel
$writer.Write([UInt32]$pngBytes.Length)
$writer.Write([UInt32]22)      # image offset
$writer.Write($pngBytes)
[System.IO.File]::WriteAllBytes($outputPath, $icoStream.ToArray())

$graphics.Dispose()
$bitmap.Dispose()
$sourceBitmap.Dispose()
$icon.Dispose()
$sourceStream.Dispose()
$bitmapStream.Dispose()
$writer.Dispose()
$icoStream.Dispose()

Write-Host "Prepared BOUNTY icon at 256x256: $outputPath"
