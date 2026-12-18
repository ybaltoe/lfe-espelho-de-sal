# Converte as fotos HEIC/DNG do iPhone (fotos/calor/*_medicao*) para PNG em fotos/calor/png/,
# aplicando a rotação EXIF, e escreve fotos/calor/png/horas.csv com a hora de cada foto.
# O Python (PIL) não lê HEIC; isto usa os codecs do Windows (extensões HEIF e RAW).
# Uso (PowerShell, na pasta procedimento_experimental/calor):  .\converter_fotos.ps1
Add-Type -AssemblyName PresentationCore
$fotos = Join-Path $PSScriptRoot '..\..\fotos\calor'
$saida = Join-Path $fotos 'png'
New-Item -ItemType Directory -Force $saida | Out-Null
$linhas = @('ficheiro;hora')
foreach ($f in Get-ChildItem $fotos -File | Where-Object { $_.Name -match '_medicao\d+\.(heic|dng)$' }) {
    $s = [IO.File]::OpenRead($f.FullName)
    $dec = [Windows.Media.Imaging.BitmapDecoder]::Create($s, 'None', 'OnLoad')
    $fr = $dec.Frames[0]
    $o = 1; try { $o = [int]$fr.Metadata.GetQuery('System.Photo.Orientation') } catch {}
    $img = $fr
    $ang = @{ 3 = 180; 6 = 90; 8 = 270 }[$o]
    if ($ang) { $img = New-Object Windows.Media.Imaging.TransformedBitmap($fr, (New-Object Windows.Media.RotateTransform($ang))) }
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($img))
    $w = [IO.File]::Create((Join-Path $saida "$($f.BaseName).png")); $enc.Save($w); $w.Close()
    $hora = ([datetime]$fr.Metadata.DateTaken).ToString('HH:mm:ss')
    $linhas += "$($f.BaseName);$hora"
    $s.Close()
    "$($f.Name) -> png  (hora $hora, orientação $o)"
}
$linhas | Set-Content -Encoding utf8 (Join-Path $saida 'horas.csv')
