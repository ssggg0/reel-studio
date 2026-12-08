"""실배포(https://ssggg0.github.io/reel-studio/) 키 검증·배지 라이브 QA — 390×844 아이폰
1) 버전·새 코드 반영 확인
2) 저장된 잘못된 키로 새로고침 → 초기 로드 검증으로 '키 확인 필요'
3) 설정에서 따옴표·공백 섞인 잘못된 키 저장 → 정리 저장 + '키 확인 필요'
4) YouTube 키(AIza…)를 Gemini 칸에 → YouTube 안내
5) 정상 키 → 'API 연결됨'
6) 콘솔 에러(JS) 0 / window.__rsErrors 0
"""
import json, sys
from playwright.sync_api import sync_playwright

BASE = 'https://ssggg0.github.io/reel-studio/'
GOOD = sys.argv[1] if len(sys.argv) > 1 else ''
YT = 'AIzaSyDN8VxqW2pY5ZxkVJTmpvAnk4q3vVWfIGw'
R = {}
INIT = """window.__errs=[];
window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));
window.addEventListener('unhandledrejection',e=>window.__errs.push('rej:'+String(e.reason&&e.reason.message||e.reason)));"""


def badge(p):
    return p.evaluate("""()=>{const pl=document.getElementById('modePill');
      return {text:document.getElementById('modeText').textContent, cls:pl.className,
              title:pl.title, color:getComputedStyle(pl).color,
              needKey:document.getElementById('needKey').hidden?null:document.getElementById('needKey').textContent};}""")


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3,
                        is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    p = ctx.new_page()
    errs = []
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)

    p.goto(BASE, wait_until='load'); p.wait_for_timeout(3000)
    R['version'] = p.evaluate("()=>Array.from(document.scripts).map(s=>(s.src.split('?v=')[1]||'')).filter(Boolean).slice(-1)[0]")
    R['has_cleanKey'] = p.evaluate("()=>typeof RS.cleanKey==='function' && typeof RS.ai.checkGemini==='function'")
    R['cleanKey_test'] = p.evaluate("""()=>{const raw='  "  AQ.abc def\\n"\\n';
      return {clean:RS.cleanKey(raw), yt:RS.keyKind('AIzaSyDN8VxqW2pY5ZxkVJTmpvAnk4q3vVWfIGw'), aq:RS.keyKind('AQ.Ab8xyz')};}""")
    R['1_first_visit'] = badge(p)
    p.screenshot(path='/workspace/downloads/live_keycheck_1_nokey.png')

    # 2) 저장된 잘못된 키 + 새로고침 → 초기 로드 검증
    p.evaluate("""()=>{ const s=RS.store.loadSettings()||{}; s.gemini='  "AQ.NOTAREALKEY0000badbad"\\n';
      RS.store.saveSettings(s); }""")
    p.reload(wait_until='load'); p.wait_for_timeout(4000)
    R['2_stored_bad'] = badge(p)
    R['2_stored_value'] = p.evaluate("()=>RS.state.settings.gemini")
    p.screenshot(path='/workspace/downloads/live_keycheck_2_storedbad.png')

    # 3) 설정 저장 (따옴표·공백 섞인 잘못된 키)
    p.click('#btnSettings'); p.wait_for_timeout(600)
    p.fill('#stGemKey', '  "AQ.NOTAREALKEY0000badbad"  \n')
    p.click('#stSaveKeys'); p.wait_for_timeout(4500)
    R['3_field_state'] = p.evaluate("()=>({msg:document.getElementById('stGemState').textContent,input:document.getElementById('stGemKey').value})")
    p.evaluate("()=>RS.closeModal('settings')"); p.wait_for_timeout(400)
    R['3_badge'] = badge(p)
    p.screenshot(path='/workspace/downloads/live_keycheck_3_bad.png')

    # 4) YouTube 키를 Gemini 칸에
    p.click('#btnSettings'); p.wait_for_timeout(600)
    p.fill('#stGemKey', YT)
    p.click('#stSaveKeys'); p.wait_for_timeout(4500)
    R['4_field_state'] = p.evaluate("()=>document.getElementById('stGemState').textContent")
    p.evaluate("()=>RS.closeModal('settings')"); p.wait_for_timeout(400)
    R['4_badge'] = badge(p)
    p.screenshot(path='/workspace/downloads/live_keycheck_4_ytkey.png')

    # 5) 정상 키
    if GOOD:
        p.click('#btnSettings'); p.wait_for_timeout(600)
        p.fill('#stGemKey', '  ' + GOOD + '\n')
        p.click('#stSaveKeys'); p.wait_for_timeout(5000)
        R['5_field_state'] = p.evaluate("()=>({msg:document.getElementById('stGemState').textContent,input:document.getElementById('stGemKey').value.length})")
        p.evaluate("()=>RS.closeModal('settings')"); p.wait_for_timeout(400)
        R['5_badge'] = badge(p)
        p.screenshot(path='/workspace/downloads/live_keycheck_5_good.png')
        p.reload(wait_until='load'); p.wait_for_timeout(3500)
        R['5_after_reload'] = badge(p)

    # 6) 비회귀: 탭 이동·대본 카드·콘솔
    p.evaluate("()=>window.__rsQA && window.__rsQA.tab && window.__rsQA.tab('script')"); p.wait_for_timeout(800)
    p.evaluate("()=>window.__rsQA && window.__rsQA.tab && window.__rsQA.tab('discover')"); p.wait_for_timeout(800)
    R['cues'] = p.evaluate("()=>RS.state.project.cues.length")
    R['errs'] = errs[:12]
    R['rsErrs'] = p.evaluate("()=>window.__rsErrors.slice(0,12)")
    ctx.close(); b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
