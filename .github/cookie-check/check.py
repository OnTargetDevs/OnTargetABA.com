import re, sys
from playwright.sync_api import sync_playwright

B = sys.argv[1]
G = re.compile(r'google|doubleclick')


def step(name, fn):
    try:
        print(name, fn(), flush=True)
    except Exception as e:
        print(name, 'FAILED', str(e).splitlines()[0][:160])


with sync_playwright() as p:
    b = p.chromium.launch()

    def fresh(w):
        c = b.new_context(viewport={'width': w, 'height': 780})
        g = c.new_page()
        u, er = [], []
        g.on('request', lambda r: u.append(r.url) if G.search(r.url.split('?')[0]) and 'fonts' not in r.url else None)
        g.on('pageerror', lambda e: er.append(str(e)[:80]))
        return c, g, u, er

    ck = lambda c: [k['name'] for k in c.cookies()]
    go = lambda g, path: g.goto(B + path, wait_until='domcontentloaded', timeout=15000)
    c, g, u, er = fresh(390)
    go(g, '/')
    g.wait_for_timeout(6500)
    step('390 before click: google calls', lambda: (len(u), ck(c), g.locator('.ota-cookie').bounding_box(), 'bar', g.locator('[data-mobile-cta]').bounding_box(), 'sw', g.evaluate('document.documentElement.scrollWidth')))
    g.screenshot(path='ck_390.png')
    step('accept', lambda: g.locator('.ota-cookie button').first.click())
    g.wait_for_timeout(3000)
    step('after accept', lambda: (len(u), ck(c), 'box', g.locator('.ota-cookie').count()))
    n = len(u)
    go(g, '/contact')
    g.wait_for_timeout(6000)
    step('next page', lambda: ('box', g.locator('.ota-cookie').count(), 'new calls', sorted(set(x.split('/')[2] + '/' + x.split('/')[3].split('?')[0] for x in u[n:]))))
    go(g, '/cookie-consent')
    step('settings', lambda: (g.locator('[data-cookie-settings]').click(), g.locator('.ota-cookie button').nth(1).click()))
    g.wait_for_timeout(2500)
    n = len(u)
    step('after no', lambda: (ck(c), g.evaluate("localStorage.getItem('ota-cookies')")))
    go(g, '/contact')
    g.wait_for_timeout(6000)
    step('page after no', lambda: ('new calls', sorted(set(x.split('/')[2] + '/' + x.split('/')[3].split('?')[0] for x in u[n:])), ck(c), 'box', g.locator('.ota-cookie').count(), 'errors', er))
    c.close()
    c, g, u, er = fresh(1366)
    go(g, '/ar/')
    g.wait_for_timeout(1200)
    step('arabic', lambda: g.locator('.ota-cookie').inner_text()[:70])
    g.screenshot(path='ck_ar.png')
    go(g, '/')
    g.wait_for_timeout(1500)
    step('1366', lambda: (g.locator('.ota-cookie').bounding_box(), len(u), er))
    g.screenshot(path='ck_1366.png')
    b.close()
