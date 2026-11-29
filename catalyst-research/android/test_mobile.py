import sys,tempfile,shutil,json,urllib.request,urllib.parse
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'app/src/main/python'))
import mobile_server as m
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);shutil.copy2(root/'app/src/main/assets/catalyst.sqlite',p/'catalyst-117.sqlite');shutil.copy2(root/'app/src/main/assets/workbench.html',p/'workbench.html')
    port=m.start(tmp,'SYNTHETIC_SESSION');base=f'http://127.0.0.1:{port}'
    def get(path):
        return urllib.request.urlopen(urllib.request.Request(base+path,headers={'Cookie':'water_session=SYNTHETIC_SESSION'}),timeout=60).read()
    assert b'mobileMarket' in get('/')
    assert json.loads(get('/work/overview'))['subjects']==375
    tables=json.loads(get('/mobile/catalog'));assert len(tables)==121
    for n in ('sites','water_metrics','market_tag_assignments','v_market_subject_tags'):
        r=json.loads(get('/mobile/table?'+urllib.parse.urlencode({'name':n,'limit':2})));assert r['total']>0 and len(r['items'])==2
    assert json.loads(get('/mobile/table?name=water_metrics&id=CN0082'))['total']>0
    assert json.loads(get('/work/tag-search?'+urllib.parse.urlencode({'tag':'盐种 / 硝酸钠','basis':'supported'})))['total']==4
    b=get('/mobile/backup');assert b.startswith(b'SQLite format 3');(p/'restore.sqlite').write_bytes(b);m.restore(str(p/'restore.sqlite'))
    m.server.shutdown();m.server.server_close()
print('Android offline backend PASS: 121 tables/views, private workspace, salt filter, backup/restore')
