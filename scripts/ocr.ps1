# Windows built-in text reader. ocr.ps1 <file listing png paths> -> "#path", then "x y word" lines. Run with powershell.exe (5.1), not pwsh.
param([string]$list)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime];$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime];$null=[Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime]
$m=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Wait-Op($o,$t){$k=$m.MakeGenericMethod($t).Invoke($null,@($o));$k.Wait();$k.Result}
$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
foreach($p in Get-Content $list){
 $f=Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p)) ([Windows.Storage.StorageFile]);$s=Wait-Op ($f.OpenAsync(0)) ([Windows.Storage.Streams.IRandomAccessStream])
 $d=Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder]);$b=Wait-Op ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
 $r=Wait-Op ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult]);"#$p"
 foreach($l in $r.Lines){foreach($w in $l.Words){"$([int]$w.BoundingRect.X) $([int]($w.BoundingRect.Y+$w.BoundingRect.Height/2)) $($w.Text)"}}
 $s.Dispose()}
