$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$encodedPath = Join-Path $root "assets\source-icon.b64"
$encoded = (Get-Content -Raw -Path $encodedPath).Trim()
$sourceBytes = [Convert]::FromBase64String($encoded)

# Read the ICO directory and pick its largest embedded PNG frame. This keeps
# the exact BOUNTY avatar; no replacement art or alternate logo is generated.
if ($sourceBytes.Length -lt 6) { throw "Original BOUNTY icon is incomplete." }
$entryCount = [BitConverter]::ToUInt16($sourceBytes, 4)
$bestOffset = -1
$bestLength = 0
$bestArea = 0

for ($i = 0; $i -lt $entryCount; $i++) {
    $entryOffset = 6 + ($i * 16)
    if ($entryOffset + 16 -gt $sourceBytes.Length) { throw "Original ICO directory is invalid." }

    $width = [int]$sourceBytes[$entryOffset]
    $height = [int]$sourceBytes[$entryOffset + 1]
    if ($width -eq 0) { $width = 256 }
    if ($height -eq 0) { $height = 256 }

    $length = [BitConverter]::ToUInt32($sourceBytes, $entryOffset + 8)
    $offset = [BitConverter]::ToUInt32($sourceBytes, $entryOffset + 12)
    if ($length -eq 0 -or $offset + $length -gt $sourceBytes.Length) { continue }

    # Select a PNG-backed ICO frame; the largest legacy DIB frame is not a
    # standard bitmap stream and is intentionally skipped.
    if ($length -lt 8) { continue }
    $isPng = (
        $sourceBytes[$offset] -eq 137 -and
        $sourceBytes[$offset + 1] -eq 80 -and
        $sourceBytes[$offset + 2] -eq 78 -and
        $sourceBytes[$offset + 3] -eq 71 -and
        $sourceBytes[$offset + 4] -eq 13 -and
        $sourceBytes[$offset + 5] -eq 10 -and
        $sourceBytes[$offset + 6] -eq 26 -and
        $sourceBytes[$offset + 7] -eq 10
    )
    if (-not $isPng) { continue }

    $area = $width * $height
    if ($area -gt $bestArea) {
        $bestArea = $area
        $bestOffset = [int]$offset
        $bestLength = [int]$length
    }
}
if ($bestOffset -lt 0) { throw "No valid image frame found in original BOUNTY ICO." }

$frameStream = [System.IO.MemoryStream]::new($sourceBytes, $bestOffset, $bestLength, $false)
$sourceBitmap = [System.Drawing.Image]::FromStream($frameStream, $true, $true)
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
[System.IO.File]::WriteAllBytes($outputPath, $icoStream.ToArray())

$graphics.Dispose()
$bitmap.Dispose()
$sourceBitmap.Dispose()
$frameStream.Dispose()
$bitmapStream.Dispose()
$writer.Dispose()
$icoStream.Dispose()

Write-Host "Prepared BOUNTY icon at 256x256: $outputPath"
