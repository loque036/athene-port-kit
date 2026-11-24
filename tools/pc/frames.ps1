param([string]$Video, [string]$OutDir, [double]$Start = 0, [double]$End = -1, [double]$Step = 0.1, [int]$Width = 360)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Editing.MediaComposition, Windows.Media.Editing, ContentType = WindowsRuntime]
$null = [Windows.Media.Editing.MediaClip, Windows.Media.Editing, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.RandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$t) {
    $task = $asTaskGeneric.MakeGenericMethod($t).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Video)) ([Windows.Storage.StorageFile])
$clip = Await ([Windows.Media.Editing.MediaClip]::CreateFromFileAsync($file)) ([Windows.Media.Editing.MediaClip])
$comp = New-Object Windows.Media.Editing.MediaComposition
[System.Collections.Generic.ICollection[Windows.Media.Editing.MediaClip]].GetMethod('Add').Invoke($comp.Clips, @($clip)) | Out-Null
$dur = $comp.Duration.TotalSeconds
$props = $clip.GetVideoEncodingProperties()
"duration={0:N2}s size={1}x{2}" -f $dur, $props.Width, $props.Height
if ($End -lt 0 -or $End -gt $dur) { $End = $dur - 0.05 }
$h = [int]($Width * $props.Height / $props.Width)
New-Item -ItemType Directory -Force $OutDir | Out-Null
for ($t = $Start; $t -le $End; $t += $Step) {
    $ts = [TimeSpan]::FromSeconds($t)
    $stream = Await ($comp.GetThumbnailAsync($ts, $Width, $h, [Windows.Media.Editing.VideoFramePrecision]::NearestFrame)) ([Windows.Graphics.Imaging.ImageStream])
    $name = Join-Path $OutDir ("f_{0:000.00}.jpg" -f $t)
    $net = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
    $fs = [System.IO.File]::Create($name)
    $net.CopyTo($fs); $fs.Close(); $net.Close()
}
"done"
