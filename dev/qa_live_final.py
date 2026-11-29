"""실배포 최종 확인(검색 한도 아끼기): 버전·커플 UNO 열기·2/4/5단계·오류 0·스크린샷"""
import json, os
from playwright.sync_api import sync_playwright
OUT='/workspace/downloads/reel_studio_qa'
BASE='https://ssggg0.github.io/reel-studio/'
INIT="""window.__errs=[];window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));
window.addEventListener('unhandledrejection',e=>window.__errs.push('rej:'+String(e.reason&&e.reason.message||e.reason)));"""
R={}
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=3, is_mobile=True, has_touch=True,
        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    p=ctx.new_page(); errs=[]
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: '+str(e)))
    p.on('console', lambda m: errs.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    p.goto(BASE+'?preset=couples_uno', wait_until='load'); p.wait_for_timeout(5000)
    R['script_version']=p.evaluate("()=>Array.from(document.scripts).map(s=>(s.src.split('?v=')[1]||'')).filter(Boolean).slice(-1)[0]")
    R['state']=p.evaluate("()=>({tab:RS.state.ui.tab,cues:RS.state.project.cues.length,dur:+RS.util.totalDur(RS.state.project).toFixed(1),video:!!(RS.state.media.video&&RS.state.media.video.videoWidth)})")
    R['parity']=p.evaluate("""()=>{const m=document.getElementById('stageMedia').getBoundingClientRect(),k=m.height/1920;
      const s=document.getElementById('ovSub'); const r=s.getBoundingClientRect();
      const cue=RS.util.cueAt(RS.state.project,RS.state.player.t)||RS.state.project.cues[0];
      const g=RS.geom.sub(RS.state.project,cue,1920);
      return {dy:+(Math.abs((r.top-m.top)/k-g.top)).toFixed(1)};}""")
    p.screenshot(path=f'{OUT}/final_live_02_script.png')
    p.evaluate("()=>window.__rsQA.tab('preview')"); p.wait_for_timeout(700)
    p.screenshot(path=f'{OUT}/final_live_04_preview.png')
    p.evaluate("()=>window.__rsQA.audit()"); p.wait_for_timeout(500)
    R['audit']=p.evaluate("()=>document.getElementById('auditBadge').innerText")
    p.evaluate("()=>window.__rsQA.tab('upload')"); p.wait_for_timeout(1800)
    p.screenshot(path=f'{OUT}/final_live_05_upload.png')
    R['upload']=p.evaluate("()=>({titles:document.querySelectorAll('#uTitleList .title-item').length,check:document.getElementById('uCheckBadge').innerText})")
    R['errs']=errs[:10]
    R['rsErrs']=p.evaluate("()=>window.__rsErrors.slice(0,10)")
    ctx.close()
    c2=b.new_context(viewport={'width':1280,'height':900}); p2=c2.new_page(); e2=[]
    p2.add_init_script(INIT)
    p2.on('pageerror', lambda e: e2.append(str(e)))
    p2.on('console', lambda m: e2.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    p2.goto(BASE+'?preset=couples_uno', wait_until='load'); p2.wait_for_timeout(5000)
    p2.screenshot(path=f'{OUT}/final_live_desktop_script.png')
    R['errs_desktop']=e2[:10]
    c2.close(); b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
