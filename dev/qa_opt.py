"""QA: 핵심 최적화 검수 — 콘솔 오류 0 · 미리보기↔렌더 지오메트리 일치 · 스와이프 · 검색 캐시.
사용: python3 dev/qa_opt.py <base-url> <tag>
"""
import functools, json, os, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8766'
TAG = sys.argv[2] if len(sys.argv) > 2 else 'local'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if '127.0.0.1' in BASE or 'localhost' in BASE:
    port = int(BASE.rsplit(':', 1)[1].strip('/') or 8766)
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
OUT = '/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)

INIT = """window.__errs=[];window.__reqs=[];
try{const of=window.fetch;window.fetch=function(u,o){try{window.__reqs.push(String(u).slice(0,120))}catch(_){};return of.apply(this,arguments)}}catch(_){}
window.addEventListener('error',function(e){try{window.__errs.push(String(e.message||e.type)+' @'+(e.filename||'')+':'+(e.lineno||''))}catch(_){}},true);
window.addEventListener('unhandledrejection',function(e){try{window.__errs.push('rejection: '+String(e.reason&&e.reason.stack||e.reason))}catch(_){}});"""

res = {}

MOBILE_UA = ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 '
             '(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')

PARITY = """() => {
  const media = document.getElementById('stageMedia');
  const r = media.getBoundingClientRect();
  const H = r.height, W = r.width, k = H/1920;
  const box = e => { const b = e.getBoundingClientRect(); return {top:(b.top-r.top)/k, bottom:(b.bottom-r.top)/k, left:(b.left-r.left)/k, right:(b.right-r.left)/k, w:b.width/k, h:b.height/k}; };
  const sub = document.getElementById('ovSub');
  const cmt = document.getElementById('ovCmt');
  return {
    W: Math.round(W), H: Math.round(H),
    sub: getComputedStyle(sub).display === 'none' ? null : box(sub),
    cmt: getComputedStyle(cmt).display === 'none' ? null : box(cmt),
    subStyle: {fontSize: getComputedStyle(sub).fontSize, maxWidth: getComputedStyle(sub).maxWidth},
    offW: sub.scrollWidth, clientW: sub.clientWidth
  };
}"""


