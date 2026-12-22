# 空の雲テクスチャ生成（Windows PowerShell 5.1）  実行: powershell -ExecutionPolicy Bypass -File tools/gen_sky.ps1
# assets/tex/sky.png : R=快晴(薄い筋雲のみ) G=雲少し(まばらな積雲) B=雲あり(広く厚い雲)。いずれもタイル可能。
# シェーダで3枚を別々の角度・倍率で回転して重ねるため、同じ形の繰り返しが見えない。その後 tex_data.js を再生成する。
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot; $out=Join-Path $root 'assets\tex'
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Drawing.Imaging;
public static class Sky {
  static float H(int x,int y,int p,int seed){ unchecked{ x=((x%p)+p)%p; y=((y%p)+p)%p; int h=x*374761393+y*668265263+seed*1442695041; h=(h^(h>>13))*1274126177; h^=h>>16; return (h&0xFFFFFF)/(float)0x1000000; } }
  static float VN(float x,float y,int p,int s){ int xi=(int)Math.Floor(x),yi=(int)Math.Floor(y); float fx=x-xi,fy=y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy);
    float a=H(xi,yi,p,s),b=H(xi+1,yi,p,s),c=H(xi,yi+1,p,s),d=H(xi+1,yi+1,p,s); return a+(b-a)*fx+(c-a)*fy+(a-b-c+d)*fx*fy; }
  static float FBM(float u,float v,int baseP,int oct,float pers,int seed){ float sum=0,amp=1,tot=0; int p=baseP; for(int o=0;o<oct;o++){ sum+=amp*VN(u*p,v*p,p,seed+o*7); tot+=amp; amp*=pers; p*=2; } return sum/tot; }
  // rank-normalise, then give the top cov fraction values above 0.45 (clouds)
  static float[] Chan(int n,int baseP,int oct,float pers,int seed,float cov,float maxSlope,float warp){
    var v=new float[n*n];
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n;
      float du=(FBM(u,w,3,3,.5f,seed+100)-.5f)*warp, dw=(FBM(u,w,3,3,.5f,seed+200)-.5f)*warp; // low-frequency domain warp
      v[y*n+x]=FBM(u+du,w+dw,baseP,oct,pers,seed); }
    var s=(float[])v.Clone(); Array.Sort(s);
    var o=new float[n*n]; float slope=Math.Min(maxSlope,.42f/cov);
    for(int i=0;i<v.Length;i++){ int r=Array.BinarySearch(s,v[i]); if(r<0)r=~r; float q=(float)r/s.Length; float val=.45f+(q-(1-cov))*slope; o[i]=Math.Max(0f,Math.Min(1f,val)); }
    return o; }
  public static void Make(string path,int n){
    var R=Chan(n,3,6,.58f,11,.10f,2.6f,.10f);   // clear: thin wisps only
    var G=Chan(n,4,6,.56f,23,.32f,1.5f,.12f);   // few clouds
    var B=Chan(n,3,6,.54f,37,.72f,.62f,.12f);   // cloudy
    using(var bmp=new Bitmap(n,n,PixelFormat.Format24bppRgb)){ for(int y=0;y<n;y++)for(int x=0;x<n;x++){ int i=y*n+x; bmp.SetPixel(x,y,Color.FromArgb((int)(R[i]*255),(int)(G[i]*255),(int)(B[i]*255))); } bmp.Save(path,ImageFormat.Png); } }
}
'@
[Sky]::Make("$out\sky.png",512)
$mimes=@{'.jpg'='image/jpeg';'.png'='image/png'}
$lines=Get-ChildItem $out -File | Where-Object { $mimes.ContainsKey($_.Extension) } | ForEach-Object { "'{0}':'data:{1};base64,{2}'" -f $_.Name,$mimes[$_.Extension],[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
[IO.File]::WriteAllText((Join-Path $out 'tex_data.js'),("window.TEXDATA={`n"+($lines -join ",`n")+"`n};`n"),(New-Object Text.UTF8Encoding $false))
Get-ChildItem $out | ForEach-Object { '{0,-18}{1,8:N1} KB' -f $_.Name,($_.Length/1KB) }
