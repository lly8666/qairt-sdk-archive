import sys,tempfile
from pathlib import Path
from app import connect
from workspace import open_workspace
from development import salt_leads,review_cards,handoff,export_reviews
from projects import set_relationship
with connect(sys.argv[1]) as c:
    a=salt_leads(c,['硝酸钠'])
    assert {'W0224','W0227','W0228'} <= {r['water_id'] for r in a}
    assert next(r for r in a if r['water_id']=='W018-006')['salt_scope']=='downstream_or_facility'
    for sid in ('CN0082','CN0232','CN0037'):
        assert c.execute("SELECT count(*) FROM v_market_ownership_review WHERE site_id=? AND link_role='legal_subject' AND ownership_class='private_controlled'",(sid,)).fetchone()[0]>=1
    assert c.execute("SELECT count(*) FROM market_procurement_observations WHERE site_id='CN0261' AND procurement_stage='unknown'").fetchone()[0]==2
    assert c.execute("SELECT count(*) FROM v_market_salt_load_references").fetchone()[0]==3
    assert abs(c.execute("SELECT kg_per_reported_tonne FROM v_market_salt_load_references WHERE water_id='W0227'").fetchone()[0]-2572/21556.1789*1000)<1e-6
    assert len(review_cards(c))==4 and 'source_url' in export_reviews(c)
    with tempfile.TemporaryDirectory() as tmp:
        with open_workspace(Path(tmp)/'work.sqlite') as w:
            set_relationship(w,c,{'site_id':'CN0232','relationship':'已服务客户','notes':'SYNTHETIC'})
            assert next(r for r in review_cards(c,w) if r['site_id']=='CN0232')['route']=='served'
            handoff(w,c,{'review_id':'DR114-04','owner':'SYNTHETIC','next_date':'2027-01-04'})
            assert w.execute("SELECT count(*) FROM followups WHERE site_id='CN0261' AND notes LIKE '%W030-04%'").fetchone()[0]==1
    print('B0011 nitrate records',len(a),'subjects',len({r['site_id'] for r in a}))
print('B0011 development review PASS')
