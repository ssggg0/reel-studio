"""QA (2026-11-30): 대사 새로 뽑기(로컬 MP4)·재생/일시정지·하단 시크바·편집테마↔화면필터 분리.
usage: python3 dev/qa_v3.py <base-url> <tag>
"""
import functools, json, os, sys, threading
import re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright


class RangeHandler(SimpleHTTPRequestHandler):
    """mp4 탐색(seek)을 QA에서도 실제처럼 — GitHub Pages처럼 Range 요청을 지원합니다."""
    def send_head(self):
        rng = self.headers.get('Range')
        if not rng:
            self.send_header_extra = None
            return super().send_head()
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        m = re.match(r'bytes=(\d*)-(\d*)', rng)
        start = int(m.group(1) or 0)
        end = int(m.group(2)) if m.group(2) else size - 1
        end = min(end, size - 1)
        length = end - start + 1
        f = open(path, 'rb')
        f.seek(start)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        self.send_header('Content-Length', str(length))
        self.end_headers()
        self._range_left = length
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, '_range_left', None)
        if left is None:
            return super().copyfile(source, outputfile)
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk:
                break
            outputfile.write(chunk)
            left -= len(chunk)

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8777'
TAG = sys.argv[2] if len(sys.argv) > 2 else 'local'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if '127.0.0.1' in BASE:
    port = int(BASE.rsplit(':', 1)[1].strip('/'))
    srv = ThreadingHTTPServer(('127.0.0.1', port), functools.partial(RangeHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
OUT = '/workspace/downloads/reel_studio_qa'
os.makedirs(OUT, exist_ok=True)

KEY = os.environ.get('GEMINI_KEY', '')  # 실행: GEMINI_KEY=... python3 dev/qa_v3.py
INIT = """window.__errs=[];
window.addEventListener('error',function(e){try{window.__errs.push(String(e.message||e.type)+' @'+(e.filename||'').slice(-40)+':'+(e.lineno||''))}catch(_){}},true);
window.addEventListener('unhandledrejection',function(e){try{window.__errs.push('rejection: '+String(e.reason&&e.reason.message||e.reason))}catch(_){}});"""

res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    p = ctx.new_page()
    errs = []
    p.add_init_script(INIT)
    p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    p.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
    p.add_init_script("""localStorage.setItem('reelstudio.settings.v1', JSON.stringify({gemini:'%s'}));
      localStorage.removeItem('reelstudio.project.v1');""" % KEY)

    p.goto(BASE + '/?preset=couples_uno', wait_until='load')
    p.wait_for_timeout(1500)
    for _ in range(40):
        st = p.evaluate("""()=>{const v=document.getElementById('stageVideo');return {dur:(v&&v.duration)||0,tab:RS.state.ui.tab,cues:RS.state.project.cues.length}}""")
        if st['dur'] and st['tab'] == 'script':
            break
        p.wait_for_timeout(250)
    res['boot'] = st
    res['filter'] = p.evaluate("()=>RS.state.project.filter")
    res['playBtn'] = p.evaluate("()=>{const b=document.getElementById('stagePlay');return {hidden:b.hidden,text:b.textContent,cls:b.className}}")
    res['scrubBox'] = p.evaluate("()=>{const s=document.getElementById('stageScrub');const r=s.getBoundingClientRect();return {hidden:s.hidden,x:r.x,y:r.y,w:r.width,h:r.height}}")
    res['filterChips'] = p.evaluate("()=>[...document.querySelectorAll('#filterRail .fc')].map(b=>b.textContent+(b.classList.contains('on')?'*':''))")
    p.screenshot(path=f'{OUT}/{TAG}_01_stage.png')

    # 1) 재생/일시정지 버튼
    p.click('#stagePlay')
    p.wait_for_timeout(400)
    a = p.evaluate("()=>({paused:document.getElementById('stageVideo').paused, txt:document.getElementById('stagePlay').textContent})")
    p.click('#stagePlay')
    p.wait_for_timeout(600)
    c = p.evaluate("()=>({paused:document.getElementById('stageVideo').paused, txt:document.getElementById('stagePlay').textContent})")
    res['playToggle'] = {'afterPauseClick': a, 'afterPlayClick': c}

    # 2) 영상 탭 = 재생/정지
    box = p.evaluate("()=>{const r=document.getElementById('stageMedia').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}}")
    p.mouse.click(box['x'] + box['w'] / 2, box['y'] + box['h'] * 0.3)
    p.wait_for_timeout(500)
    res['tapToggle'] = p.evaluate("()=>({paused:document.getElementById('stageVideo').paused})")

    # 3) 하단 얇은 시크바 드래그 (pointer)
    p.evaluate("()=>{const v=document.getElementById('stageVideo');v.pause();v.currentTime=0;}")
    p.wait_for_timeout(200)
    sb = res['scrubBox']
    y = sb['y'] + sb['h'] - 6
    p.mouse.move(sb['x'] + 6, y)
    p.mouse.down()
    for k in range(1, 9):
        p.mouse.move(sb['x'] + 6 + (sb['w'] - 12) * k / 8, y, steps=2)
        p.wait_for_timeout(40)
    p.mouse.up()
    p.wait_for_timeout(300)
    res['scrubDrag'] = p.evaluate("""()=>{const v=document.getElementById('stageVideo');
        return {t:+v.currentTime.toFixed(2), dur:+(v.duration||0).toFixed(2), fill:document.getElementById('ssFill').style.width,
                capT:+RS.state.project.cues.length, cueText:(document.querySelector('#ovSub .ovs-line,#ovSub span')||{}).textContent||''}}""")
    res['overlayCueAtSeek'] = p.evaluate("""()=>{const p=RS.state.project;const t=document.getElementById('stageVideo').currentTime;
        const c=p.cues.find(c=>t>=c.start&&t<c.end);return c?{n:p.cues.indexOf(c)+1,text:c.text,start:c.start}:null}""")
    p.screenshot(path=f'{OUT}/{TAG}_02_scrub.png')

    # 4) 화면 필터 분리 — 편집 테마 변경 시 색감이 따라 바뀌지 않아야 함
    res['beforeTheme'] = p.evaluate("""()=>({filter:RS.state.project.filter,grade:RS.state.project.grade,
        css:document.getElementById('stageVideo').style.filter,
        sub:JSON.stringify(RS.state.project.sub).slice(0,60),presetId:RS.state.project.presetId})""")
    p.click('#styNext')
    p.wait_for_timeout(400)
    res['afterTheme'] = p.evaluate("""()=>({filter:RS.state.project.filter,grade:RS.state.project.grade,
        css:document.getElementById('stageVideo').style.filter,presetId:RS.state.project.presetId,
        sub:JSON.stringify(RS.state.project.sub).slice(0,60)})""")
    # 필터 칩
    p.evaluate("""()=>{const b=[...document.querySelectorAll('#filterRail .fc')].find(x=>x.dataset.f==='cine');b&&b.click();}""")
    p.wait_for_timeout(300)
    res['afterFilter'] = p.evaluate("""()=>({filter:RS.state.project.filter,css:document.getElementById('stageVideo').style.filter,
        on:[...document.querySelectorAll('#filterRail .fc.on')].map(b=>b.textContent)})""")
    p.screenshot(path=f'{OUT}/{TAG}_03_filter.png')
    p.evaluate("""()=>{const b=[...document.querySelectorAll('#filterRail .fc')].find(x=>x.dataset.f==='none');b&&b.click();}""")

    # 5) 실제 Gemini 키로 대사 새로 뽑기 (로컬 MP4 → File API 업로드)
    p.evaluate("""()=>{window.__toasts=[];new MutationObserver(()=>{document.querySelectorAll('.toast').forEach(t=>{if(!t.__seen){t.__seen=1;window.__toasts.push((t.className||'')+' | '+t.textContent);}})}).observe(document.body,{childList:true,subtree:true});}""")
    t0 = p.evaluate("()=>performance.now()")
    p.click('#regenScript')
    done = False
    for _ in range(120):
        p.wait_for_timeout(2000)
        s = p.evaluate("""()=>({status:document.getElementById('scriptStatus').innerText,
            btn:document.getElementById('regenScript').innerText, toasts:window.__toasts||[]})""")
        if '다시 듣는 중' not in s['btn']:
            done = True
            break
    res['regen'] = p.evaluate("""()=>({status:document.getElementById('scriptStatus').innerText,
        btn:document.getElementById('regenScript').innerText, toasts:window.__toasts||[],
        cues:RS.state.project.cues.length, first:RS.state.project.cues.slice(0,3).map(c=>({t:c.text,s:c.start,e:c.end}))})""")
    res['regen']['waited'] = round((p.evaluate("()=>performance.now()") - t0) / 1000, 1)
    p.screenshot(path=f'{OUT}/{TAG}_04_regen.png')

    # 6) 4단계 플레이어
    p.locator('.tb-item[data-tab="preview"]').first.click()
    p.wait_for_timeout(800)
    res['step4'] = p.evaluate("""()=>({play:document.getElementById('pPlay').innerText,
        scrubH:document.getElementById('pScrub').getBoundingClientRect().height})""")
    p.click('#pPlay')
    p.wait_for_timeout(700)
    res['step4']['afterPlay'] = p.evaluate("""()=>({play:document.getElementById('pPlay').innerText,
        fill:document.getElementById('pFill').style.width})""")
    p.click('#pPlay')
    p.wait_for_timeout(200)
    p.screenshot(path=f'{OUT}/{TAG}_05_step4.png')

    res['errors'] = [e for e in errs if 'error' in e.lower()][:12]
    res['pageErrs'] = p.evaluate("()=>window.__errs||[]")[:12]
    b.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
