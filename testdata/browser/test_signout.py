import sys, time, urllib.request
from playwright.sync_api import sync_playwright
BASE = sys.argv[1]; HOST = '127.0.0.1'
def mode(k, v): urllib.request.urlopen(f"{BASE}/__mode/{k}/{v}")
ok = []
def check(n, c): ok.append(c); print(("PASS " if c else "FAIL ") + n)
recent = "JSON.parse(localStorage.getItem('hb-recent')||'[]').map(r=>r.path)"
saved = "caches.open('hb-pages').then(c=>c.keys()).then(k=>k.map(r=>new URL(r.url).pathname))"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome"); ctx = b.new_context(); pg = ctx.new_page()
    mode('reader', 'person'); mode('redirect', 'false')
    pg.goto(BASE + '/'); pg.wait_for_function("navigator.serviceWorker.ready.then(()=>true)"); pg.reload()
    pg.wait_for_function("!!navigator.serviceWorker.controller", timeout=10000)
    page = sys.argv[2]
    pg.goto(BASE + page); pg.wait_for_timeout(800)
    check('person visit recorded', page in pg.evaluate(recent))
    check('person visit saved', page in pg.evaluate(saved))
    t = int(time.time())
    ctx.add_cookies([{'name': 'vps_signed_out', 'value': str(t), 'domain': HOST, 'path': '/'}])
    pg.goto(BASE + '/'); pg.wait_for_timeout(800)
    check('sign-out clears recently viewed', pg.evaluate(recent) == [])
    check('sign-out deletes saved staff page', page not in pg.evaluate(saved))
    check('forgot-at remembered', pg.evaluate("localStorage.getItem('hb-forgot-at')") == str(t))
    pg.goto(BASE + page); pg.wait_for_timeout(800)
    check('after signing back in, visit recorded again (cookie still present)', page in pg.evaluate(recent))
    check('after signing back in, page saved again', page in pg.evaluate(saved))
    pg.goto(BASE + '/'); pg.wait_for_timeout(500)
    check('same cookie does not clear twice', page in pg.evaluate(recent))
    ctx.add_cookies([{'name': 'vps_signed_out', 'value': str(t + 5), 'domain': HOST, 'path': '/'}])
    pg.goto(BASE + '/'); pg.wait_for_timeout(800)
    check('a newer ending clears again', pg.evaluate(recent) == [])
    # A planted older copy with a longer path is listed first; the latest still wins.
    pg.goto(BASE + page); pg.wait_for_timeout(600)
    ctx.add_cookies([{'name': 'vps_signed_out', 'value': str(t - 100), 'domain': HOST, 'path': '/staff/'},
                     {'name': 'vps_signed_out', 'value': str(t + 50), 'domain': HOST, 'path': '/'}])
    pg.goto(BASE + page); pg.wait_for_timeout(800)
    check('latest mark wins over a planted older one', pg.evaluate("localStorage.getItem('hb-forgot-at')") == str(t + 50))
    # An unfilled placeholder from an older gateway counts as no header: nothing saved or recorded.
    ctx.clear_cookies(); pg.evaluate("localStorage.clear()")
    pg.evaluate("caches.delete('hb-pages')")
    mode('reader', '{http.reverse_proxy.header.Remote-Reader}')
    pg.goto(BASE + page); pg.wait_for_timeout(800)
    check('placeholder reader: page not saved', page not in pg.evaluate(saved))
    check('placeholder reader: not recorded', pg.evaluate(recent) == [])
    mode('reader', 'person')
    b.close()
print(f"{sum(ok)}/{len(ok)} passed")