def attach(p, errs):
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3,
                        is_mobile=True, has_touch=True, user_agent=MOBILE_UA)
    p = ctx.new_page()
    errs = []
    attach(p, errs)
    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(1500)
    for _ in range(40):
        st = p.evaluate("()=>{const m=RS.state.media;return {dur:(m.video&&m.video.duration)||0,vw:(m.video||{}).videoWidth||0}}")
        if st['dur'] and st['vw']:
            break
        p.wait_for_timeout(250)
    res['boot'] = st

    # 1) 스타일 8종 × 몇 개 큐에서 오버레이 지오메트리 vs 렌더 지오메트리
    parity = []
    for preset in ['dopa-band', 'docu-hook', 'white-meme', 'punch-cut', 'breaking-news']:
        p.evaluate("id=>RS.__qaStyle(id)", preset) if False else p.evaluate("id=>window.__rsQA.style(id)", preset)
        p.wait_for_timeout(120)
        for idx in [0, 4, 9]:
            p.evaluate("i=>{const c=RS.state.project.cues[i]; if(c){document.querySelectorAll('#cueList .cue .cue-no')[i].click();}}", idx)
            p.wait_for_timeout(120)
            ov = p.evaluate(PARITY)
            geom = p.evaluate("()=>{const p=RS.state.project, c=p.cues.find(x=>x.id===RS.state.ui.pinnedCue)||p.cues[0];"
                              "const g=(window.__rsGeom||(()=>0)); return null}")
            audit = p.evaluate("""()=>{const p=RS.state.project, S=RS.safe;
              const c=p.cues.find(x=>x.id===RS.state.ui.pinnedCue)||p.cues[0];
              const canvas=document.createElement('canvas');const cx=canvas.getContext('2d');
              const fam=p.sub.font||'"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif';
              const wt=p.sub.weight||900; let fs=p.sub.fontSize||62;
              const maxW=1080*S.subMaxW; cx.font=wt+' '+fs+'px '+fam;
              const words=RS.util.strip(c.text).split(/\\s+/).filter(Boolean); const sp=cx.measureText(' ').width;
              let lines=1,cur=0; words.forEach(w=>{const ww=cx.measureText(w).width; if(cur===0){cur=ww;return;} if(cur+sp+ww>maxW){lines++;cur=ww;} else cur+=sp+ww;});
              if(lines>3){fs=fs*0.86;}
              const lh=fs*1.24, padY=fs*0.30; const boxH=Math.min(lines,3)*lh+padY*2;
              const cy=S.clampY(1920*(p.sub.pos||0.78), boxH+fs*0.4, 1920);
              return {lines, fs, top:Math.round(cy-boxH/2), bottom:Math.round(cy+boxH/2), maxW:Math.round(maxW)};
            }""")
            parity.append({'preset': preset, 'cue': idx + 1, 'ov': ov, 'expect': audit})
    res['parity'] = parity

    # 2) 스와이프 — 세로 스크롤 간섭 + 스타일 전환
    p.evaluate("()=>window.__rsQA.style('dopa-band')")
    p.wait_for_timeout(150)
    before = p.evaluate("()=>RS.state.project.presetId")
    box = p.evaluate("()=>{const r=document.getElementById('stageMedia').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height}}")
    # 세로 스크롤
    scroll0 = p.evaluate("()=>document.getElementById('tab-script').scrollTop")
    p.touchscreen.tap(box['x'], box['y'])
    p.evaluate("""(b)=>{const el=document.getElementById('stageMedia');
      const mk=(t,x,y)=>{const ev=new TouchEvent(t,{bubbles:true,cancelable:true,touches:t==='touchend'?[]:[new Touch({identifier:1,target:el,clientX:x,clientY:y})],changedTouches:[new Touch({identifier:1,target:el,clientX:x,clientY:y})]});el.dispatchEvent(ev);};
      mk('touchstart',b.x+80,b.y); mk('touchmove',b.x+80,b.y-160); mk('touchend',b.x+80,b.y-160);}""", box)
    p.wait_for_timeout(220)
    after_swipe = p.evaluate("()=>RS.state.project.presetId")
    scroll1 = p.evaluate("()=>document.getElementById('tab-script').scrollTop")
    res['swipe'] = {'before': before, 'after': after_swipe, 'scroll0': scroll0, 'scroll1': scroll1}

    # 3) 검색 캐시 — 같은 조건 두 번 검색 시 googleapis 호출 수
    p.evaluate("()=>window.__rsQA.tab('discover')")
    p.evaluate("()=>{window.__reqs.length=0}")
    p.evaluate("()=>window.__rsQA.preset('animal')")
    p.wait_for_timeout(6000)
    n1 = p.evaluate("()=>window.__reqs.filter(u=>u.includes('googleapis')).length")
    p.evaluate("()=>{window.__reqs.length=0}")
    p.evaluate("()=>window.__rsQA.preset('animal')")
    p.wait_for_timeout(6000)
    n2 = p.evaluate("()=>window.__reqs.filter(u=>u.includes('googleapis')).length")
    res['cache'] = {'first': n1, 'second': n2}
    res['discover'] = p.evaluate("""()=>({status:document.getElementById('discoverStatus').innerText,
      cards:document.querySelectorAll('#discoverResults .rcard').length, mode:RS.tube.lastMode})""")

    # 4) 5단계 + 점검
    p.evaluate("()=>window.__rsQA.tab('preview')")
    p.wait_for_timeout(300)
    p.evaluate("()=>window.__rsQA.audit()")
    p.wait_for_timeout(400)
    res['audit'] = p.evaluate("()=>document.getElementById('auditBadge').innerText")
    p.evaluate("()=>window.__rsQA.tab('upload')")
    p.wait_for_timeout(900)
    res['upload'] = p.evaluate("()=>({title:document.getElementById('uTitle').value, n:document.querySelectorAll('#uTitleList .title-item').length, check:document.getElementById('uCheckBadge').innerText})")
    p.screenshot(path=f'{OUT}/opt_{TAG}_05_upload_mobile.png', full_page=False)

    res['errs'] = errs[:20]
    res['rsErrs'] = p.evaluate("()=>window.__rsErrors.slice(0,20)")
    ctx.close()

    # 5) 데스크톱
    ctx2 = b.new_context(viewport={'width': 1280, 'height': 900})
    p2 = ctx2.new_page()
    errs2 = []
    attach(p2, errs2)
    p2.goto(BASE + '/', wait_until='load')
    p2.wait_for_timeout(2000)
    p2.evaluate("()=>window.__rsQA.tab('preview')")
    p2.wait_for_timeout(600)
    p2.screenshot(path=f'{OUT}/opt_{TAG}_desktop_preview.png')
    p2.evaluate("()=>window.__rsQA.tab('script')")
    p2.wait_for_timeout(600)
    p2.screenshot(path=f'{OUT}/opt_{TAG}_desktop_script.png')
    res['desktop'] = p2.evaluate("()=>window.__rsQA.state()")
    res['errs_desktop'] = errs2[:20]
    ctx2.close()
    b.close()

print(json.dumps(res, ensure_ascii=False))
print('\n=== 요약 ===')
for row in res.get('parity', []):
    ov, ex = row['ov'], row['expect']
    if not ov.get('sub'):
        print(row['preset'], row['cue'], 'sub none'); continue
    print('%-13s cue%-3d sub top %7.1f/%7d  bottom %7.1f/%7d  h %6.1f/%6d  lines %d'
          % (row['preset'], row['cue'], ov['sub']['top'], ex['top'], ov['sub']['bottom'], ex['bottom'], ov['sub']['h'], ex['bottom']-ex['top'], ex['lines']))
print('swipe', res.get('swipe'))
print('cache', res.get('cache'))
print('discover', res.get('discover'))
print('audit', res.get('audit'), '| upload', res.get('upload'))
print('errs', res.get('errs'), res.get('rsErrs'), res.get('errs_desktop'))

