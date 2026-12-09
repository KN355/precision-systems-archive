# Uygulama simgesini (.ico) kodla üretir: siyah zemin üzerinde lime geometrik işaret.
# Kullanım: powershell -ExecutionPolicy Bypass -File tools\ikon-uret.ps1
param([string]$Cikti = (Join-Path $PSScriptRoot '..\assets\app.ico'))
Add-Type -AssemblyName System.Drawing

function New-Mark([int]$s) {
    $bmp = New-Object System.Drawing.Bitmap $s, $s
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = 'AntiAlias'
    $g.Clear([System.Drawing.Color]::Transparent)
    $lime = [System.Drawing.Color]::FromArgb(255, 0xC6, 0xF1, 0x35)
    $bg = [System.Drawing.Color]::FromArgb(255, 0x0A, 0x0A, 0x0A)
    $r = [Math]::Max(2, [int]($s * 0.18))
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $path.AddArc(0, 0, 2*$r, 2*$r, 180, 90); $path.AddArc($s-2*$r-1, 0, 2*$r, 2*$r, 270, 90)
    $path.AddArc($s-2*$r-1, $s-2*$r-1, 2*$r, 2*$r, 0, 90); $path.AddArc(0, $s-2*$r-1, 2*$r, 2*$r, 90, 90)
    $path.CloseFigure()
    $g.FillPath((New-Object System.Drawing.SolidBrush $bg), $path)
    # Sinyal işareti: artan yükseklikte üç dikey çubuk ve taban çizgisi
    $brush = New-Object System.Drawing.SolidBrush $lime
    $pad = $s * 0.22; $w = ($s - 2*$pad) / 5.0
    $heights = @(0.30, 0.52, 0.74)
    for ($i = 0; $i -lt 3; $i++) {
        $h = ($s - 2*$pad) * $heights[$i]
        $x = $pad + $i * 2 * $w
        $g.FillRectangle($brush, [single]$x, [single]($s - $pad - $h), [single]$w, [single]$h)
    }
    # Taban çizgisi
    $g.FillRectangle($brush, [single]($pad - $w*0.4), [single]($s - $pad + $w*0.35), [single]($s - 2*$pad + $w*0.8), [single]([Math]::Max(1, $w*0.28)))
    $g.Dispose()
    return $bmp
}

$sizes = 16, 24, 32, 48, 64, 128, 256
$pngs = foreach ($s in $sizes) {
    $ms = New-Object System.IO.MemoryStream
    (New-Mark $s).Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    , $ms.ToArray()
}
$dir = Split-Path $Cikti -Parent
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$fs = [System.IO.File]::Create($Cikti)
$bw = New-Object System.IO.BinaryWriter $fs
$bw.Write([uint16]0); $bw.Write([uint16]1); $bw.Write([uint16]$sizes.Count)
$offset = 6 + 16 * $sizes.Count
for ($i = 0; $i -lt $sizes.Count; $i++) {
    $s = $sizes[$i]; $b = if ($s -ge 256) { 0 } else { $s }
    $bw.Write([byte]$b); $bw.Write([byte]$b); $bw.Write([byte]0); $bw.Write([byte]0)
    $bw.Write([uint16]1); $bw.Write([uint16]32)
    $bw.Write([uint32]$pngs[$i].Length); $bw.Write([uint32]$offset)
    $offset += $pngs[$i].Length
}
foreach ($p in $pngs) { $bw.Write($p) }
$bw.Close()
Write-Output "Simge yazıldı: $Cikti"
