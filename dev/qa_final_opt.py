"""최종 검수: 5단계 전체 흐름 + 콘솔 오류 0 + 성능/지오메트리 (모바일 390×844, 데스크톱)"""
import functools, json, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = '/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', 8769), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:8769'
TAG = 'final'

INIT = """window.__errs=[];window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));
window.addEventListener('unhandledrejection',e=>window.__errs.push('rej:'+String(e.reason&&e.reason.message||e.reason)));
window.__draws=0;
document.addEventListener('DOMContentLoaded',()=>{try{const o=RS.render.draw;RS.render.draw=function(){window.__draws++;return o.apply(this,arguments)}}catch(_){}});"""

R = {}


def watch(p, errs):
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    p = ctx.new_page()
    errs = []
    watch(p, errs)
    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(2500)

    # ① 정지 상태 유휴 비용 (2초간 R.draw 횟수)
    n0 = p.evaluate("()=>window.__draws")
    p.wait_for_timeout(2000)
    n1 = p.evaluate("()=>window.__draws")
    R['idle_draws_2s'] = n1 - n0

    # ② 미리보기 오버레이 ↔ 렌더 지오메트리 (스타일 8종 × 3큐)
    deltas = []
    for preset in ['dopa-band', 'docu-hook', 'white-meme', 'punch-cut', 'comment-flood', 'breaking-news', 'healing-vlog', 'cinema-cut']:
        p.evaluate("id=>window.__rsQA.style(id)", preset)
        p.wait_for_timeout(80)
        for idx in [0, 6, 12]:
            p.evaluate("i=>{const b=document.querySelectorAll('#cueList .cue .cue-no')[i]; if(b) b.click();}", idx)
            p.wait_for_timeout(120)
            row = p.evaluate("""()=>{const m=document.getElementById('stageMedia').getBoundingClientRect();
              const k=m.height/1920, kx=m.width/1080;
              const sub=document.getElementById('ovSub'), cmt=document.getElementById('ovCmt');
              const sb=sub.getBoundingClientRect? sub:null;
              const box=e=>{const r=e.getBoundingClientRect();return {top:(r.top-m.top)/k,bottom:(r.bottom-m.top)/k};};
              const cue=RS.state.project.cues.find(x=>x.id===RS.state.ui.pinnedCue)||RS.util.cueAt(RS.state.project,RS.state.player.t);
              const g=RS.geom.sub(RS.state.project,cue,1920); const c=RS.geom.card(RS.state.project,cue,1920);
              const shown=getComputedStyle(sub).display!=='none';
              return {preset:RS.state.project.presetId,cue:cue.text.slice(0,12),
                subOv: shown?box(sub):null, subGeo:{top:g.top,bottom:g.bottom},
                cmtOv: (c&&getComputedStyle(cmt).display!=='none')?box(cmt):null, cmtGeo: c?{top:c.y,bottom:c.y+c.boxH}:null};}""")
            d = 0
            if row['subOv'] and row['subGeo']:
                d = max(abs(row['subOv']['top'] - row['subGeo']['top']), abs(row['subOv']['bottom'] - row['subGeo']['bottom']))
            d2 = 0
            if row['cmtOv'] and row['cmtGeo']:
                d2 = max(abs(row['cmtOv']['top'] - row['cmtGeo']['top']), abs(row['cmtOv']['bottom'] - row['cmtGeo']['bottom']))
            deltas.append({'preset': preset, 'cue': idx + 1, 'sub_dy': round(d, 1), 'cmt_dy': round(d2, 1)})
    R['parity_max_sub_dy'] = max(x['sub_dy'] for x in deltas)
    R['parity_max_cmt_dy'] = max(x['cmt_dy'] for x in deltas)
    R['parity_rows'] = len(deltas)

    # ③ 설정에서 자막 크기 바꾸면 오버레이도 즉시 반영
    p.evaluate("()=>{window.__rsQA.style('dopa-band'); document.getElementById('btnSettings').click();}")
    p.wait_for_timeout(300)
    p.evaluate("""()=>{const s=document.getElementById('stSubSize'); s.value=80;
      s.dispatchEvent(new Event('input',{bubbles:true}));}""")
    p.wait_for_timeout(250)
    R['settings_overlay'] = p.evaluate("()=>{const s=document.getElementById('ovSub');return parseFloat(getComputedStyle(s).fontSize);}")
    p.evaluate("()=>{const s=document.getElementById('stSubSize'); s.value=62; s.dispatchEvent(new Event('input',{bubbles:true})); document.querySelector('[data-close=settings]').click();}")
    p.wait_for_timeout(200)

    # ④ 큐 글자 수정 → 오버레이 즉시 반영
    p.evaluate("""()=>{const t=document.querySelectorAll('#cueList .cue .cue-text')[3];
      t.value='테스트 자막 수정합니다'; t.dispatchEvent(new Event('input',{bubbles:true}));}""")
    p.wait_for_timeout(200)
    R['cue_edit_overlay'] = p.evaluate("()=>document.getElementById('ovSub').innerText")

    # ⑤ 스와이프 (가로 / 세로)
    p.evaluate("()=>window.__rsQA.style('dopa-band')")
    p.wait_for_timeout(150)
    swipe = """([dx,dy])=>{const el=document.getElementById('stageMedia');const r=el.getBoundingClientRect();
      const mk=(t,x,y)=>{const touch=new Touch({identifier:1,target:el,clientX:x,clientY:y});
        el.dispatchEvent(new TouchEvent(t,{bubbles:true,cancelable:true,touches:t==='touchend'?[]:[touch],changedTouches:[touch]}));};
      const x=r.left+r.width*0.6,y=r.top+r.height*0.4;
      mk('touchstart',x,y); mk('touchmove',x+dx,y+dy); mk('touchend',x+dx,y+dy);}"""
    b0 = p.evaluate("()=>RS.state.project.presetId")
    p.evaluate(swipe, [-120, 4])
    p.wait_for_timeout(300)
    b1 = p.evaluate("()=>RS.state.project.presetId")
    p.evaluate(swipe, [3, -140])
    p.wait_for_timeout(300)
    b2 = p.evaluate("()=>RS.state.project.presetId")
    R['swipe'] = {'start': b0, 'after_left': b1, 'after_vertical': b2,
                  'horizontal_works': b0 != b1, 'vertical_no_switch': b1 == b2}

    # ⑥ 4단계 점검·자동수정
    p.evaluate("()=>window.__rsQA.tab('preview')")
    p.wait_for_timeout(300)
    R['audit_before'] = p.evaluate("()=>window.__rsQA.audit().filter(i=>!i.ok).map(i=>i.t)")
    p.evaluate("()=>window.__rsQA.fix()")
    p.wait_for_timeout(600)
    R['audit_after'] = p.evaluate("()=>window.__rsQA.audit().filter(i=>!i.ok).map(i=>i.t)")
    R['geom_after_fix'] = p.evaluate("()=>window.__rsQA.geom()")

    # ⑦ 5단계: 제목 5안 · 썸네일 · 3줄 체크
    p.evaluate("()=>window.__rsQA.tab('upload')")
    p.wait_for_timeout(1200)
    R['upload'] = p.evaluate("""()=>({title:document.getElementById('uTitle').value.slice(0,40),
      titles:document.querySelectorAll('#uTitleList .title-item').length,
      thumb:document.getElementById('uThumbCanvas').width+'x'+document.getElementById('uThumbCanvas').height,
      check:document.getElementById('uCheckBadge').innerText})""")
    p.screenshot(path=f'{OUT}/{TAG}_05_upload_mobile.png')
    p.evaluate("()=>window.__rsQA.tab('script')")
    p.wait_for_timeout(500)
    p.screenshot(path=f'{OUT}/{TAG}_02_script_mobile.png')
    p.evaluate("()=>window.__rsQA.tab('discover')")
    p.wait_for_timeout(4000)
    R['discover'] = p.evaluate("""()=>({status:document.getElementById('discoverStatus').innerText,
      cards:document.querySelectorAll('#discoverResults .rcard').length, mode:RS.tube.lastMode})""")
    p.screenshot(path=f'{OUT}/{TAG}_01_discover_mobile.png')

    R['errs_mobile'] = errs[:10]
    R['rsErrs_mobile'] = p.evaluate("()=>window.__rsErrors.slice(0,10)")
    ctx.close()

    # 데스크톱
    ctx2 = b.new_context(viewport={'width': 1280, 'height': 900})
    p2 = ctx2.new_page()
    errs2 = []
    watch(p2, errs2)
    p2.goto(BASE + '/', wait_until='load')
    p2.wait_for_timeout(2500)
    p2.evaluate("()=>window.__rsQA.tab('preview')")
    p2.wait_for_timeout(600)
    p2.screenshot(path=f'{OUT}/{TAG}_desktop_preview.png')
    p2.evaluate("()=>window.__rsQA.tab('script')")
    p2.wait_for_timeout(600)
    p2.screenshot(path=f'{OUT}/{TAG}_desktop_script.png')
    R['desktop_state'] = p2.evaluate("()=>({errs:window.__rsErrors.length, cues:RS.state.project.cues.length, tab:RS.state.ui.tab})")
    R['errs_desktop'] = errs2[:10]
    ctx2.close()
    b.close()

print(json.dumps(R, ensure_ascii=False, indent=1))
