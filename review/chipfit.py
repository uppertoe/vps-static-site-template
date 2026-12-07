"""chipfit.py ROOT PAGE[,PAGE] SHOTPREFIX: serve ROOT, and at 1440 and 390 px
check every visible access chip in the section menu (and home cards) sits
wholly inside its scroll container and its own text is not clipped."""
import sys, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright
root, pages, shot = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
H.log_message = lambda *a: None
srv = socketserver.TCPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
JS = """() => { const out=[]; for (const c of document.querySelectorAll('.hb-chip')) {
  const r=c.getBoundingClientRect(); if (!r.width || getComputedStyle(c).visibility==='hidden') continue;
  let p=c.parentElement, clip=null; while (p && p!==document.body){ const s=getComputedStyle(p);
    if (s.overflowX!=='visible' || s.overflow!=='visible'){ clip=p; break;} p=p.parentElement; }
  const vw=document.documentElement.clientWidth; const cr=clip?clip.getBoundingClientRect():{left:0,right:vw};
  out.push({text:c.textContent.trim(), where:(c.closest('nav,ul,section')||{}).className||'',
   left:Math.round(r.left), right:Math.round(r.right), cl:Math.round(cr.left), cr:Math.round(cr.right),
   selfclip:c.scrollWidth>c.clientWidth, contscroll: clip? clip.scrollWidth>clip.clientWidth : false, vw});}
  return {chips: out, pagescroll: document.documentElement.scrollWidth > document.documentElement.clientWidth}; }"""
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (1440, 390):
        pg = b.new_page(viewport={"width": w, "height": 900})
        for path in pages:
            pg.goto(f"http://127.0.0.1:{port}/{path}")
            if w < 900 and pg.locator(".hb-menu-button").is_visible():
                pg.click(".hb-menu-button"); pg.wait_for_timeout(300)
            res = pg.evaluate(JS)
            pg.screenshot(path=f"{shot}-{w}-{path.strip('/').replace('/','_') or 'home'}.png", full_page=False)
            seen = {}
            for c in res["chips"]:
                fit = c["left"] >= c["cl"] - 1 and c["right"] <= c["cr"] + 1 and not c["selfclip"] and not c["contscroll"]
                seen.setdefault((c["text"], fit), 0); seen[(c["text"], fit)] += 1
                if not fit: bad += 1; print("  NOT FIT", w, path, c)
            print(f"{w}px /{path}: " + "; ".join(f"{t!r} x{n} {'fits' if f else 'CUT'}" for (t, f), n in seen.items()) + ("  PAGE SCROLLS SIDEWAYS" if res["pagescroll"] else ""))
            bad += res["pagescroll"]
        pg.close()
    b.close()
print("RESULT", "all chips fit" if not bad else f"{bad} problems")
