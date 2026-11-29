import sys
from app import connect
from market_tags import search
with connect(sys.argv[1]) as c:
    a=search(c);assert a['total']==375
    for g in ('水量级别','浓度区间','经济价值','改造方式','技术难点','推广阶段','运行形态'):
        n=c.execute('SELECT count(DISTINCT site_id) FROM v_market_subject_tags WHERE tag_group=?',(g,)).fetchone()[0]
        assert n>0;print('B0014',g,n)
    assert c.execute("SELECT count(DISTINCT site_id) FROM v_market_subject_tags WHERE tag_group='水量级别'").fetchone()[0]==375
    assert c.execute("SELECT count(DISTINCT site_id) FROM v_market_subject_tags WHERE tag_group='推广阶段'").fetchone()[0]==375
    q=['水样类型 / 高盐废水','水样类型 / 含氨氮废水']
    site=search(c,selected=q);stream=search(c,selected=q,stream_mode=True)
    assert 0<stream['total']<site['total']
    assert all(s['matched_water_ids'] for s in stream['items'])
    assert c.execute("SELECT count(*) FROM market_tag_assignments WHERE tag_group='浓度区间' AND reference_id IN (SELECT metric_id FROM water_metrics WHERE point LIKE '%出水%' OR point LIKE '%排口%')").fetchone()[0]==0
    both=search(c,selected=['水样类型 / 高盐废水','商务条件 / 有公开工作入口'],mode='any',stream_mode=True)
    assert all(x['site_id'] in {s['site_id'] for s in both['items']} for x in search(c,selected=['商务条件 / 有公开工作入口'])['items'])
    print('B0014 site vs stream',site['total'],stream['total'])
    print('B0014 subject-tags',c.execute('SELECT count(*) FROM v_market_subject_tags').fetchone()[0],'assignments',c.execute('SELECT count(*) FROM market_tag_assignments').fetchone()[0])
print('B0014 engineering tags PASS')
