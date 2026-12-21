import math

def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    ctx, p, errs, reqs = new_page(
        b, cfg={'mode':'flick','time':90,'diff':'normal','move':'none','freq':'mid'},
        settings={'lock':False}
    )
    check('視点: 訓練開始', start(p))
    p.keyboard.press('t')
    check('武器確認モーション: Tキーで表示専用アニメーションを開始する',
          p.evaluate('G.inspectT>0'),p.evaluate('G.inspectT'))
    policy=p.evaluate("""() => ({
      webgl:!!Aim3D&&Aim3D.supported&&Aim3D.info().renderer==='WebGL 3D',
      inputSurface:!(document.getElementById('cv') instanceof HTMLCanvasElement),
      noCanvas2d:typeof document.getElementById('cv').getContext==='undefined',
      worldCanvas:document.getElementById('world3d') instanceof HTMLCanvasElement,
      worldSize:document.getElementById('world3d').width>0&&document.getElementById('world3d').height>0,
      hasCrosshair:!!document.getElementById('crosshair')
    })""")
    check('描画方式: WebGL 3Dのみで動作しCanvas2D描画経路を持たない',
          all(policy.values()), policy)
    info=p.evaluate("Aim3D.info()")
    check('3D: 地面・森林・草・岩・雲・山のメッシュが生成される',
          info.get('supported') and info.get('vertices',0)>100000 and info.get('trees',0)>=60 and info.get('grass',0)>=5000 and info.get('rocks',0)>=500 and info.get('clouds',0)>=10 and info.get('mountains',0)>=3, info)
    # 2026-12-21 無効化: main側のPBRテクスチャ圧縮(128px WebP化)は、ゾンビモード時点のグラフィックを正とするマージ方針でrenderer3d.jsを採用しないため対象機能が存在しない。代替: 描画の健全性はtest_view『3D: 地面・森林…メッシュが生成される』と各モードの描画テストで確認。
    # # Texture images are intentionally downsampled and recompressed before GPU upload.
    # p.wait_for_timeout(1200)
    # textureInfo=p.evaluate("Aim3D.info().textures")
    # check('材質: 地面・樹皮のPBRテクスチャ7枚を読み込む',
    #       textureInfo.get('enabled') and textureInfo.get('requested')==7 and textureInfo.get('loaded')==7 and textureInfo.get('failed')==0,textureInfo)
    # check('材質: テクスチャを128x128へ縮小してGPUへ転送する',
    #       textureInfo.get('targetResolution')==128 and textureInfo.get('uploadedPixels')==7*128*128,textureInfo)
    # check('材質: WebP品質42%で再圧縮したテクスチャを適用する',
    #       textureInfo.get('encoding')=='image/webp' and textureInfo.get('compressedBytes',0)>0 and textureInfo.get('application')=='ground-and-bark-pbr',textureInfo)
    # check('性能: GPUテクスチャメモリ推定を700KB未満に抑える',
    #       0<textureInfo.get('estimatedGpuBytes',0)<700000 and textureInfo.get('pixelReductionPct',0)>98,textureInfo)


    lightingInfo=p.evaluate("""() => {const i=Aim3D.info();return {model:i.lightingModel,softShadowLayers:i.softShadowLayers,targetShadows:i.targetShadows};}""")
    check('照明: 空方向光と太陽方向光を組み合わせる',
          lightingInfo['model']=='hemisphere-plus-directional',lightingInfo)
    check('影: 樹木・岩の接地影を4段階の濃淡で生成する',
          lightingInfo['softShadowLayers']>=400,lightingInfo)
    check('影: 標的接地影の診断カウンターが公開される',
          'targetShadows' in lightingInfo,lightingInfo)
    detailInfo=p.evaluate("Aim3D.info()")
    check('環境形状: 広葉樹の葉群が複数メッシュとして生成される',
          detailInfo.get('foliageClusters',0)>=200,detailInfo)
    check('環境形状: 主岩に小岩片が追加される',
          detailInfo.get('rockFragments',0)>=150,detailInfo)
    check('環境形状: 地表ディテールが規定数生成される',
          detailInfo.get('groundDetail',0)==160,detailInfo)
    models=p.evaluate("""() => {
      const names=['handgun','shotgun','sniper','assault','smg'],parts=[];
      for(const weapon of names){Aim3D.render({weapon,yaw:35,pitch:12,kick:.7,flash:1,inspect:1});parts.push(Aim3D.info().weaponParts);}
      return {parts,unique:new Set(parts).size,anchored:Aim3D.cameraInfo({yaw:35,pitch:12}).weaponAnchoredToView};
    }""")
    check('3D: 5種類の武器モデルが異なる形状で描画される',
          models['unique']==5 and models['anchored'] and all(x>0 for x in models['parts']),models)
    inspection=p.evaluate("""() => {
      const cam={yaw:35,pitch:12},before=Aim3D.cameraInfo(cam).direction.slice();
      Aim3D.render({weapon:'assault',inspect:1,yaw:35,pitch:12});
      const after=Aim3D.cameraInfo(cam).direction.slice();
      return {cameraUnchanged:before.every((value,index)=>Math.abs(value-after[index])<1e-9),
              muzzle:typeof Aim3D.muzzlePoint==='function'};
    }""")
    check('武器確認モーション: ビューモデルのみ動き、カメラ方向と照準を変更しない',
          inspection['cameraUnchanged'] and inspection['muzzle'],inspection)
    tracer=p.evaluate("""() => {
      const cam={yaw:35,pitch:12,width:W,height:H,fov:68,player:{x:0,z:0,height:1.7}};
      const start=Aim3D.muzzlePoint(cam),end=Aim3D.pointFromScreen(W/2,H/2,14,cam);
      Aim3D.render({...cam,weapon:'assault',tracers:[{start,end,life:.08,maxLife:.12}]});
      return {valid:start.length===3&&end.length===3&&[...start,...end].every(Number.isFinite)};
    }""")
    check('弾道トレーサー: 銃口から3Dワールド座標へ表示用ラインを描画できる',
          tracer['valid'],tracer)
    tracerCapacity=p.evaluate("Aim3D.info().tracerBufferCapacity")
    check('弾道トレーサー: 30本分の固定描画バッファを再利用する',
          tracerCapacity==30,tracerCapacity)
    alignment=p.evaluate("""() => {
      const names=['handgun','shotgun','sniper','assault','smg'],out={};
      const base={yaw:0,pitch:0,width:W,height:H,fov:68,baseFov:68,player:{x:0,z:0,height:1.7}};
      for(const weapon of names){
        const ads={...base,weapon,ads:1},hip={...base,weapon,ads:0};
        const sight=Aim3D.projectPoint(Aim3D.sightPoint(ads),ads);
        const adsMuzzle=Aim3D.projectPoint(Aim3D.muzzlePoint(ads),ads);
        const hipMuzzle=Aim3D.projectPoint(Aim3D.muzzlePoint(hip),hip);
        out[weapon]={sightX:sight.x,sightY:sight.y,adsMuzzleX:adsMuzzle.x,adsMuzzleY:adsMuzzle.y,
                     hipMuzzleX:hipMuzzle.x,hipMuzzleY:hipMuzzle.y,hipDepth:hipMuzzle.depth};
      }
      return {center:{x:W/2,y:H/2},weapons:out};
    }""")
    aligned=alignment['weapons']
    check('ADS武器表示: 5武器すべて横中央を維持し、HUDクロスヘアより下へ退避する',
          all(abs(q['sightX']-alignment['center']['x'])<=1 and q['sightY']>alignment['center']['y']+20 for q in aligned.values()),alignment)
    sniperClearance=p.evaluate("""() => {const cam={yaw:0,pitch:0,width:W,height:H,fov:68*.34,baseFov:68,player:{x:0,z:0,height:1.7},weapon:'sniper',ads:1};const p=Aim3D.projectPoint(Aim3D.sightPoint(cam),cam);return {centerY:H/2,sightY:p.y,visible:p.y>H/2+300&&p.y<H+150};}""")
    check('スナイパーADS: 大型スコープを中央標的から退避し、中央視界を確保する',
          sniperClearance['visible'],sniperClearance)
    check('ADSトレーサー: 5武器すべて画面中央から射出される',
          all(abs(q['adsMuzzleX']-alignment['center']['x'])<=1 and abs(q['adsMuzzleY']-alignment['center']['y'])<=1 for q in aligned.values()),alignment)
    partial=p.evaluate("""() => {
      const names=['handgun','shotgun','sniper','assault','smg'],out={};
      for(const weapon of names){
        const base={yaw:0,pitch:0,width:W,height:H,fov:54,baseFov:68,player:{x:0,z:0,height:1.7},weapon,ads:.5};
        const p=Aim3D.projectPoint(Aim3D.muzzlePoint(base),base);
        out[weapon]={x:p.x,y:p.y};
      }
      return {center:{x:W/2,y:H/2},weapons:out};
    }""")
    check('ADS移行中: トレーサー始点が腰だめ位置から中央へ連続的に寄る',
          all(abs(q['x']-partial['center']['x'])<abs(aligned[w]['hipMuzzleX']-alignment['center']['x']) for w,q in partial['weapons'].items()),partial)
    inspect=p.evaluate("""() => {
      const cam={yaw:0,pitch:0,width:W,height:H,fov:68,baseFov:68,player:{x:0,z:0,height:1.7},weapon:'assault',ads:0,inspect:.7};
      const p=Aim3D.projectPoint(Aim3D.muzzlePoint(cam),cam);
      return {x:p.x,y:p.y,depth:p.depth};
    }""")
    check('武器確認中: トレーサー始点も確認モーション後の銃口変換に追従する',
          all(math.isfinite(inspect[k]) for k in ['x','y','depth']) and inspect['depth']>0,inspect)
    defaultPose=p.evaluate("""() => {
      const cam={yaw:0,pitch:0,weapon:'assault',player:{x:0,z:0,height:1.7}};
      const q=Aim3D.muzzlePoint(cam),projected=Aim3D.projectPoint(q,cam);
      return {finite:q.every(Number.isFinite)&&Number.isFinite(projected.x)&&Number.isFinite(projected.y),depth:projected.depth};
    }""")
    check('銃口座標: FOV未指定時も既定FOVでワールド位置を算出する',
          defaultPose['finite'] and defaultPose['depth']>0,defaultPose)
    check('腰だめトレーサー: 5武器それぞれの実銃口位置から射出される',
          all(q['hipMuzzleX']>alignment['center']['x']+20 for q in aligned.values()),alignment)
    check('銃口位置: 武器ごとの銃身長に応じて奥行きが異なる',
          len({round(q['hipDepth'],2) for q in aligned.values()})==5,alignment)
    expectedDepths={'handgun':2.82,'shotgun':3.90,'sniper':4.63,'assault':3.88,'smg':2.80}
    check('銃口位置: 各武器の実モデル銃身終端と一致する',
          all(abs(aligned[w]['hipDepth']-expectedDepths[w])<.03 for w in expectedDepths),
          {'weaponDepths':{w:aligned[w]['hipDepth'] for w in expectedDepths},'expected':expectedDepths})
    materialInfo=p.evaluate("Aim3D.info()")
    check('武器描画: 部位別roughness/metalness属性がWebGL頂点へ渡される',
          materialInfo.get('materialAttributes')==2 and materialInfo.get('vertexStrideFloats')==11,
          materialInfo)
    check('武器描画: 既存G.flash値から銃口マズルフラッシュを描画できる',
          materialInfo.get('muzzleFlash') is True,materialInfo)
    L=p.evaluate('__aim.test.lookLimits()')
    check('視点: 水平可動範囲は左右各180度（合計360度）',
          abs(L['x']/p.evaluate('__aim.test.pixelsPerDegree()')-180)<1e-6,L)
    mouse=p.evaluate("""() => {
      G.view.x=0;G.view.y=0;__aim.test.mouseLookBy(450,-445);__aim.test.mouseLookBy(450,-445);
      const top=Aim3D.cameraInfo(cameraOpts()).direction;
      const yaw=__aim.test.viewYawDegrees(),pitch=cameraOpts().pitch;
      G.view.x=0;G.view.y=0;for(let i=0;i<4;i++)__aim.test.mouseLookBy(-225,445);
      const bottom=Aim3D.cameraInfo(cameraOpts()).direction;
      const oldLock=Object.getOwnPropertyDescriptor(document,'pointerLockElement');
      Object.defineProperty(document,'pointerLockElement',{configurable:true,get:()=>cv});
      G.view.x=0;G.view.y=0;__aim.test.mouseLookBy(900,-890);
      const lockedYaw=__aim.test.viewYawDegrees(),lockedPitch=cameraOpts().pitch;
      if(oldLock)Object.defineProperty(document,'pointerLockElement',oldLock);else delete document.pointerLockElement;
      G.view.x=0;G.view.y=0;
      return {yaw,pitch,lockedYaw,lockedPitch,top:top[1],bottom:bottom[1],limit:__aim.test.lookLimits().up*55/H};
    }""")
    check('FPSマウス入力: 左右の角度換算が一定で、上下は±89度に制限',
          abs(mouse['yaw']-90)<1e-6 and abs(mouse['pitch']-89)<1e-6 and abs(mouse['lockedYaw']-90)<1e-6 and abs(mouse['lockedPitch']-89)<1e-6 and mouse['top']>.999 and mouse['bottom']<-.999 and abs(mouse['limit']-89)<1e-6,mouse)
    rotation=p.evaluate("""() => {
      G.view.x=0;G.view.y=0;const ppd=__aim.test.pixelsPerDegree(),directions=[];
      for(let i=0;i<4;i++){__aim.test.lookBy(ppd*90,0,true);directions.push(Aim3D.cameraInfo(cameraOpts()).direction);}
      G.view.x=0;G.view.y=-__aim.test.lookLimits().up;const up=Aim3D.cameraInfo(cameraOpts()).direction;
      G.view.y=__aim.test.lookLimits().down;const down=Aim3D.cameraInfo(cameraOpts()).direction;
      G.view.x=0;G.view.y=0;
      return {loop:directions[0][0]>.999&&directions[1][2]>.999&&directions[2][0]<-.999&&directions[3][2]<-.999,up:up[1]>.999,down:down[1]<-.999};
    }""")
    check('視点: 入力90度ごとに全周回転し、真上・真下まで向ける',
          rotation=={'loop':True,'up':True,'down':True},rotation)
    turn=p.evaluate("""() => {
      const d=[0,90,180,270].map(y=>Aim3D.cameraInfo({yaw:y}).direction);
      return {frontRear:d[0].reduce((v,n,i)=>v+n*d[2][i],0),rightLeft:d[1].reduce((v,n,i)=>v+n*d[3][i],0)};
    }""")
    check('視点: 正面・右・背面・左の360度旋回が成立する',
          turn['frontRear']<-.999 and turn['rightLeft']<-.999,turn)
    p.set_viewport_size({'width':900,'height':560})
    p.wait_for_timeout(250)
    resize=p.evaluate("""() => ({
      width:document.getElementById('world3d').width,
      height:document.getElementById('world3d').height,
      cssWidth:document.getElementById('world3d').getBoundingClientRect().width,
      cssHeight:document.getElementById('world3d').getBoundingClientRect().height
    })""")
    check('3D: リサイズ後もWebGLキャンバスが画面全体に追従する',
          resize['width']>0 and resize['height']>0 and resize['cssWidth']==900 and resize['cssHeight']==560,resize)
    p.set_viewport_size({'width':1280,'height':720})
    p.wait_for_timeout(200)
    # Every spawned target must be represented by a world-space position.
    spawn=p.evaluate("""() => {
      const t=__aim.test;G.phase='running';C.mode='flick';C.move='none';G.targets=[];G.lastSpawn=null;
      const x=t.spawnTarget({});return {exists:!!x,world:!!x?.world3d,position:x?.world3d?.position||null,radius:x?.world3d?.radius||0};
    }""")
    check('標的: 生成された標的は必ず3Dワールド座標と実寸半径を持つ',
          spawn['exists'] and spawn['world'] and len(spawn['position'])==3 and spawn['radius']>0,spawn)
    move=p.evaluate("""() => {
      const t=__aim.test;C.mode='flick';C.move='h';G.targets=[];G.lastSpawn=null;
      const x=t.spawnTarget({});if(!x?.world3d||!x.worldMove)return {ok:false};
      const before=x.world3d.position.slice();t.moveTarget(x,.1);
      return {ok:true,changed:x.world3d.position.some((v,i)=>Math.abs(v-before[i])>1e-8),world:!!x.world3d};
    }""")
    check('標的: 横移動は3Dワールド座標のみを更新する',
          move['ok'] and move['changed'] and move['world'],move)
    check('エラー・外部通信なし(3D視点テスト)',not errs and all(u.startswith(('http://127.0.0.1:','data:','blob:')) for u in reqs),(errs,reqs))
    close_ctx(ctx)
