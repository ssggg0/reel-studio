"""Gemini 키 검증·배지 QA (로컬 서버 8899 기준)
1) 키 없음 → '일부 연결'
2) 공백·따옴표 섞인 잘못된 키 저장 → 정리되어 저장 + '키 확인 필요'(빨강)
3) YouTube 키(AIza…)를 Gemini 칸에 저장 → '키 확인 필요' + YouTube 안내
4) 정상 키 저장 → 'API 연결됨'(초록)
5) 새로고침(세션 캐시) 후에도 유지 · 콘솔 에러 0
"""
import json, sys
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8899/'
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


def open_settings(p):
    p.click('#btnSettings')
    p.wait_for_timeout(600)


def save_keys(p, yt, gm):
    open_settings(p)
    p.fill('#stYtKey', yt)
    p.fill('#stGemKey', gm)
    p.click('#stSaveKeys')
    p.wait_for_timeout(4500)  # 실제 검증 왕복
    st = p.evaluate("()=>({gem:document.getElementById('stGemState').textContent,color:document.getElementById('stGemState').style.color})")
    p.evaluate("()=>RS.closeModal('settings')")
    p.wait_for_timeout(400)
    return st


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

    p.goto(BASE, wait_until='load')
    p.wait_for_timeout(2500)
    R['1_no_key'] = badge(p)
    p.screenshot(path='/workspace/downloads/keycheck_1_nokey.png')

    # 2) 공백·따옴표 섞인 잘못된 키
    st = save_keys(p, '', '  "AQ.NOTAREALKEY0000badbadbad"  \n')
    R['2_bad_saved_field'] = st
    R['2_bad_stored'] = p.evaluate("()=>RS.state.settings.gemini")
    R['2_bad_input_after_save'] = p.evaluate("()=>document.getElementById('stGemKey').value")
    R['2_bad_badge'] = badge(p)
    p.screenshot(path='/workspace/downloads/keycheck_2_bad.png')

    # 3) YouTube 키를 Gemini 칸에
    st = save_keys(p, '', YT)
    R['3_yt_field'] = st
    R['3_yt_badge'] = badge(p)
    p.screenshot(path='/workspace/downloads/keycheck_3_ytkey.png')

    # 4) 정상 키 (있을 때만)
    if GOOD:
        st = save_keys(p, '', GOOD)
        R['4_good_field'] = st
        R['4_good_badge'] = badge(p)
        R['4_good_model'] = p.evaluate("()=>{const a=document.getElementById('aiMode');return a?a.textContent:null}")
        p.screenshot(path='/workspace/downloads/keycheck_4_good.png')
        # 5) 새로고침 후 세션 캐시 유지
        p.reload(wait_until='load')
        p.wait_for_timeout(2500)
        R['5_after_reload'] = badge(p)
        R['5_session'] = p.evaluate("()=>sessionStorage.getItem('reelstudio.keycheck.v1')")

    R['errs'] = errs[:12]
    R['rsErrs'] = p.evaluate("()=>window.__rsErrors.slice(0,12)")
    ctx.close(); b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
