"""Read-only full-catalog launch-path audit. Not complete gameplay or device QA."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from playwright.sync_api import sync_playwright

BASE='https://theplayingclub.com'
HOSTS={'theplayingclub.com','www.theplayingclub.com'}
EXPECTED=os.environ['EXPECTED']
DEVICE=os.environ['DEVICE']
SHARD=int(os.environ['SHARD'])
MOBILE=DEVICE=='mobile'
VIEW={'width':390,'height':844} if MOBILE else {'width':1280,'height':800'}
OUT=Path(os.getenv('TPC_AUDIT_OUTPUT','catalog-audit.json'))

def receipt(request):
    resp=request.get(BASE+'/release.json',timeout=20000,max_redirects=3,headers={'Cache-Control':'no-cache'})
    url=urlsplit(resp.url)
    assert resp.ok and url.scheme=='https' and url.hostname in HOSTS and url.path=='/release.json'
    r=resp.json()
    assert r['commit']==EXPECTED and r['sourceDirty'] is False,'production advanced or receipt mismatch; run against new main'
    assert len({g['id'] for g in r['games']})==r['catalogCount']==len(r['games'])
    return r,'https://'+url.hostname

results=[]
with sync_playwright() as pw:
    request=pw.request.new_context()
    r,origin=receipt(request)
    games=sorted(r['games'],key=lambda g:g['id'])[SHARD::2]
    with pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'),headless=True,
         args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl']) as browser:
        for g in games:
            item={'id':g['id'],'version':g.get('version'),'device':DEVICE,'commit':EXPECTED,
                  'coverage':'shell to iframe document; first render and visible controls only',
                  'errors':[],'warnings':[]}
            ctx=browser.new_context(viewport=VIEW,is_mobile=MOBILE,has_touch=MOBILE,
                                    service_workers='block',reduced_motion='reduce')
            page=ctx.new_page()
            failures=item['errors']
            def response(resp):
                u=urlsplit(resp.url)
                if resp.status>=400 and u.hostname in HOSTS and resp.request.resource_type in ('document','script','stylesheet','image','font','media'):
                    failures.append(f'HTTP {resp.status}: {u.path}')
            page.on('response',response)
            page.on('pageerror',lambda e: failures.append('Uncaught: '+str(e)[:500]))
            try:
                started=time.monotonic()
                res=page.goto(origin+'/game.html?'+urlencode({'id':g['id']}),wait_until='domcontentloaded',timeout=15000)
                assert res and res.ok,'catalog shell unavailable'
                page.wait_for_function("""expected=>{let f=document.querySelector('#gameFrame');
                  try{return !!f&&f.contentWindow.location.pathname==='/'+expected&&
                    !!f.contentDocument.body&&f.contentDocument.readyState==='complete'}catch{return false}}""",
                  arg=g['path'],timeout=15000)
                frame=page.locator('#gameFrame').element_handle().content_frame()
                assert frame
                frame.wait_for_function("""()=>{const b=document.body;return !!b&&
                    (b.innerText.trim().length>0||[...b.querySelectorAll('canvas')].some(c=>c.clientWidth>0&&c.clientHeight>0))}""",timeout=6000)
                page.wait_for_timeout(250)
                info=frame.evaluate("""()=>({title:document.title,
                  width:innerWidth,scrollWidth:document.documentElement.scrollWidth,
                  text:document.body.innerText.trim().slice(0,200),
                  visibleButtons:[...document.querySelectorAll('button')].filter(b=>!b.disabled&&b.getClientRects().length).map(b=>b.textContent.trim()).filter(Boolean).slice(0,8),
                  canvases:[...document.querySelectorAll('canvas')].filter(c=>c.clientWidth>0&&c.clientHeight>0).length})""")
                item.update(info)
                item['load_ms']=round((time.monotonic()-started)*1000)
                if info['scrollWidth']>info['width']+2:item['warnings'].append('horizontal overflow: investigate intended game viewport')
            except Exception as e:
                failures.append(str(e)[:750])
            finally:
                ctx.close()
            item['status']='needs-investigation' if item['errors'] or item['warnings'] else 'boot-smoke-passed'
            results.append(item)
            print('CATALOG_AUDIT',json.dumps(item,ensure_ascii=True),flush=True)
    # Do not mix evidence across deployments.
    receipt(request)
    request.dispose()
OUT.write_text(json.dumps({'commit':EXPECTED,'catalogCount':r['catalogCount'],'device':DEVICE,'shard':SHARD,'results':results},indent=2)+'\n')
print('AUDIT_SUMMARY',json.dumps({'device':DEVICE,'shard':SHARD,'reviewed':len(results),
 'bootPassed':sum(x['status']=='boot-smoke-passed' for x in results),
 'needsInvestigation':[x['id'] for x in results if x['status']!='boot-smoke-passed']}),flush=True)
# Findings are evidence, not automatically qualified bugs. Fail for boot errors; preserve all results.
if any(x['errors'] for x in results):sys.exit(1)
