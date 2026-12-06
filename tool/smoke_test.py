"""Offline smoke test: loads the app page in Chromium with ALL non-local network blocked,
then runs the bundled AI engine on a test image. Fails the build if anything is missing."""
import asyncio, subprocess, sys, time

PORT = 8765
JS = """
async () => {
  const m = await import('./vendor/bgremover.bundle.mjs');
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const x = c.getContext('2d'); x.fillStyle = '#d0d8e0'; x.fillRect(0,0,256,256);
  x.fillStyle = '#b5651d'; x.beginPath(); x.arc(128,128,70,0,6.3); x.fill();
  const blob = await new Promise(r => c.toBlob(r, 'image/png'));
  const out = await m.removeBackground(blob, { model: 'isnet_fp16',
      publicPath: new URL('./data/', location.href).href, output: { format: 'image/png' } });
  const bmp = await createImageBitmap(out);
  return { w: bmp.width, h: bmp.height, bytes: out.size, isolated: self.crossOriginIsolated };
}
"""

async def main():
    from playwright.async_api import async_playwright
    srv = subprocess.Popen([sys.executable, 'tool/serve.py', str(PORT)])
    time.sleep(1.5)
    blocked, ok = [], False
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])
            page = await (await browser.new_context()).new_page()
            async def handler(route):
                u = route.request.url
                if u.startswith(f'http://127.0.0.1:{PORT}/'):
                    await route.continue_()
                else:
                    blocked.append(u); await route.abort()
            await page.route('**/*', handler)
            page.on('console', lambda m: print('console:', m.text))
            page.on('pageerror', lambda e: print('pageerror:', e))
            await page.goto(f'http://127.0.0.1:{PORT}/index.html')
            await page.wait_for_function('window.__bgReady===true', timeout=30000)
            print('page loaded')
            res = await asyncio.wait_for(page.evaluate(JS), timeout=900)
            print('engine result:', res)
            ok = res['w'] == 256 and res['h'] == 256 and res['bytes'] > 0
            await browser.close()
    finally:
        srv.terminate()
    if blocked:
        print('FAIL: the app tried to reach the internet:'); [print('  ', u) for u in blocked]
        ok = False
    print('SMOKE TEST', 'PASSED' if ok else 'FAILED')
    sys.exit(0 if ok else 1)

asyncio.run(main())
