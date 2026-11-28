"""Public evidence-to-action shortlist; private task handoff uses the existing workspace."""
import csv,io
from workspace import records,add_followup
from solutions import SALTS,tags,route
def salt_leads(c,salts):
    wanted=set(salts)
    out=[]
    for r in records(c,"SELECT w.*,s.name,s.record_type,s.status,src.title AS source_title,src.url AS source_url FROM wastewater w JOIN sites s USING(site_id) JOIN sources src USING(source_id)"):
        # Salt mentions can refer to feed, a downstream product, or a facility name.
        pollutants=set(tags(r['pollutants'],SALTS))
        names=set(tags(r['stream'],SALTS))
        other=set(tags(r['destination'],SALTS))
        matches=(pollutants|names|other)&wanted
        if not matches:continue
        if any(x in (r['stream'] or '') for x in ('产水','浓水','结晶盐','结晶设施','排口','回用水')):scope='downstream_or_facility'
        elif pollutants&matches:scope='pollutant_mention'
        elif names&matches:scope='stream_name'
        else:scope='destination_only'
        r.update(salts=sorted(matches),salt_scope=scope,boundary='盐种文字证据，不是实测盐谱或适配；设备、下游产品与原水分别核')
        out.append(r)
    return sorted(out,key=lambda r:(r['salt_scope'] not in ('pollutant_mention','stream_name'),r['site_id'],r['water_id']))
def review_cards(c,w=None):
    rel={r['site_id']:r['relationship'] for r in records(w,'SELECT site_id,relationship FROM customer_relationships')} if w is not None else {}
    a=records(c,"SELECT d.*,s.name,s.province,s.subject_scope,s.legal_ownership,s.group_ownership,s.usable_channels,w.stream,w.flow,w.flow_unit,w.flow_basis,w.stage,src.url AS source_url,src.title AS source_title FROM market_development_reviews d JOIN v_workbench_sales_scope s USING(site_id) JOIN wastewater w ON w.water_id=d.water_id AND w.site_id=d.site_id JOIN sources src ON src.source_id=d.source_id ORDER BY CASE d.timing_state WHEN 'planned_unverified' THEN 0 WHEN 'operation_unverified' THEN 1 WHEN 'historical_design' THEN 2 ELSE 3 END,d.review_id")
    for r in a:
        r['relationship']=rel.get(r['site_id'],'未标记')
        r['route'],r['route_hint']=route(r)
        if r['relationship']=='已服务客户':r['route']='served';r['route_hint']='售后、扩容及案例复制；不当陌生开发'
        r['channels']=records(c,'SELECT department,public_work_channel,use_boundary,source_id FROM v_workbench_contact_routes WHERE site_id=? AND public_work_channel IS NOT NULL',(r['site_id'],))
        r['loads']=records(c,'SELECT * FROM v_market_salt_load_references WHERE site_id=?',(r['site_id'],))
        r['procurement']=records(c,'SELECT package_scope,procurement_stage,evidence_period,source_id,boundary FROM market_procurement_observations WHERE site_id=? ORDER BY evidence_period DESC',(r['site_id'],))
    return a
def handoff(w,c,x):
    r=next((r for r in review_cards(c,w) if r['review_id']==x['review_id']),None)
    if r is None:raise ValueError('线索不存在')
    action=x.get('next_action','').strip() or r['next_action']
    return add_followup(w,c,{'site_id':r['site_id'],'stage':'待确认','owner':x.get('owner',''),'next_date':x.get('next_date'),'next_action':action,'notes':r['water_id']+' / '+r['source_id']+'；'+r['engineering_questions']+'；'+x.get('notes','')})
def export_reviews(c):
    a=review_cards(c);s=io.StringIO();fields=['name','site_id','water_id','topic','timing_state','public_reason','next_action','engineering_questions','boundary','source_url']
    writer=csv.DictWriter(s,fieldnames=fields,extrasaction='ignore');writer.writeheader()
    for r in a:writer.writerow(r)
    return s.getvalue()
