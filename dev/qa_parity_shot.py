"""미리보기(HTML 레이어) ↔ MP4 캔버스 렌더 시각 비교 + 렌더 동작 검수.
사용: python3 dev/qa_parity_shot.py
"""
import functools, json, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = '/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', 8768), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:8768'

INIT = """window.__errs=[];window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));
window.addEventListener('unhandledrejection',e=>window.__errs.push('rej:'+String(e.reason&&e.reason.message||e.reason)));"""

res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    p = ctx.new_page()
    p.add_init_script(INIT)
    errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(2500)

    # 큐를 고정해 자막·댓글·훅이 모두 뜨는 순간 비교
    p.evaluate("()=>{RS.state.player.playing=false; RS.state.ui.pinnedCue=RS.state.project.cues[4].id;}")
    p.wait_for_timeout(300)

    for preset in ['white-meme', 'dopa-band', 'punch-cut', 'breaking-news']:
        p.evaluate("id=>window.__rsQA.style(id)", preset)
        p.evaluate("()=>{RS.state.ui.pinnedCue=RS.state.project.cues[4].id;}")
        p.wait_for_timeout(250)
        p.evaluate("""()=>{
          const m=document.getElementById('stageMedia'); const r=m.getBoundingClientRect();
          let c=document.getElementById('cmpCanvas');
          if(!c){c=document.createElement('canvas');c.id='cmpCanvas';document.body.appendChild(c);}
          const W=Math.round(r.width*3), H=Math.round(r.width*16/9*3);
          c.width=W; c.height=H;
          c.style.cssText='position:fixed;left:'+r.left+'px;top:'+r.top+'px;width:'+r.width+'px;height:'+(r.width*16/9)+'px;z-index:9999;background:#000';
          const p=RS.state.project;
          const cue=p.cues[4];
          RS.render.draw(c.getContext('2d'), W, H, p, cue.start+0.5, {});
          const g=RS.geom.sub(p,cue,1920);
          window.__cmpInfo={top:+g.top.toFixed(1), cy:+g.cy.toFixed(1), boxW:+g.boxW.toFixed(1), fs:g.fs, cue:cue.text};
        }""")
        p.wait_for_timeout(120)
        # 미리보기만 / 캔버스만 따로 저장
        p.evaluate("()=>{document.getElementById('cmpCanvas').style.display='none';}")
        p.locator('#stageMedia').screenshot(path=f'{OUT}/parity_{preset}_preview.png')
        p.evaluate("()=>{document.getElementById('cmpCanvas').style.display='block';}")
        p.locator('#cmpCanvas').screenshot(path=f'{OUT}/parity_{preset}_canvas.png')
        p.evaluate("()=>{document.getElementById('cmpCanvas').style.display='none';}")
        res.setdefault('cmp_'+preset, p.evaluate("()=>window.__cmpInfo"))

    res['audit_couples'] = p.evaluate("()=>window.__rsQA.audit().map(i=>({t:i.title,ok:i.ok,d:i.detail}))")
    res['geom'] = p.evaluate("()=>window.__rsQA.geom()")

    # 데모 프로젝트 점검
    p.evaluate("()=>{window.__rsQA.demo();}")
    p.wait_for_timeout(500)
    res['audit_demo'] = p.evaluate("()=>window.__rsQA.audit().map(i=>({t:i.title,ok:i.ok,d:i.detail}))")

    # 실제 렌더 (짧게 자른 프로젝트, 720p)
    p.evaluate("""()=>{const p=RS.state.project;
      p.cues=p.cues.slice(0,3).map((c,i)=>({...c,start:i*2,end:i*2+2,sfx:i===0?'impact':''}));
      p.bgm={id:'trendy',on:true,volume:.24,duck:.5};
      window.__rsQA.resync();}""")
    p.evaluate("()=>window.__rsQA.tab('preview')")
    p.wait_for_timeout(300)
    p.select_option('#xRes', '720')
    p.click('#xStart')
    ok = False
    for _ in range(80):
        p.wait_for_timeout(500)
        st = p.evaluate("()=>({exporting:RS.state.ui.exporting, blob:!!RS.state.media.exportBlob, size:RS.state.media.exportBlob?RS.state.media.exportBlob.size:0, name:RS.state.media.exportName||'', info:(document.getElementById('xInfo')||{}).textContent||''})")
        if st['blob']:
            ok = True; break
    res['render'] = st
    res['render_ok'] = ok
    if ok:
        p.evaluate("()=>{const a=document.createElement('a');a.href=RS.state.media.exportURL;a.download=RS.state.media.exportName;document.body.appendChild(a);}")
        with p.expect_download(timeout=20000) as dl:
            p.evaluate("()=>document.getElementById('xDownload').click()")
        download = dl.value
        path = f'{OUT}/opt_render_sample.mp4'
        download.save_as(path)
        res['download'] = os.path.getsize(path)
        # 렌더된 영상의 실제 길이/오디오 트랙 확인 (페이지 안 video 엘리먼트)
        res['export_meta'] = p.evaluate("""async()=>{const v=document.getElementById('xVideo');
          if(v.readyState<1) await new Promise(r=>{v.onloadedmetadata=r;setTimeout(r,3000)});
          return {dur:v.duration, w:v.videoWidth, h:v.videoHeight};}""")
    res['errs'] = errs
    res['rsErrs'] = p.evaluate("()=>window.__rsErrors.slice(0,10)")
    p.screenshot(path=f'{OUT}/opt_after_render.png')
    b.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
