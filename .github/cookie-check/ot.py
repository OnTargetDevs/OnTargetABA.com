import sys
from playwright.sync_api import sync_playwright

ADS = ('gclid', 'campaignid', 'utm_source')
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, base in (('RED ', sys.argv[1]), ('NEW ', sys.argv[2])):
        for click in (1, 0):
            c = b.new_context(viewport={'width': 390, 'height': 780})
            g = c.new_page()
            er = []
            g.on('pageerror', lambda e: er.append(str(e)[:80]))
            ot = lambda: sorted(k['name'] for k in c.cookies() if k['name'].startswith('ot_'))
            ss = lambda: g.evaluate("Object.keys(sessionStorage).filter(k=>k.startsWith('ot_'))")
            form = lambda: g.evaluate("[...document.querySelectorAll('iframe')].map(f=>f.src).filter(s=>s.includes('jotform')).map(s=>[...new URL(s).searchParams.keys()])")
            g.goto(base + '/?gclid=TESTONE&campaignid=1&utm_source=google', wait_until='load', timeout=45000)
            g.wait_for_timeout(800)
            print('RES', name, 'before answer', ot())
            g.locator('.ota-cookie button').nth(click).click()
            g.wait_for_timeout(800)
            print('RES', name, 'after', ('Accept', 'No thanks')[click], ot(), ss())
            g.goto(base + '/contact?gclid=TESTTWO&campaignid=2&utm_source=google', wait_until='load', timeout=45000)
            g.mouse.wheel(0, 600)
            g.wait_for_timeout(5000)
            print('RES', name, 'next page with ad link', ot(), ss(), 'form gets', form(), er)
            c.close()
    b.close()
