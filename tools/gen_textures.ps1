# 軽量テクスチャ生成スクリプト（Windows PowerShell 5.1 / 追加インストール不要）
# 実行: powershell -ExecutionPolicy Bypass -File tools/gen_textures.ps1
# 出力: assets/tex/*.jpg|png （合計 約0.5MB。元の polyhaven 1K画像 約5MB の代わりに使う）
#  - ground_diff/ground_nor/bark_diff/bark_nor : polyhaven 1K を縮小したもの（色は元のまま）
#  - ground_ra : R=地面roughness G=地面AO B=樹皮roughness を1枚にまとめた小画像
#  - detail    : R=葉の細部 G=焼けた幹のひび B=岩の粒  （平均0.5=明るさを変えない"乗算用"。シェーダで x2 して使う）
#  - cloud     : 空の雲の濃淡（タイル）  - fx : 炎/煙/光だまりの白黒マスク（シェーダで色を付ける）
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$src=Join-Path $root 'assets\polyhaven'; $out=Join-Path $root 'assets\tex'
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Drawing.Drawing2D; using System.Drawing.Imaging; using System.IO;
public static class TexGen {
  static uint Hs(int x,int y,int s){ unchecked{ uint h=(uint)(x*374761393+y*668265263+s*1274126177); h=(h^(h>>13))*1274126177u; h=h^(h>>16); return h; } }
  static float Rn(int x,int y,int s){ return (Hs(x,y,s)&0xFFFFFF)/16777215f; }
  static int Md(int a,int p){ int r=a%p; return r<0?r+p:r; }
  static float Sm(float t){ return t*t*(3-2*t); }
  public static float VN(float x,float y,int p,int s){ int x0=(int)Math.Floor(x),y0=(int)Math.Floor(y); float fx=Sm(x-x0),fy=Sm(y-y0);
    int xa=Md(x0,p),xb=Md(x0+1,p),ya=Md(y0,p),yb=Md(y0+1,p);
    float a=Rn(xa,ya,s),b=Rn(xb,ya,s),c=Rn(xa,yb,s),d=Rn(xb,yb,s); return (a+(b-a)*fx)+((c+(d-c)*fx)-(a+(b-a)*fx))*fy; }
  public static float FBM(float x,float y,int p,int oct,int s){ float a=.5f,sum=0,n=0; for(int o=0;o<oct;o++){ sum+=a*VN(x,y,p,s+o*7); n+=a; x*=2;y*=2;p*=2;a*=.5f;} return sum/n; }
  // periodic Worley f1,f2
  public static void Wor(float x,float y,int p,int s,out float f1,out float f2){ int cx=(int)Math.Floor(x),cy=(int)Math.Floor(y); f1=9;f2=9;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ int gx=cx+i,gy=cy+j; int mx=Md(gx,p),my=Md(gy,p); float px=gx+Rn(mx,my,s),py=gy+Rn(mx,my,s+91);
      float d=(float)Math.Sqrt((px-x)*(px-x)+(py-y)*(py-y)); if(d<f1){f2=f1;f1=d;} else if(d<f2){f2=d;} } }
  static float Cl(float v){ return v<0?0:(v>1?1:v); }
  static float SS(float a,float b,float x){ float t=Cl((x-a)/(b-a)); return t*t*(3-2*t); }
  static ImageCodecInfo Jpg(){ foreach(var c in ImageCodecInfo.GetImageEncoders()) if(c.MimeType=="image/jpeg") return c; return null; }
  public static void SaveJpg(Bitmap b,string path,long q){ var ep=new EncoderParameters(1); ep.Param[0]=new EncoderParameter(System.Drawing.Imaging.Encoder.Quality,q); b.Save(path,Jpg(),ep); }
  public static Bitmap Resize(string file,int size){ using(var im=new Bitmap(file)){ var r=new Bitmap(size,size,PixelFormat.Format24bppRgb);
    using(var g=Graphics.FromImage(r)){ g.InterpolationMode=InterpolationMode.HighQualityBicubic; g.PixelOffsetMode=PixelOffsetMode.HighQuality; g.SmoothingMode=SmoothingMode.HighQuality;
      var at=new ImageAttributes(); at.SetWrapMode(WrapMode.TileFlipXY); g.DrawImage(im,new Rectangle(0,0,size,size),0,0,im.Width,im.Height,GraphicsUnit.Pixel,at); } return r; } }
  public static void ResizeJpg(string file,string dst,int size,long q){ using(var r=Resize(file,size)){ SaveJpg(r,dst,q); } }
  // pack three gray images into RGB PNG
  public static void PackRGB(string fr,string fg,string fb,string dst,int size){ using(var r=Resize(fr,size)) using(var g=Resize(fg,size)) using(var b=Resize(fb,size)) using(var o=new Bitmap(size,size,PixelFormat.Format24bppRgb)){
    for(int y=0;y<size;y++)for(int x=0;x<size;x++) o.SetPixel(x,y,Color.FromArgb(r.GetPixel(x,y).R,g.GetPixel(x,y).G,b.GetPixel(x,y).B)); o.Save(dst,ImageFormat.Png); } }
  static Bitmap FromGray(float[] v,int w,int h){ var b=new Bitmap(w,h,PixelFormat.Format24bppRgb); for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int c=(int)Math.Round(Cl(v[y*w+x])*255); b.SetPixel(x,y,Color.FromArgb(c,c,c)); } return b; }
  public static void SaveGrayPng(float[] v,int w,int h,string path){ var b=new Bitmap(w,h,PixelFormat.Format8bppIndexed); var pal=b.Palette; for(int i=0;i<256;i++)pal.Entries[i]=Color.FromArgb(i,i,i); b.Palette=pal;
    var d=b.LockBits(new Rectangle(0,0,w,h),ImageLockMode.WriteOnly,PixelFormat.Format8bppIndexed); var row=new byte[w];
    for(int y=0;y<h;y++){ for(int x=0;x<w;x++)row[x]=(byte)Math.Round(Cl(v[y*w+x])*255); System.Runtime.InteropServices.Marshal.Copy(row,0,new IntPtr(d.Scan0.ToInt64()+(long)y*d.Stride),w); }
    b.UnlockBits(d); b.Save(path,ImageFormat.Png); b.Dispose(); }
  public static void SaveGrayJpg(float[] v,int w,int h,string path,long q){ using(var b=FromGray(v,w,h)) SaveJpg(b,path,q); }
  static void Norm(float[] v){ double m=0; foreach(var x in v)m+=x; m/=v.Length; float sh=(float)(.5-m); for(int i=0;i<v.Length;i++)v[i]=Cl(v[i]+sh); }
  // cloud: periodic FBM (raw density; threshold applied in shader)
  public static void Cloud(string path,int n){ var v=new float[n*n]; for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n; float a=FBM(u*4,w*4,4,6,11); v[y*n+x]=a; }
    float mn=1,mx=0; foreach(var x in v){ if(x<mn)mn=x; if(x>mx)mx=x; } for(int i=0;i<v.Length;i++)v[i]=(v[i]-mn)/(mx-mn); SaveGrayJpg(v,n,n,path,82); }
  // detail: R=leaf G=burnt trunk B=rock
  public static void Detail(string path,int n){ var R=new float[n*n]; var G=new float[n*n]; var B=new float[n*n];
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){ float u=(float)x/n,w=(float)y/n; float f1,f2;
      Wor(u*14,w*14,14,5,out f1,out f2); float cell=Rn((int)Math.Floor(u*14),(int)Math.Floor(w*14),3); float edge=f2-f1;
      R[y*n+x]=.5f+(FBM(u*16,w*16,16,3,21)-.5f)*.55f+(cell-.5f)*.16f-(1-SS(0,.10f,edge))*.20f;
      Wor(u*7,w*7,7,9,out f1,out f2); edge=f2-f1;
      G[y*n+x]=.55f+(FBM(u*10,w*10,10,4,31)-.5f)*.55f-(1-SS(0,.09f,edge))*.40f;
      B[y*n+x]=.5f+(FBM(u*24,w*24,24,3,41)-.5f)*.7f+(Rn(x,y,77)-.5f)*.22f; }
    Norm(R);Norm(G);Norm(B);
    using(var o=new Bitmap(n,n,PixelFormat.Format24bppRgb)){ for(int y=0;y<n;y++)for(int x=0;x<n;x++){ int i=y*n+x; o.SetPixel(x,y,Color.FromArgb((int)(Cl(R[i])*255),(int)(Cl(G[i])*255),(int)(Cl(B[i])*255))); } o.Save(path,ImageFormat.Png); } }
  // fx atlas 128x128: left=flame(64x128) top-right=smoke(64x64) bottom-right=glow(64x64)
  public static void Fx(string path){ int W=256,H=128; var v=new float[W*H];
    for(int y=0;y<128;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f, h=1f-(y+.5f)/128f; // h: 0=base 1=tip
      float wob=(FBM(fx*2.5f,h*3f,64,3,5)-.5f)*.34f*h+(float)Math.Sin(h*6.5f)*.045f*h; float hw=.36f*(float)Math.Pow(1-h,.85)*(.62f+.38f*SS(0,.16f,h)); hw=Math.Max(hw,.004f);
      float d=Math.Abs(fx-.5f-wob)/hw; float core=1-SS(.15f,1f,d);
      float n=FBM(fx*3.2f,h*5.5f-0f,64,4,13); float m=core*(1.18f-.62f*h)+(n-.5f)*.62f*core*(.4f+h);
      m=Cl(m); // fade at borders
      m*=SS(0,.07f,fx)*SS(0,.07f,1-fx)*SS(0,.015f,1-h); v[y*W+x]=m; }
    for(int y=0;y<64;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f-.5f, fy=(y+.5f)/64f-.5f; float r=(float)Math.Sqrt(fx*fx+fy*fy)*2f; float n=FBM((x+.5f)/64f*3,(y+.5f)/64f*3,64,4,17);
      v[y*W+64+x]=Cl((1-SS(.15f,1f,r+(n-.5f)*.75f))*.95f)*SS(0,.06f,1-r); }
    for(int y=0;y<64;y++)for(int x=0;x<64;x++){ float fx=(x+.5f)/64f-.5f, fy=(y+.5f)/64f-.5f; float r=(float)Math.Sqrt(fx*fx+fy*fy)*2f; float t=Cl(1-r); v[(64+y)*W+64+x]=t*t; }
    for(int y=0;y<128;y++)for(int x=0;x<128;x++){ float fx=(x+.5f)/64f-1f, fy=(y+.5f)/64f-1f; float r=(float)Math.Sqrt(fx*fx+fy*fy); if(r>1f)continue;
      float mar=SS(.47f,.58f,FBM(x/128f*3,y/128f*3,64,5,51)); float val=.84f-.32f*mar+(FBM(x/128f*14,y/128f*14,64,3,61)-.5f)*.12f;
      for(int i=0;i<80;i++){ float cx=Rn(i,1,99)*1.8f-.9f, cy=Rn(i,2,99)*1.8f-.9f, q=Rn(i,3,99); float cr=.022f+q*q*.15f; float dx=fx-cx, dy=fy-cy, d=(float)Math.Sqrt(dx*dx+dy*dy);
        if(d<cr) val+=-.09f*(1-d/cr)+dx/cr*.05f; val+=.11f*(float)Math.Exp(-Math.Pow((d-cr)/(cr*.2f),2)); }
      val*=1f-.28f*r*r; v[y*W+128+x]=Cl(val); }
    SaveGrayPng(v,W,H,path); }
  // building facade 256x512 RGB PNG: R=wall luminance (mean .5, shader x2), G=window glass mask, B=lit-window mask. tile = 4 bays x 8 floors
  public static void Facade(string path){ int W=256,H=512; using(var bmp=new Bitmap(W,H,PixelFormat.Format24bppRgb)){
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){ float u=(x+.5f)/W, vv=1f-(y+.5f)/H; float fu=u*4f; int bay=(int)fu; float bu=fu-bay; float ff=vv*8f; int fl=(int)ff; float f=ff-fl;
      float R=.5f+(FBM(u*6,vv*12,6,3,71)-.5f)*.20f+(Rn(x,y,5)-.5f)*.03f; float g=0,lit=0;
      if(f<.08f) R-=.10f;
      bool inWin=bu>.2f&&bu<.8f&&f>.28f&&f<.82f, frame=bu>.16f&&bu<.84f&&f>.24f&&f<.86f&&!inWin;
      if(!inWin&&bu>.25f&&bu<.75f&&f<.28f&&f>.08f) R-=.07f*(1-f/.28f);
      if(frame) R=.72f;
      if(inWin){ g=1; R=.42f+(FBM(u*9,vv*18,9,2,81)-.5f)*.30f; if(Rn(bay,fl,123)<.14f) lit=1; if(Rn(bay,fl,321)<.12f) R*=.45f; if(Math.Abs(bu-.5f)<.012f){g=0;lit=0;R=.7f;} }
      bmp.SetPixel(x,y,Color.FromArgb((int)(Cl(R)*255),(int)(g*255),(int)(lit*255))); }
    bmp.Save(path,ImageFormat.Png); } }
}
'@
$j=[TexGen]
$g=Join-Path $src 'forrest_ground_01\forrest_ground_01_'; $b=Join-Path $src 'bark_brown_02\bark_brown_02_'
$j::ResizeJpg($g+'diff_1k.jpg',"$out\ground_diff.jpg",512,78)
$j::ResizeJpg($g+'nor_gl_1k.jpg',"$out\ground_nor.jpg",256,80)
$j::ResizeJpg($b+'diff_1k.jpg',"$out\bark_diff.jpg",256,78)
$j::ResizeJpg($b+'nor_gl_1k.jpg',"$out\bark_nor.jpg",256,80)
$j::PackRGB($g+'rough_1k.jpg',$g+'ao_1k.jpg',$b+'rough_1k.jpg',"$out\ground_ra.png",128)
$j::Detail("$out\detail.png",128)
$j::Cloud("$out\cloud.jpg",256)
$j::Fx("$out\fx.png")
$j::Facade("$out\facade.png")
Get-ChildItem $out | ForEach-Object { '{0,-18}{1,8:N1} KB' -f $_.Name,($_.Length/1KB) }
'total {0:N1} KB' -f ((Get-ChildItem $out | Measure-Object Length -Sum).Sum/1KB)
# file:// で開いてもテクスチャが読めるよう、全画像をdata URIにして1つのJSへまとめる（ブラウザは file:// 上の画像をWebGLに使うことを禁止するため）
$mimes=@{'.jpg'='image/jpeg';'.png'='image/png'}
$lines=Get-ChildItem $out -File | Where-Object { $mimes.ContainsKey($_.Extension) } | ForEach-Object { "'{0}':'data:{1};base64,{2}'" -f $_.Name,$mimes[$_.Extension],[Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
[IO.File]::WriteAllText((Join-Path $out 'tex_data.js'),("window.TEXDATA={`n"+($lines -join ",`n")+"`n};`n"),(New-Object Text.UTF8Encoding $false))
