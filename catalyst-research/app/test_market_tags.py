import sys,tempfile,json,threading,urllib.request,urllib.parse
from http.server import ThreadingHTTPServer
from workbench import make_handler
from pathlib import Path
from app import connect
from market_tags import search,evidence,export_csv
from workspace import open_workspace,save_capability
from projects import set_relationship
with connect(sys.argv[1]) as c:
    a=search(c)
    assert a['total']==375
    assert c.execute("SELECT count(DISTINCT site_id) FROM v_market_subject_tags WHERE tag_group='水样类型'").fetchone()[0]==375
    assert c.execute("SELECT count(*) FROM market_tag_assignments WHERE basis='工艺推测'").fetchone()[0]>0
    assert any(t['tag_name']=='硝酸钠' and t['basis']=='资料支持' for t in next(s for s in a['items'] if s['site_id']=='CN0082')['tags'])
    assert any(t['tag_name']=='高盐废水' and t['basis']=='工艺推测' for t in next(s for s in a['items'] if s['site_id']=='CN0029')['tags'])
    q=search(c,selected=['水样类型 / 高盐废水','推广方向 / 高盐膜浓缩'])
    assert q['total']>50
    assert all({'水样类型 / 高盐废水','推广方向 / 高盐膜浓缩'} <= {t['tag_group']+' / '+t['tag_name'] for t in s['tags']} for s in q['items'])
    assert search(c,basis='supported',selected=['水样类型 / 高盐废水'])['total']<search(c,selected=['水样类型 / 高盐废水'])['total']
    assert '水样类型' in export_csv(q) and evidence(c,'CN0082')
    with tempfile.TemporaryDirectory() as tmp:
        with open_workspace(Path(tmp)/'w.sqlite') as w:
            set_relationship(w,c,{'site_id':'CN0015','relationship':'已服务客户','notes':'SYNTHETIC'})
            v=save_capability(w,{'module':'SYNTHETIC','directions':['high_salt'],'constraints':[{'parameter':'TDS','unit':'g/L','max':100}]})
            p=search(c,w,selected=['版本匹配 / 本版本方向可推广调查'],version=v['id'])
            assert p['total']>50
            assert search(c,w,selected=['商务条件 / 已服务客户'])['total']==1
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(sys.argv[1]));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        base='http://127.0.0.1:'+str(server.server_port)
        query=urllib.parse.urlencode([('tag','水样类型 / 高盐废水'),('tag','推广方向 / 高盐膜浓缩'),('mode','all')])
        http_result=json.load(urllib.request.urlopen(base+'/work/tag-search?'+query,timeout=30))
        assert http_result['total']==q['total']
        assert '水样类型' in urllib.request.urlopen(base+'/work/tag-export?'+query,timeout=30).read().decode('utf-8-sig')
    finally:server.shutdown();server.server_close();thread.join()
    print('B0013 tags assignments',c.execute('SELECT count(*) FROM market_tag_assignments').fetchone()[0],'subject-tags',c.execute('SELECT count(*) FROM v_market_subject_tags').fetchone()[0],'labels',len(a['facets']))
    for f in a['facets']:
        if f['group']=='水样类型':print(f['name'],f['count'],f['supported'],f['inferred'])
print('B0013 multi-label market PASS')
