"""Direct regression coverage for production paths not naturally reached by UI scenarios."""
import math


def run(b, check, new_page, close_ctx, st, tg, wait_phase, wait_target, aim_at, start, shoot):
    # Exercise the real WebGL renderer directly; do not replace production functions with mocks.
    ctx, p, errs, reqs = new_page(
        b, cfg={'mode': 'flick', 'time': 8, 'diff': 'normal', 'move': 'none', 'freq': '1'},
        settings={'lock': False, 'volume': 0}
    )
    try:
        state = p.evaluate("""() => ({
          supported: !!window.Aim3D && Aim3D.supported,
          info: window.Aim3D ? Aim3D.info() : null,
          size: [innerWidth, innerHeight]
        })""")
        check('coverage: WebGL renderer is available for real render-path tests',
              state['supported'], state['info'])

        if state['supported']:
            render_info = p.evaluate("""() => {
              const camera = {yaw: 0, pitch: 0, fov: 90, baseFov: 90,
                width: innerWidth, height: innerHeight,
                player: {x: 0, z: 0, height: 1.7, jumpY: 0}};
              const center = Aim3D.pointFromScreen(innerWidth/2, innerHeight/2, 20, camera);
              const side = Aim3D.pointFromScreen(innerWidth*.58, innerHeight*.48, 24, camera);
              const mark = [center[0]+.02, center[1]+.55, center[2]];
              const human = {position: center, radius: .43, alpha: .85, targetType: 'human',
                yaw: .4, trackHp: 55, trackHpMax: 100,
                humanMotion: {offset: .03, crouchBlend: .35},
                marks: [{position: mark}, {dx: .2, dy: .1}]};
              const drone = {position: side, radius: .52, alpha: .7, targetType: 'drone',
                yaw: -.3, trackHp: 25, trackHpMax: 100};
              const base = { ...camera, quality: 'low', targetColor: '#789abc',
                targets: [human, drone], boundary: {x0:-5,x1:5,z0:-4,z1:4},
                weapon: 'handgun', ads: .4, reload: .5, kick: .2 };
              const outputs = [];
              for (const quality of ['low','standard','high','unknown']) {
                for (const weapon of ['handgun','shotgun','sniper','smg','assault','unknown']) {
                  Aim3D.render({...base, quality, weapon});
                  outputs.push([quality, weapon]);
                }
              }
              // Empty target list, no boundary, invalid target color, and off-screen/behind-camera projections.
              Aim3D.render({...base, targets: [], boundary: null, targetColor: 'invalid', ads: 0, reload: 0, kick: 0});
              const behind = Aim3D.projectPoint([0, 1.7, 30], camera);
              const visible = Aim3D.projectPoint(center, camera);
              const clearOcclusion = Aim3D.isOccluded(center, camera);
              let blocked = false, blockedPlayer = false;
              for (let x=-100; x<=100 && !blocked; x+=5) {
                for (let z=-100; z<=100 && !blocked; z+=5) {
                  const point = [x, 2, z];
                  if (Aim3D.isOccluded(point, camera)) blocked = true;
                  if (Aim3D.isPlayerBlocked(x, z, .48)) blockedPlayer = true;
                }
              }
              const cameraInfo = Aim3D.cameraInfo({yaw: 35, pitch: -12, player:{x:1,z:2,height:1.1,jumpY:.4}});
              return {outputs: outputs.length, behindVisible: behind.visible, visible: visible.visible,
                clearOcclusion, blocked, blockedPlayer, cameraInfo,
                info: Aim3D.info()};
            }""")
            check('coverage: all 24 quality/weapon render combinations execute',
                  render_info['outputs'] == 24, render_info['outputs'])
            check('coverage: behind-camera projection is rejected',
                  render_info['behindVisible'] is False, render_info['behindVisible'])
            check('coverage: in-front projection is visible',
                  render_info['visible'] is True, render_info['visible'])
            check('coverage: environment occlusion and player-blocker paths execute',
                  isinstance(render_info['clearOcclusion'], bool) and
                  isinstance(render_info['blocked'], bool) and
                  isinstance(render_info['blockedPlayer'], bool),
                  {k: render_info[k] for k in ('clearOcclusion','blocked','blockedPlayer')})
            check('coverage: camera basis supports non-default yaw/pitch and player pose',
                  render_info['cameraInfo']['yaw'] == 35 and
                  render_info['cameraInfo']['pitch'] == -12 and
                  render_info['cameraInfo']['weaponAnchoredToView'] is True,
                  render_info['cameraInfo'])

        # Test the renderer's supported=false fallback when WebGL cannot be created.
        fallback_ctx, fallback_page, fallback_errs, fallback_reqs = new_page(
            b,
            cfg={'mode':'flick','time':8,'diff':'normal','move':'none','freq':'1'},
            settings={'lock':False,'volume':0},
            init_script="""(() => {
              const original = HTMLCanvasElement.prototype.getContext;
              HTMLCanvasElement.prototype.getContext = function(type, ...args) {
                if (type === 'webgl') return null;
                return original.call(this, type, ...args);
              };
            })();"""
        )
        fallback = fallback_page.evaluate("""() => ({
          supported: !!window.Aim3D && Aim3D.supported,
          startDisabled: document.getElementById('btnStart').disabled,
          graphicsErrorVisible: !document.getElementById('graphicsError').classList.contains('hidden')
        })""")
        check('coverage: WebGL unavailable fallback disables game start and shows graphics error',
              fallback['supported'] is False and fallback['startDisabled'] and fallback['graphicsErrorVisible'],
              fallback)
        close_ctx(fallback_ctx)
    finally:
        close_ctx(ctx)
