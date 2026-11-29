import sys
from app import connect
from market_tags import search,export_csv,evidence
with connect(sys.argv[1]) as c:
    a=search(c); assert a['total']==375
    for group in ('盐种','离子','离子组合'):
        print('B0015',group,c.execute('SELECT count(DISTINCT site_id),count(DISTINCT tag_name),count(*) FROM v_market_subject_tags WHERE tag_group=?',(group,)).fetchone()[:])
    k='盐种 / 硝酸钠'
    ids=lambda p:{x['site_id'] for x in p['items']}
    all_ids=ids(search(c,selected=[k])); inferred=ids(search(c,selected=[k],basis='inferred')); supported=ids(search(c,selected=[k],basis='supported'))
    assert all_ids==inferred|supported and len(inferred)>len(supported) and 'CN0082' in supported
    print('B0015 nitrate all/inferred/supported/both',len(all_ids),len(inferred),len(supported),len(inferred&supported))
    mixed=c.execute("SELECT site_id,tag_group,tag_name FROM v_market_subject_tags WHERE supported_count>0 AND inferred_count>0 LIMIT 1").fetchone()
    assert mixed
    for basis in ('all','inferred','supported'):
        assert mixed[0] in ids(search(c,selected=[mixed[1]+' / '+mixed[2]],basis=basis))
    assert c.execute("SELECT count(*) FROM v_market_tag_evidence WHERE tag_group='推广方向' AND reason='由水样标签派生技术切入候选' AND effective_basis='资料支持'").fetchone()[0]==0
    assert c.execute("SELECT count(*) FROM v_market_tag_evidence WHERE tag_group='盐种' AND tag_name='硝酸钠' AND effective_basis='工艺推测' AND water_id IS NULL").fetchone()[0]>0
    assert c.execute("SELECT count(*) FROM v_market_subject_tags WHERE tag_group='离子组合' AND tag_name='Na⁺＋NO₃⁻' AND supported_count>0").fetchone()[0]>0
    assert '合理推测' in export_csv(search(c,selected=[k],basis='inferred'))
    assert any('effective_basis' in x for x in evidence(c,'CN0082'))
    print('B0015 source union and salt chemistry PASS')
