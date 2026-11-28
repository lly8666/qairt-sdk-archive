import sys,tempfile
from pathlib import Path
from app import connect
from workspace import open_workspace
from projects import set_relationship
from market_pools import market_pools,pool_csv,pool_handoff
with connect(sys.argv[1]) as c:
    p=market_pools(c)
    assert set(p['pools'])=={'replication','substitution','research'}
    for k,v in p['pools'].items():
        assert v['subjects']>0 and v['records']==sum(x['records'] for x in v['customers'])
        assert len({x['site_id'] for x in v['customers']})==v['subjects']
        assert len({(r['site_id'],r['water_id']) for x in v['customers'] for r in x['examples']})==v['records']
        assert 'source_url' in pool_csv(p,k)
        print('B0012',k,v['subjects'],v['records'])
    assert any(x['site_id']=='CN0037' for x in p['pools']['replication']['customers'])
    assert not any('private_constraint_failure' in x['statuses'] for x in p['pools']['research']['customers'])
    with tempfile.TemporaryDirectory() as tmp:
        with open_workspace(Path(tmp)/'work.sqlite') as w:
            set_relationship(w,c,{'site_id':'CN0037','relationship':'已服务客户','notes':'SYNTHETIC'})
            q=market_pools(c,w)
            r=next(x for x in q['pools']['replication']['customers'] if x['site_id']=='CN0037')
            assert r['route']=='served'
            pool_handoff(w,c,{'category':'replication','site_id':'CN0037','water_id':r['examples'][0]['water_id'],'owner':'SYNTHETIC'})
            assert w.execute('SELECT count(*) FROM followups').fetchone()[0]==1
print('B0012 three pools PASS')
