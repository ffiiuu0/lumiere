from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="msedge",headless=True)
    p=browser.new_page(base_url="http://127.0.0.1:8000")
    p.set_default_timeout(4000)
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.on("console",lambda e: errors.append(e.text) if e.type=="error" else None)
    for w in [1440,834,390]:
        p.set_viewport_size({"width":w,"height":960})
        for url in ["/","/painting/1/","/collection/era/","/collection/style/","/collection/artist/","/collection/search/","/journal/","/signup/","/feedback/","/login/"]:
            assert p.goto(url).ok,url
            p.evaluate("document.fonts.ready")
            if url.startswith("/collection/"):
                search=p.locator('.filters input')
                for action in ('idle','hover','focus'):
                    if action=='hover': search.hover()
                    if action=='focus': search.focus()
                    assert search.evaluate("""el=>{
                        const s=getComputedStyle(el);
                        return s.borderBottomWidth==='0px' && s.outlineWidth==='1px' &&
                            s.outlineColor!==s.color && s.outlineColor!=='rgb(0, 0, 0)';
                    }""")
                assert p.evaluate("""Array.from(document.querySelectorAll('.filters select,.row')).every(el=>{
                    const s=getComputedStyle(el);
                    const divider=location.pathname==='/collection/era/' && el.matches('.row + .row');
                    if(el.matches('select')) return s.outlineWidth==='1px' && s.outlineStyle==='solid' && s.borderWidth==='0px';
                    return s.borderTopWidth===(divider?'1px':'0px') && s.borderBottomWidth==='0px';
                })""")
            if url == "/signup/":
                fields=p.locator('.split input:not([type=hidden])')
                assert fields.count()==4
                assert fields.evaluate_all("""inputs=>inputs.every(el=>{
                    const s=getComputedStyle(el);
                    return s.borderBottomWidth==='0px' && s.outlineWidth==='1px' &&
                        s.outlineStyle==='solid';
                })""")
            if url == "/login/":
                assert "LUMIÈRE" in p.title()
                for field in ("#id_username","#id_password"):
                    assert p.locator(field).evaluate("""el => {
                        const style=getComputedStyle(el);
                        return style.outlineWidth==='1px' && style.borderBottomWidth==='0px';
                    }""")
                    p.hover(field)
                    p.focus(field)
                    assert p.locator(field).evaluate("""el => {
                        const style=getComputedStyle(el);
                        return style.outlineWidth==='1px' &&
                          el.getBoundingClientRect().top-el.labels[0].getBoundingClientRect().bottom>=8;
                    }""")
                if w>1000:
                    assert p.locator(".split img").evaluate("""img =>
                        img.getBoundingClientRect().right < innerWidth &&
                        img.getBoundingClientRect().bottom <= document.querySelector('footer').getBoundingClientRect().top &&
                        getComputedStyle(img).objectFit==='contain'""")
                p.screenshot(path=f"data/login{w}.png")
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"),(url,w)
            p.evaluate("Promise.all(Array.from(document.images, i=>{i.loading='eager';return i.decode()}))")
            assert not p.locator(".mount, .rim-light").count()
            assert p.evaluate("""Array.from(document.images).every(img=>{
                const style=getComputedStyle(img);
                return style.borderWidth==="0px" && style.boxShadow==="none";
            })"""),url
            if url == "/journal/":
                assert p.locator(".inside .canvas img").first.evaluate("""img => {
                    const box=img.getBoundingClientRect();
                    const edge=2*parseFloat(getComputedStyle(img).borderLeftWidth);
                    return document.documentElement.scrollHeight===innerHeight && Math.abs(box.width-img.width-edge)<2 &&
                        Math.abs(box.height-img.height-edge)<2 &&
                        Math.abs(img.width/img.height-img.naturalWidth/img.naturalHeight)<.015;
                }"""), w
                p.screenshot(path=f"data/journal{w}.png")
            if url=="/":
                p.evaluate("Promise.all(document.getAnimations().map(a=>a.finished))")
                p.screenshot(path=f"data/home{w}.png")
                im=Image.open(f"data/home{w}.png")
                im.thumbnail((680,500))
                im.save(f"data/preview{w}.png")
                if w<1000:
                    p.focus("#toggle")
                    p.keyboard.press("Enter")
                    assert p.locator("nav").is_visible()
                    p.keyboard.press("Escape")
                p.focus('[data-step="1"]')
                p.keyboard.press("Enter")
                assert p.locator('#position').inner_text() == '02'
                assert p.locator('.hero h1').evaluate("heading => heading.closest('a') === null")
                assert p.locator('.enter a').get_attribute('href') == '/painting/2/'
                p.keyboard.press("ArrowLeft")
                assert p.locator('#position').inner_text() == '01'
                p.focus(".enter a")
                p.keyboard.press("Enter")
                p.wait_for_url("**/painting/1/")
                p.locator("[data-zoom]").first.click()
                assert p.locator("dialog").is_visible()
                p.keyboard.press("ArrowRight")
                p.wait_for_url("**/painting/2/#view")
                assert p.locator("dialog").is_visible()
                p.keyboard.press("Escape")
                assert not p.locator("dialog").is_visible()
                p.keyboard.press("ArrowLeft")
                p.wait_for_url("**/painting/1/")
        print(w,"OK")
    for w,h in [(1366,768),(834,960),(390,844),(320,568),(740,360)]:
        p.set_viewport_size(dict(width=w,height=h))
        for i in range(1,13):
            p.goto(f"/painting/{i}/")
            p.evaluate("document.fonts.ready")
            p.evaluate("Promise.all(document.getAnimations().map(a=>a.finished))")
            assert p.locator(".hall img").evaluate("""img => {
                const s=getComputedStyle(img);
                const edge=2*(parseFloat(s.borderLeftWidth)+parseFloat(s.paddingLeft));
                return edge===0 && Math.abs((img.offsetWidth-edge)/(img.offsetHeight-edge)-img.naturalWidth/img.naturalHeight)<0.025;
            }"""),(w,h,i)
            if (w,i) in [(1366,1),(390,5)]:
                p.screenshot(path=f"data/frame{w}.png")
            assert p.evaluate("""() => document.documentElement.scrollHeight === innerHeight &&
                [...document.querySelectorAll('.hall a,.hall button,.hall img,.story')].every(el=>{
                  const r=el.getBoundingClientRect();
                  return r.top>=0 && r.bottom<=innerHeight+1 && r.left>=0 && r.right<=innerWidth+1 && r.height>12;
                })"""),(w,h,i)
        print("Gallery OK",w,h)
    p.emulate_media(reduced_motion="reduce")
    p.goto("/")
    p.locator('[data-step="-1"]').click()
    assert p.locator('#position').inner_text() == '03'
    assert p.evaluate('document.getAnimations().length') == 0
    p.goto("/collection/style/")
    p.select_option("[name=style]",label="Романтизм")
    p.wait_for_url("**/?**")
    assert p.locator(".row").count()==5
    print(errors)
    assert not errors
    browser.close()


