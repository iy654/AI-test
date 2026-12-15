"""Deterministic tests for residual branches identified by V8 precise coverage."""
def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # Exercise init-time migrations using a legacy persisted configuration.
    # 2026-12-15: add_init_script の複数スクリプト実行順は保証されないため、旧設定は new_page の cfg 引数で最初から保存する。
    legacy_cfg = {
        'mode':'unknown-mode', 'area':'unknown-area', 'move':'v', 'freq':'invalid',
        'droneEnabled':False, 'droneMax':'99', 'droneMove':'invalid', 'dronePattern':'invalid',
        'targetColor':'not-a-color', 'size':'L'
    }
    ctx, page, errs, reqs = new_page(b, cfg=legacy_cfg, settings={'lock':False,'volume':0})
    try:
        init = page.evaluate("""() => ({
          mode:C.mode, area:C.area, move:C.move, freq:C.freq,
          droneEnabled:C.droneEnabled, droneMax:C.droneMax, droneMove:C.droneMove,
          dronePattern:C.dronePattern, targetColor:C.targetColor,
          hasSize:Object.prototype.hasOwnProperty.call(C,'size')
        })""")
        check('coverage-residual: 起動時に旧設定・不正値・廃止サイズを安全に移行',
              init == {'mode':'flick','area':'standard','move':'hv','freq':'2',
                       'droneEnabled':False,'droneMax':'1','droneMove':'free',
                       'dronePattern':'orbit','targetColor':'#687568','hasSize':False}, init)
        close_ctx(ctx)

        # Fullscreen is bypassed by test mode; stub browser APIs to exercise real branches.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        fullscreen = page.evaluate("""async () => {
          const root=document.documentElement, cv=document.getElementById('cv');
          const descriptors={
            enabled:Object.getOwnPropertyDescriptor(document,'fullscreenEnabled'),
            element:Object.getOwnPropertyDescriptor(document,'fullscreenElement'),
            request:Object.getOwnPropertyDescriptor(root,'requestFullscreen'),
            pointer:Object.getOwnPropertyDescriptor(cv,'requestPointerLock')
          };
          let calls=0, pointerCalls=0;
          try {
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:true});
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:null});
            Object.defineProperty(root,'requestFullscreen',{configurable:true,value:()=>{calls++;return Promise.resolve();}});
            Object.defineProperty(cv,'requestPointerLock',{configurable:true,value:()=>{pointerCalls++;return Promise.resolve();}});
            window.__aimTestMode=false; S.lock=true;
            __aim.startSession(); stopLoop(); await Promise.resolve();
            const success=calls===1&&pointerCalls===1;
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:root});
            __aim.startSession(); stopLoop();
            const alreadyActive=calls===1;
            Object.defineProperty(document,'fullscreenElement',{configurable:true,value:null});
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:false});
            __aim.startSession(); stopLoop();
            const disabled=calls===1;
            Object.defineProperty(document,'fullscreenEnabled',{configurable:true,value:true});
            Object.defineProperty(root,'requestFullscreen',{configurable:true,value:()=>{calls++;throw new Error('fullscreen denied');}});
            __aim.startSession(); stopLoop();
            const thrown=calls===2;
            return {success,alreadyActive,disabled,thrown};
          } finally {
            window.__aimTestMode=true; __aim.test.quitToMenu();
            for(const [key,descriptor] of Object.entries(descriptors)){
              const target=key==='request'?root:key==='pointer'?cv:document;
              const prop=key==='enabled'?'fullscreenEnabled':key==='element'?'fullscreenElement':key==='request'?'requestFullscreen':'requestPointerLock';
              if(descriptor)Object.defineProperty(target,prop,descriptor);else delete target[prop];
            }
          }
        }""")
        check('coverage-residual: 全画面APIの成功・既存全画面・未対応・例外経路',
              fullscreen == {'success':True,'alreadyActive':True,'disabled':True,'thrown':True}, fullscreen)
        close_ctx(ctx)

        # Result-advice branches, including no-advice fallback.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        advice = page.evaluate("""() => {
          const t=__aim.test, base={mode:'flick',diff:'normal',move:'none',area:'standard',
            freq:'1',time:8,score:0,hits:0,shots:0,misses:0,acc:0,avgRt:null,bestRt:null,
            // 2026-12-15: showResult は avgErrPct が数値なら avgErrPx.toFixed() も使うため、通常結果fixtureに対応する数値を設定する。
            avgErrPct:null,avgErrPx:0,fouls:0,expired:0,headshots:0,bodyHits:0,
            trackT:0,trackPct:null,trackingKills:0,group:null};
          const read=(r)=>{t.showResult(r,null);return document.getElementById('rAdvice').textContent;};
          return {
            noShots:read({...base}),
            poor:read({...base,shots:3,misses:3,acc:0,avgRt:1.1,avgErrPct:70,avgErrPx:5}),
            trackingLow:read({...base,mode:'tracking',shots:0,trackPct:40}),
            trackingHigh:read({...base,mode:'tracking',shots:0,trackPct:80}),
            reaction:read({...base,mode:'reaction',shots:1,hits:1,acc:100,fouls:2}),
            precision:read({...base,mode:'precision',shots:2,hits:2,acc:100,group:55}),
            defaultAdvice:read({...base,shots:1,hits:1,acc:100,avgRt:.2,avgErrPct:10})
          };
        }""")
        checks={'noShots':'射撃がありませんでした','poor':'命中率が',
                'trackingLow':'追従率は','trackingHigh':'安定して標的を追えています',
                'reaction':'フライングが','precision':'散布が',
                'defaultAdvice':'大きな弱点は見当たりません'}
        check('coverage-residual: 結果画面の全アドバイス分岐と既定アドバイス',
              all(fragment in advice[key] for key,fragment in checks.items()), advice)
        close_ctx(ctx)

        # Both diagonal collision slide branches with deterministic blocker behavior.
        ctx, page, errs, reqs = new_page(b, settings={'lock':False,'volume':0})
        collision = page.evaluate("""() => {
          const original=Aim3D.isPlayerBlocked, saved={...G.player}, oldView={...G.view};
          const run=(yaw) => {
            G.player.x=0;G.player.z=0;G.player.originX=0;G.player.originZ=0;
            G.view.x=yaw*__aim.test.pixelsPerDegree();G.view.y=0;
            G.phase='running';G.keys={w:true,d:true};
            Aim3D.isPlayerBlocked=(x,z)=>Math.abs(x)>1e-8&&Math.abs(z-7)>1e-8;
            __aim.test.update(.1);
            return {x:G.player.x,z:G.player.z};
          };
          let xDominant,zDominant;
          try { xDominant=run(30);zDominant=run(-30); }
          finally { Aim3D.isPlayerBlocked=original;G.keys=Object.create(null);Object.assign(G.player,saved);G.view=oldView;G.phase='menu'; }
          return {xDominant,zDominant};
        }""")
        check('coverage-residual: 斜め移動が遮られた場合にX優先・Z優先の軸滑りを実行',
              abs(collision['xDominant']['x'])>0.001 and abs(collision['xDominant']['z'])<1e-8 and
              abs(collision['zDominant']['z'])>0.001 and abs(collision['zDominant']['x'])<1e-8, collision)
        check('coverage-residual: 残余分岐テスト中にブラウザ実行時エラーなし', not errs, errs)
    finally:
        try: close_ctx(ctx)
        except Exception: pass
