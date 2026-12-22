param([Parameter(Mandatory=$true)][string]$Folder)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows.Storage.Streams,ContentType=WindowsRuntime]
$asTask=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and $_.GetGenericArguments().Length -eq 1} | Select-Object -First 1
function Read-WinRTValue($op,$type) {
 $task=$asTask.MakeGenericMethod($type).Invoke($null,@($op))
 $task.GetAwaiter().GetResult()
}
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if(!$engine){throw 'No Windows OCR language available'}
$results=@{}
foreach($file in Get-ChildItem -LiteralPath $Folder -File -Filter '*.jpg'){
 $item=Read-WinRTValue ([Windows.Storage.StorageFile]::GetFileFromPathAsync($file.FullName)) ([Windows.Storage.StorageFile])
 $stream=Read-WinRTValue ($item.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
 try{
  $decoder=Read-WinRTValue ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bitmap=Read-WinRTValue ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  try{
   $o=Read-WinRTValue ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
   $results[$file.BaseName]=$o.Text
  }finally{$bitmap.Dispose()}
 }finally{$stream.Dispose()}
}
ConvertTo-Json -InputObject $results -Compress
