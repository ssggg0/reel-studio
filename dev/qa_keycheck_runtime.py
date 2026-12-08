"""배지 즉시 갱신 QA: 실제 AI 호출에서 400 API_KEY_INVALID를 만나면 상단 배지가 바로 '키 확인 필요'가 되는지.
로컬 서버 8899 · 키 검증을 ok로 만든 뒤 generateContent만 400으로 가로채서 확인합니다.
"""
import json, sys
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8899/'
GOOD = sys.argv[1] if len(sys.argv) > 1 else ''
R = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    p = ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.add_init_script("window.__errs=[];window.addEventListener('error',e=>window.__errs.push(String(e.message||e)));")
    p.goto(BASE, wait_until='load'); p.wait_for_timeout(1200)
    p.evaluate("""(k)=>{ RS.state.settings.gemini = k; RS.store.saveSettings(RS.state.settings); }""", GOOD)
    p.evaluate("()=>RS.ai.checkGemini({force:true})"); p.wait_for_timeout(3000)
    R['before'] = p.evaluate("()=>[document.getElementById('modeText').textContent, document.getElementById('modePill').className]")

    # 실제 생성 호출만 400 API_KEY_INVALID로 가로챕니다 (모델 목록은 정상)
    p.evaluate("""()=>{ const f=window.fetch;
      window.fetch=(u,o)=>{ const s=String(u);
        if(s.indexOf(':generateContent')>=0){
          return Promise.resolve(new Response(JSON.stringify({error:{code:400,status:'INVALID_ARGUMENT',
            message:'API key not valid. Please pass a valid API key.',details:[{reason:'API_KEY_INVALID'}]}}),
            {status:400,headers:{'Content-Type':'application/json'}}));
        }
        return f(u,o); };
    }""")
    R['call'] = p.evaluate("""async()=>{ try { await RS.ai.translateTitles([{id:'a',title:'hello world'}]); return 'no-error'; }
      catch(e){ return 'err: '+e.message; } }""")
    p.wait_for_timeout(500)
    R['after'] = p.evaluate("()=>[document.getElementById('modeText').textContent, document.getElementById('modePill').className, document.getElementById('modePill').title]")
    R['needKey'] = p.evaluate("()=>{const n=document.getElementById('needKey');return n.hidden?null:n.textContent}")
    p.screenshot(path='/workspace/downloads/keycheck_6_runtime_bad.png')
    R['errs'] = errs[:6]
    R['rsErrs'] = p.evaluate("()=>window.__rsErrors.slice(0,6)")
    ctx.close(); b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
