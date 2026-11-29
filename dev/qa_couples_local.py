"""QA: 커플 UNO 편집본 프리셋 (?preset=couples_uno) — 모바일 390×844 + 데스크톱.
사용: python3 dev/qa_couples_local.py <base-url> <tag>
"""
import functools, json, os, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8777'
TAG = sys.argv[2] if len(sys.argv) > 2 else 'local'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if '127.0.0.1' in BASE:
    port = int(BASE.rsplit(':', 1)[1].strip('/'))
    srv = ThreadingHTTPServer(('127.0.0.1', port), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
OUT = '/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)

INIT = """window.__errs=[];window.addEventListener('error',function(e){try{window.__errs.push(String(e.message||e.type)+' @'+(e.filename||'')+':'+(e.lineno||''))}catch(_){}},true);window.addEventListener('unhandledrejection',function(e){try{window.__errs.push('rejection: '+String(e.reason&&e.reason.stack||e.reason))}catch(_){}});"""

res = {}


def attach(p, errs):
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    # ── 모바일 ────────────────────────────────────────────────
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3,
                        is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    p = ctx.new_page()
    errs = []
    attach(p, errs)

    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(1200)
    for _ in range(40):
        st = p.evaluate("""()=>{const m=RS.state.media;return {dur:(m.video&&m.video.duration)||0, vw:(m.video||{}).videoWidth||0, tab:RS.state.ui.tab}}""")
        if st['dur'] and st['vw'] and st['tab'] == 'script':
            break
        p.wait_for_timeout(250)
    res['boot'] = st
    res['proj'] = p.evaluate("""()=>{const p=RS.state.project;return {name:p.name, presetId:p.presetId, cues:p.cues.length,
        dur:+RS.util.totalDur(p).toFixed(2), tail:p.tail, hook:[p.hook.line1,p.hook.line2], hookStyle:p.hook.style,
        sub:{size:p.sub.fontSize,pos:p.sub.pos,box:p.sub.box,color:p.sub.boxColor,radius:p.sub.radius},
        titles:p.meta.titles, selected:p.meta.selected, bgm:p.bgm, src:p.source}}""")
    res['cues'] = p.evaluate("""()=>RS.state.project.cues.map((c,i)=>({n:i+1,s:+c.start.toFixed(3),e:+c.end.toFixed(3),t:c.text,sfx:c.sfx||'',at:c.sfxAt,ac:c.accent}))""")
    res['sfx'] = p.evaluate("""()=>RS.state.project.cues.filter(c=>c.sfx).map(c=>({n:RS.state.project.cues.indexOf(c)+1,id:c.sfx,name:RS.sfxName(c.sfx),at:c.sfxAt,start:+c.start.toFixed(2),end:+c.end.toFixed(2)}))""")
    res['ui'] = p.evaluate("""()=>({cueRows:document.querySelectorAll('#cueList .cue').length,
        meta:document.getElementById('projMeta').innerText, stage:document.getElementById('styName').innerText,
        idx:document.getElementById('styIdx').innerText,
        stageSrc:document.getElementById('stageSrcName').innerText, badge:document.getElementById('stageBadge').innerText,
        videoHidden:document.getElementById('stageVideo').hidden,
        poster:document.getElementById('stageVideo').getAttribute('poster')||''})""")
    p.screenshot(path=f'{OUT}/{TAG}_02_script_mobile.png')

    # 스테이지가 실제로 재생되는지
    t0 = p.evaluate("()=>document.getElementById('stageVideo').currentTime")
    p.wait_for_timeout(1500)
    t1 = p.evaluate("()=>document.getElementById('stageVideo').currentTime")
    res['stage_play'] = {'t0': round(t0, 2), 't1': round(t1, 2), 'advanced': round(t1 - t0, 2) > 0.5}

    # 큐 자막 오버레이 (큐 1 고정) — selectCue로 핀
    p.evaluate("()=>{document.querySelector('#cueList .cue[data-id=cu01] .cue-no').click();}")
    p.wait_for_timeout(500)
    res['overlay_pin1'] = p.evaluate("""()=>{const s=document.getElementById('ovSub');return {text:s.innerText, html:s.innerHTML.slice(0,220)}}""")
    p.screenshot(path=f'{OUT}/{TAG}_02_cue1_overlay.png')

    # 큐 리스트(32줄)가 보이게 스크롤 + 효과음 4곳이 붙은 큐를 열어 확인
    p.evaluate("()=>{document.querySelector('#cueList .cue[data-id=cu32] .cue-more').click();}")
    p.wait_for_timeout(300)
    p.evaluate("()=>{document.querySelector('#cueList .cue[data-id=cu32]').scrollIntoView({block:'center'});}")
    p.wait_for_timeout(400)
    res['cue32_ui'] = p.evaluate("""()=>{const r=document.querySelector('#cueList .cue[data-id=cu32]');
        return {select:r.querySelector('.cue-sfx').value, at:r.querySelector('.cue-sfxat')?r.querySelector('.cue-sfxat').value:null,
                meta:r.querySelector('.cue-meta').innerText}}""")
    p.screenshot(path=f'{OUT}/{TAG}_02_cue32_sfx.png')

    # 효과음 교체 → 시각 수정 → 삭제 → 원복
    p.select_option('#cueList .cue[data-id=cu02] .cue-more', None) if False else None
    p.evaluate("()=>{document.querySelector('#cueList .cue[data-id=cu02] .cue-more').click();}")
    p.wait_for_timeout(250)
    p.select_option('#cueList .cue[data-id=cu02] .cue-sfx', 'p015')
    p.wait_for_timeout(350)
    res['sfx_change'] = p.evaluate("""()=>{const c=RS.state.project.cues[1];return {id:c.sfx,name:RS.sfxName(c.sfx),at:c.sfxAt,
        meta:document.querySelector('#cueList .cue[data-id=cu02] .cue-meta').innerText}}""")
    p.screenshot(path=f'{OUT}/{TAG}_02_sfx_changed.png')

    p.fill('#cueList .cue[data-id=cu02] .cue-sfxat', '2.30')
    p.press('#cueList .cue[data-id=cu02] .cue-sfxat', 'Tab')
    p.wait_for_timeout(350)
    res['sfx_at_edit'] = p.evaluate("""()=>{const c=RS.state.project.cues[1];return {at:c.sfxAt,
        meta:document.querySelector('#cueList .cue[data-id=cu02] .cue-meta').innerText}}""")

    p.select_option('#cueList .cue[data-id=cu02] .cue-sfx', '')
    p.wait_for_timeout(350)
    res['sfx_clear'] = p.evaluate("""()=>{const c=RS.state.project.cues[1];return {id:c.sfx,at:c.sfxAt,
        total:RS.state.project.cues.filter(x=>x.sfx).length}}""")

    p.select_option('#cueList .cue[data-id=cu02] .cue-sfx', 'p001')
    p.wait_for_timeout(300)
    p.fill('#cueList .cue[data-id=cu02] .cue-sfxat', '2.05')
    p.press('#cueList .cue[data-id=cu02] .cue-sfxat', 'Tab')
    p.wait_for_timeout(350)
    res['sfx_restored'] = p.evaluate("""()=>{const c=RS.state.project.cues[1];return {id:c.sfx,at:c.sfxAt}}""")

    # 4단계 재생 + 효과음 발화 시각
    p.evaluate("()=>__rsQA.tab('preview')")
    p.wait_for_timeout(700)
    p.evaluate("""()=>{window.__sfxLog=[];const old=RS.audio.playSfx;
        RS.audio.playSfx=function(id,w){window.__sfxLog.push({id:id,at:+document.getElementById('pCur').innerText.split(':')[1]});return old.apply(this,arguments);};}""")
    p.evaluate("()=>{__rsQA.seek(0.6);}")
    p.evaluate("()=>__rsQA.play()")
    p.wait_for_timeout(3000)
    res['play'] = p.evaluate("""()=>{const m=RS.state.media;return {playing:RS.state.player.playing,
        vcur:+((m.video&&m.video.currentTime)||0).toFixed(2), paused:(m.video||{}).paused,
        cur:document.getElementById('pCur').innerText, dur:document.getElementById('pDur').innerText,
        sfxLog:window.__sfxLog, err:(m.video&&m.video.error&&m.video.error.code)||0}}""")
    p.evaluate("()=>__rsQA.pause()")
    p.screenshot(path=f'{OUT}/{TAG}_04_playing.png')

    p.evaluate("()=>{__rsQA.seek(20);}")
    p.wait_for_timeout(900)
    res['preview'] = p.evaluate("""()=>{const c=document.getElementById('stageMain');const ctx=c.getContext('2d');
        const d=ctx.getImageData(Math.round(c.width/2), Math.round(c.height*0.3),1,1).data;
        return {dur:document.getElementById('pDur').innerText, px:[d[0],d[1],d[2],d[3]], w:c.width,h:c.height}}""")
    p.screenshot(path=f'{OUT}/{TAG}_04_preview_mobile.png')

    # 5단계
    p.evaluate("()=>__rsQA.tab('upload')")
    p.wait_for_timeout(900)
    res['upload'] = p.evaluate("""()=>({titles:[...document.querySelectorAll('#uTitleList .title-item .ttext')].map(x=>x.innerText),
        uTitle:document.getElementById('uTitle').value, desc:(document.getElementById('uDesc').value||''),
        tags:document.getElementById('uTags').value, badge:document.getElementById('uTitleTag').innerText})""")
    p.screenshot(path=f'{OUT}/{TAG}_05_upload_mobile.png')

    # 1단계 배너
    p.evaluate("()=>__rsQA.tab('discover')")
    p.wait_for_timeout(600)
    res['banner'] = p.evaluate("""()=>({hidden:document.getElementById('presetBanner').hidden,
        text:document.getElementById('presetBanner').innerText.replace(/\\s+/g,' '),
        open:document.getElementById('pbOpen').innerText, resetHidden:document.getElementById('pbReset').hidden})""")
    p.screenshot(path=f'{OUT}/{TAG}_01_discover_banner.png')

    # 새로고침: 고친 내용 유지 + 영상 재연결
    p.evaluate("()=>{RS.state.project.cues[0].text='편집 유지 테스트';RS.store.saveProject(RS.state.project);}")
    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(2000)
    res['reload_keep'] = p.evaluate("""()=>{const p=RS.state.project,m=RS.state.media;return {text:p.cues[0].text,tab:RS.state.ui.tab,n:p.cues.length,
        dur:(m.video&&m.video.duration)||0, src:(m.video&&m.video.src)||'', stage:document.getElementById('stageVideo').hidden}}""")

    # 처음으로 되돌리기
    p.evaluate("()=>__rsQA.tab('discover')")
    p.wait_for_timeout(400)
    p.click('#pbReset')
    p.wait_for_timeout(400)
    p.screenshot(path=f'{OUT}/{TAG}_01_reset_confirm.png')
    p.click('#cfOk')
    p.wait_for_timeout(1200)
    res['fresh'] = p.evaluate("""()=>{const p=RS.state.project;return {text:p.cues[0].text,n:p.cues.length,sfx:p.cues.filter(c=>c.sfx).length,tab:RS.state.ui.tab}}""")
    p.screenshot(path=f'{OUT}/{TAG}_02_fresh_mobile.png')
    res['errors_mobile'] = errs + p.evaluate("window.__rsErrors||[]")
    ctx.close()

    # ── 데스크톱 ──────────────────────────────────────────────
    ctx2 = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
    p2 = ctx2.new_page()
    errs2 = []
    attach(p2, errs2)
    p2.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p2.wait_for_timeout(2200)
    res['desktop'] = p2.evaluate("""()=>{const p=RS.state.project,m=RS.state.media;return {tab:RS.state.ui.tab,cues:p.cues.length,
        dur:+((m.video&&m.video.duration)||0).toFixed(2), meta:document.getElementById('projMeta').innerText}}""")
    p2.screenshot(path=f'{OUT}/{TAG}_02_script_desktop.png')
    p2.evaluate("()=>__rsQA.tab('preview')")
    p2.wait_for_timeout(900)
    p2.evaluate("()=>{__rsQA.seek(33.4);}")
    p2.wait_for_timeout(800)
    p2.screenshot(path=f'{OUT}/{TAG}_04_preview_desktop.png')
    p2.evaluate("()=>__rsQA.tab('discover')")
    p2.wait_for_timeout(500)
    p2.screenshot(path=f'{OUT}/{TAG}_01_discover_desktop.png')
    res['errors_desktop'] = errs2 + p2.evaluate("window.__rsErrors||[]")
    ctx2.close()
    b.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
