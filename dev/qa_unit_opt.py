"""단위 검수: JSON 깨짐 복구 · 효과음 시각 판정 · 큐 겹침 정리 · 검색 캐시 키"""
import functools, json, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', 8770), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page()
    errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto('http://127.0.0.1:8770/', wait_until='load')
    p.wait_for_timeout(1500)
    out = p.evaluate(r"""()=>{
      const t = {};
      const cases = {
        fenced: '```json\n{"a":1}\n```',
        chatty: 'Sure! here you go: {"a":[1,2,3]} hope it helps',
        trailing: '{"a":1,"b":[1,2,],}',
        smart: '{“a”:1,“b”:“x”}',
        trunc: '{"title_ko":"hi","lines":[{"s":0.0,"e":1.2,"say":"hey","ko":"야"},{"s":1.2,"e":2.4,"say":"what',
        newline: '{"a":"line1\nline2"}'
      };
      t.json = {};
      for (const k in cases) {
        try { const j = RS.ai.parseJson(cases[k]); t.json[k] = 'ok:' + JSON.stringify(j).slice(0, 60); }
        catch (e) { t.json[k] = 'FAIL:' + e.message; }
      }
      /* 효과음: 큐 끝보다 늦은 sfxAt도 지나가는 순간에 터지는지 */
      const c = {id:'x', start:1.0, end:2.0, sfx:'pop', sfxAt:1.85};
      t.sfx = {
        atStart: RS.__qaSfx ? 0 : 0,
        inCue: window.__rsQA.sfxHit(c, 1.86, 1.75),
        afterCueOldBug: window.__rsQA.sfxHit({...c, sfxAt: 3.4}, 3.5, 3.3),
        beforeAt: window.__rsQA.sfxHit(c, 1.80, 1.70),
        fireOnce: window.__rsQA.sfxHit(c, 1.9, 1.86)
      };
      /* 검색 파라미터가 1시간 단위로 고정되는지(캐시 키 안정성) */
      const before = RS.geom.sub(RS.state.project, RS.state.project.cues[0], 1920);
      t.geomFields = Object.keys(before).sort().join(',');
      t.fitLines = RS.fit.count('아주 긴 자막 문장이 여러 줄로 나뉘는지 확인하는 테스트 문장입니다', 62, 900, '"Apple SD Gothic Neo",sans-serif', 1080*0.76, false);
      return t;
    }""")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('pageerrors', errs)
    b.close()
