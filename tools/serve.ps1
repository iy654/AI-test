# 動作確認用の簡易HTTPサーバ（localhost:8123）。 実行: powershell -ExecutionPolicy Bypass -File tools/serve.ps1
$root=Split-Path -Parent $PSScriptRoot
$l=New-Object System.Net.HttpListener; $l.Prefixes.Add('http://localhost:8123/'); $l.Start()
$mime=@{'.html'='text/html; charset=utf-8';'.js'='text/javascript; charset=utf-8';'.css'='text/css';'.jpg'='image/jpeg';'.png'='image/png';'.md'='text/plain; charset=utf-8'}
while($l.IsListening){ $c=$l.GetContext(); $p=$c.Request.Url.LocalPath; if($p -eq '/'){$p='/index.html'}
  $f=Join-Path $root ([Uri]::UnescapeDataString($p).TrimStart('/').Replace('/','\'))
  if(Test-Path $f -PathType Leaf){ $b=[IO.File]::ReadAllBytes($f); $e=[IO.Path]::GetExtension($f).ToLower(); $c.Response.ContentType=$(if($mime[$e]){$mime[$e]}else{'application/octet-stream'}); $c.Response.OutputStream.Write($b,0,$b.Length) } else { $c.Response.StatusCode=404 }
  $c.Response.Close() }
