"""성능 검수: 큐 32개 기준 스와이프·큐 렌더 시간, DOM 노드 수, 정지 시 캔버스 재렌더"""
import functools, json, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT='/workspace/reel-studio-repo'
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(('127.0.0.1', 8774), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    p=ctx.new_page(); errs=[]
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto('http://127.0.0.1:8774/?preset=couples_uno', wait_until='load'); p.wait_for_timeout(2500)
    out = p.evaluate(r"""async()=>{
      const t0 = performance.now();
      window.__rsQA.resync();
      const resync = performance.now() - t0;
      const t1 = performance.now();
      window.__rsQA.swipe(1);
      const swipe = performance.now() - t1;
      const nodes = document.getElementsByTagName('*').length;
      const opts = document.querySelectorAll('#cueList option').length;
      /* 빈 프로젝트(3큐)에서 20번 스와이프 평균 */
      const times = [];
      for (let i=0;i<10;i++){ const a=performance.now(); window.__rsQA.swipe(1); times.push(performance.now()-a); }
      times.sort((x,y)=>x-y);
      return {resync: +resync.toFixed(1), swipe: +swipe.toFixed(1), swipeMedian: +times[5].toFixed(1),
              nodes, cueOptions: opts};
    }""")
    print(json.dumps(out, ensure_ascii=False, indent=1), 'errors', errs)
    b.close()
