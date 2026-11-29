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
    def search(**kw):return json.loads(get('/work/tag-search?'+urllib.parse.urlencode(kw)))
    assert search(subject='facility_scope')['total']==184
    assert search(owner='private_controlled')['total']==12
    assert search(channel='yes')['total']==52
    assert search(product='金属盐制备/共沉淀')['total']==29
    assert search(data_depth='cost')['total']==28
    r=search(subject='facility_scope',channel='yes',owner='private_controlled',tag='盐种 / 硝酸钠')
    assert all(x['subject_scope']=='facility_scope' and x['usable_channels']>0 and 'private_controlled' in x['ownership'] for x in r['items'])
    import csv,io
    query=urllib.parse.urlencode({'subject':'facility_scope','channel':'yes','basis':'inferred'})
    result=json.loads(get('/work/tag-search?'+query))
    exported=list(csv.DictReader(io.StringIO(get('/work/tag-export?'+query).decode('utf-8-sig'))))
    assert {x['site_id'] for x in result['items']}=={x['site_id'] for x in exported}
    assert search(sort='water')['items'][0]['water_count']==max(x['water_count'] for x in search()['items'])
    from projects import set_relationship
    from workspace import open_workspace
    from app import connect
    with closing(open_workspace(m.private)) as w,closing(connect(m.db)) as c:
        set_relationship(w,c,{'site_id':'CN0015','relationship':'已服务客户','notes':'SYNTHETIC'})
    assert search(relationship='已服务客户')['total']==1
    assert search(relationship='unserved')['total']==374
    print('B0017 enterprise filters PASS; combined',r['total'])
    b=get('/mobile/backup');assert b.startswith(b'SQLite format 3');(p/'restore.sqlite').write_bytes(b);m.restore(str(p/'restore.sqlite'))
    m.server.shutdown();m.server.server_close()
print('Android offline backend PASS: 121 tables/views, private workspace, salt filter, backup/restore')
