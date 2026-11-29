"""실배포 검수: https://ssggg0.github.io/reel-studio/ — 버전·발굴·스테이지·점검·렌더준비·오류 0"""
import json, os
from playwright.sync_api import sync_playwright
OUT='/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)
BASE='https://ssggg0.github.io/reel-studio/'
INIT="""window.__errs=[];window.__reqs=[];try{const of=window.fetch;window.fetch=function(u,o){try{window.__reqs.push(String(u).slice(0,100))}catch(_){};return of.apply(this,arguments)}}catch(_){}
window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));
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
    p.goto(BASE, wait_until='load'); p.wait_for_timeout(4000)
    R['version']=p.evaluate("()=>Array.from(document.scripts).map(s=>s.src.split('?v=')[1]||'').filter(Boolean).join(',')")
    R['boot']=p.evaluate("()=>({cards:document.querySelectorAll('#discoverResults .rcard').length,status:document.getElementById('discoverStatus').innerText})")
    p.screenshot(path=f'{OUT}/live_01_discover.png')
    # 검색 1회 + 같은 조건 두 번째 클릭(캐시)
    p.evaluate("()=>{document.getElementById('dKeyword').value='동물';window.__reqs.length=0;document.getElementById('dSearch').click();}")
    p.wait_for_timeout(9000)
    R['search']=p.evaluate("()=>({cards:document.querySelectorAll('#discoverResults .rcard').length,status:document.getElementById('discoverStatus').innerText,reqs:window.__reqs.filter(u=>u.includes('googleapis')).length})")
    p.screenshot(path=f'{OUT}/live_01_search.png')
    p.evaluate("()=>{window.__reqs.length=0;document.getElementById('dSearch').click();}")
    p.wait_for_timeout(6000)
    R['search_cached']=p.evaluate("()=>window.__reqs.filter(u=>u.includes('googleapis')).length")
    # 2단계: 첫 카드 다운받기 → 편집 세팅(대사 없이 기본) 확인
    p.evaluate("()=>{const b=document.querySelector('#discoverResults .rcard [data-act=dl]'); if(b) b.click();}")
    p.wait_for_timeout(3000)
    R['script']=p.evaluate("()=>({tab:RS.state.ui.tab,cueRows:document.querySelectorAll('#cueList .cue').length,stage:document.getElementById('styName').innerText,src:document.getElementById('stageSrcName').innerText,sub:(document.getElementById('ovSub')||{}).innerText||''})")
    p.screenshot(path=f'{OUT}/live_02_script.png')
    R['parity']=p.evaluate("""()=>{const m=document.getElementById('stageMedia').getBoundingClientRect(),k=m.height/1920;
      const s=document.getElementById('ovSub'); if(getComputedStyle(s).display==='none') return null;
      const r=s.getBoundingClientRect(); const cue=RS.util.cueAt(RS.state.project,RS.state.player.t)||RS.state.project.cues[0];
      const g=RS.geom.sub(RS.state.project,cue,1920);
      return {dy:+(Math.abs((r.top-m.top)/k-g.top)).toFixed(1), d2:+(Math.abs((r.bottom-m.top)/k-g.bottom)).toFixed(1)};}""")
    # 4단계 점검
    p.evaluate("()=>window.__rsQA.tab('preview')"); p.wait_for_timeout(500)
    p.evaluate("()=>window.__rsQA.audit()"); p.wait_for_timeout(500)
    R['audit']=p.evaluate("()=>document.getElementById('auditBadge').innerText")
    p.screenshot(path=f'{OUT}/live_04_preview.png')
    p.evaluate("()=>window.__rsQA.tab('upload')"); p.wait_for_timeout(1500)
    R['upload']=p.evaluate("()=>({titles:document.querySelectorAll('#uTitleList .title-item').length,check:document.getElementById('uCheckBadge').innerText,thumb:document.getElementById('uThumbCanvas').width})")
    p.screenshot(path=f'{OUT}/live_05_upload.png')
    R['errs']=errs[:10]; R['rsErrs']=p.evaluate("()=>window.__rsErrors.slice(0,10)")
    ctx.close()
    # 데스크톱
    c2=b.new_context(viewport={'width':1280,'height':900}); p2=c2.new_page(); e2=[]
    p2.add_init_script(INIT)
    p2.on('pageerror', lambda e: e2.append(str(e)))
    p2.on('console', lambda m: e2.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(4000)
    p2.screenshot(path=f'{OUT}/live_desktop_discover.png')
    p2.evaluate("()=>window.__rsQA.tab('script')"); p2.wait_for_timeout(800)
    p2.screenshot(path=f'{OUT}/live_desktop_script.png')
    R['errs_desktop']=e2[:10]
    c2.close(); b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
