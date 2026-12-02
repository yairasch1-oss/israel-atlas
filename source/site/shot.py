import asyncio,sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':1400,'height':900},device_scale_factor=1)
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.route('**/*',lambda r: r.abort() if not r.request.url.startswith('file:') else r.continue_())
        await pg.goto('file:///home/claude/site/index.html'); await pg.wait_for_timeout(600)
        await pg.screenshot(path='s1.png')
        for js,name in [(a,b) for a,b in zip(sys.argv[1::2],sys.argv[2::2])]:
            await pg.evaluate(js); await pg.wait_for_timeout(400); await pg.screenshot(path=name)
        print('errors:',errs)
        await b.close()
asyncio.run(main())
