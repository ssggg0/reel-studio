"""장애 대체 경로 검수: 검색 한도(403 quota) · 오프라인 · 키 없음일 때도 멈추지 않는지"""
import functools, json, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', 8771), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page()
    errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
    p.goto('http://127.0.0.1:8771/', wait_until='load')
    p.wait_for_timeout(1500)
    out = p.evaluate(r"""async()=>{
      const res = {};
      const orig = window.fetch;
      /* ① 검색 한도 소진 + 공개 트렌드도 막힌 상황 */
      window.fetch = (u, o) => {
        const s = String(u);
        if (s.includes('googleapis.com/youtube')) {
          if (s.includes('/search')) return Promise.resolve(new Response(JSON.stringify({error:{errors:[{reason:'quotaExceeded'}],message:'quota'}}), {status:403}));
          if (s.includes('/videos')) return Promise.resolve(new Response(JSON.stringify({error:{errors:[{reason:'quotaExceeded'}]}}), {status:403}));
          return Promise.resolve(new Response(JSON.stringify({items:[]}), {status:200}));
        }
        if (s.includes('piped')) return Promise.reject(new Error('offline'));
        return orig(u, o);
      };
      const t0 = performance.now();
      const list = await RS.tube.search({q:'고양이', region:'', lang:'', foreign:false, dur:'short', minViews:'100000', sort:'breakout', raw:'고양이'});
      res.quota = {n: list.length, mode: RS.tube.lastMode, ms: Math.round(performance.now()-t0), source: RS.tube.lastSource};
      /* ② 검색은 되고 인기 차트만 실패할 때 */
      window.fetch = (u, o) => {
        const s = String(u);
        if (s.includes('googleapis') && s.includes('chart=mostPopular')) return Promise.reject(new Error('net'));
        if (s.includes('piped')) return Promise.reject(new Error('offline'));
        return orig(u, o);
      };
      RS.tube.sess = null;
      const t1 = performance.now();
      const l2 = await RS.tube.search({q:'강아지', region:'', lang:'', foreign:false, dur:'short', minViews:'100000', sort:'breakout', raw:'강아지'});
      res.partial = {n: l2.length, mode: RS.tube.lastMode, ms: Math.round(performance.now()-t1)};
      window.fetch = orig;
      return res;
    }""")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print('errors', errs[:5])
    b.close()
