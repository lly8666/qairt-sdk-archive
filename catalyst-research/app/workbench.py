"""Practical public market + optional local single-user workspace."""
import argparse,json
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from app import connect,rows,detail,metrics,handler
from workspace import open_workspace,records,save_capability,capabilities,add_followup,match_market,compare_versions,save_stream_observation,stream_observations,task_list,complete_followup
from capability import evaluate
from economics import calc,cashflow
from projects import set_relationship,create_project,advance,save_sample,save_trial,save_scenarios,list_projects,project_detail,upgrade_list
from practical import sales_list,sales_csv,gaps,templates,management,scenarios
from product import brief,diagrams,stream_profile,cases,save_case,similar_cases
from decision import action_cards,report,cost_compare
from solutions import solutions,save_solution,get_solution,scan,customer_queue,compare_cost,timing,upgrades,SALTS,PROCESSES,COSTS
from development import salt_leads,review_cards,handoff,export_reviews
from market_pools import market_pools,pool_csv,pool_handoff,LABELS
from market_tags import search as tag_search,evidence as tag_evidence,export_csv as tag_csv
ROOT=Path(__file__).resolve().parent
def browse(c,q='',province='',direction='',owner='',queue='',limit=40,offset=0,prefer_private=True,prefer_channels=True):
    where=[];args=[]
    if q:
        where.append("(instr(lower(s.name||' '||coalesce(s.category,'')||' '||coalesce(s.city,'')),lower(?))>0 OR EXISTS(SELECT 1 FROM market_identity_links l JOIN market_entities e USING(entity_id) WHERE l.site_id=s.site_id AND instr(lower(e.name),lower(?))>0))")
        args.extend([q,q])
    if province:where.append('s.province=?');args.append(province)
    if direction:where.append('EXISTS(SELECT 1 FROM v_workbench_candidates x WHERE x.site_id=s.site_id AND x.direction=?)');args.append(direction)
    if queue:where.append('s.research_queue=?');args.append(queue)
    if owner=='unknown':where.append('s.legal_ownership_count=0')
    elif owner:
        where.append("EXISTS(SELECT 1 FROM v_market_ownership_review o WHERE o.site_id=s.site_id AND o.link_role='legal_subject' AND o.evidence_state='evidence_linked' AND o.ownership_class=?)");args.append(owner)
    clause=' WHERE '+' AND '.join(where) if where else ''
    total=c.execute('SELECT count(*) FROM v_workbench_sales_scope s'+clause,args).fetchone()[0]
    order="CASE research_queue WHEN 'seed_review' THEN 0 WHEN 'signal_and_channel' THEN 1 WHEN 'signal_review' THEN 2 WHEN 'scope_review' THEN 3 ELSE 4 END"
    if prefer_private:order+=", CASE WHEN EXISTS(SELECT 1 FROM v_market_ownership_review o WHERE o.site_id=s.site_id AND o.link_role='legal_subject' AND o.ownership_class='private_controlled' AND o.evidence_state='evidence_linked') THEN 0 ELSE 1 END"
    if prefer_channels:order+=', usable_channels DESC'
    items=rows(c,'SELECT * FROM v_workbench_sales_scope s'+clause+' ORDER BY '+order+',site_id LIMIT ? OFFSET ?',args+[min(max(limit,1),100),max(offset,0)])
    for r in items:
        r['directions']=rows(c,'SELECT direction,water_records,direct_water_records,contextual_water_records,priority_band FROM v_workbench_candidates WHERE site_id=? ORDER BY priority_band IS NULL,direction',(r['site_id'],))
        r['ownership']=rows(c,"SELECT DISTINCT ownership_class,effective_period,link_role FROM v_market_ownership_review WHERE site_id=? AND evidence_state='evidence_linked' ORDER BY link_role,effective_period",(r['site_id'],))
    return {'total':total,'items':items}
def overview(c):
    return {'subjects':c.execute('SELECT count(*) FROM sites').fetchone()[0],
      'water_records':c.execute('SELECT count(*) FROM wastewater').fetchone()[0],
      'water_sites':c.execute('SELECT count(DISTINCT site_id) FROM wastewater').fetchone()[0],
      'signal_streams':c.execute('SELECT count(DISTINCT water_id) FROM v_workbench_water_signals').fetchone()[0],
      'signal_hits':c.execute('SELECT count(*) FROM v_workbench_water_signals').fetchone()[0],
      'signal_sites':c.execute('SELECT count(DISTINCT site_id) FROM v_workbench_candidates').fetchone()[0],
      'signals':c.execute('SELECT count(*) FROM v_workbench_candidates').fetchone()[0],
      'ownership_sites':c.execute('SELECT count(*) FROM v_workbench_priority WHERE legal_ownership_count>0').fetchone()[0],
      'direct_streams':c.execute("SELECT count(DISTINCT water_id) FROM v_workbench_water_signals WHERE signal_strength='direct'").fetchone()[0],
      'contextual_streams':c.execute("SELECT count(DISTINCT water_id) FROM v_workbench_water_signals WHERE signal_strength='contextual'").fetchone()[0],
      'directions':rows(c,'SELECT direction,count(*) AS n,sum(water_records) AS streams,sum(direct_water_records) AS direct_streams FROM v_workbench_candidates GROUP BY direction ORDER BY n DESC,direction'),
      'provinces':rows(c,"SELECT DISTINCT province FROM sites WHERE coalesce(province,'')<>'' ORDER BY province"),
      'queues':rows(c,'SELECT research_queue,count(*) AS n FROM v_workbench_priority GROUP BY research_queue')}
def full_detail(c,sid):
    d=detail(c,sid)
    if d is None:return None
    for key,query in {
      'tags':'SELECT * FROM v_market_subject_tags WHERE site_id=? ORDER BY tag_group,tag_name',
      'directions':'SELECT * FROM v_workbench_candidates WHERE site_id=? ORDER BY priority_band IS NULL,direction',
      'signals':'SELECT * FROM v_workbench_signal_evidence WHERE site_id=? ORDER BY direction,water_id',
      'equipment':'SELECT * FROM v_workbench_equipment WHERE site_id=?',
      'costs':'SELECT * FROM v_workbench_economics WHERE site_id=?',
      'legacy_relations':'SELECT * FROM v_workbench_relations WHERE site_id=? OR other_site_id=?',
      'channels':'SELECT * FROM v_workbench_contact_routes WHERE site_id=?'
    }.items():d[key]=rows(c,query,(sid,sid) if key=='legacy_relations' else (sid,))
    return d
def make_handler(database,workspace=None):
    Base=handler(database)
    class Handler(Base):
        def allowed(self):return self.headers.get('Host','').split(':')[0] in ('localhost','127.0.0.1')
        def answer(self,data,status=200):return self.send(status,json.dumps(data,ensure_ascii=False).encode())
        def do_GET(self):
            if not self.allowed():return self.answer({'error':'local only'},403)
            u=urlsplit(self.path);a=parse_qs(u.query);get=lambda k,d='':a.get(k,[d])[0]
            if u.path=='/':return self.send(200,(ROOT/'workbench.html').read_bytes(),'text/html; charset=utf-8')
            if not u.path.startswith('/work/'):return super().do_GET()
            try:
                with connect(database) as c:
                    if u.path in ('/work/tag-search','/work/tag-export'):
                        w=open_workspace(workspace) if workspace else None
                        try:
                            result=tag_search(c,w,a.get('tag',[]),get('mode','all'),get('basis','all'),get('q'),get('province'),get('version') or None,get('scope')=='stream',{k:get(k) for k in ('subject','owner','product','channel','relationship','opportunity','data_depth','sort')})
                            if u.path=='/work/tag-export':return self.send(200,('\ufeff'+tag_csv(result)).encode('utf-8'),'text/csv; charset=utf-8')
                            return self.answer(result)
                        finally:
                            if w is not None:w.close()
                    if u.path=='/work/tag-evidence':return self.answer(tag_evidence(c,get('id')))
                    if u.path=='/work/overview':return self.answer(dict(overview(c),workspace=bool(workspace)))
                    if u.path=='/work/sites':return self.answer(browse(c,get('q'),get('province'),get('direction'),get('owner'),get('queue'),int(get('limit','40')),int(get('offset','0')),get('private','1')=='1',get('channels','1')=='1'))
                    if u.path in ('/work/sales','/work/export','/work/gaps'):
                        w=open_workspace(workspace) if workspace and u.path!='/work/export' else None
                        try:
                            if u.path=='/work/gaps':return self.answer(gaps(c,w,get('site_id'),get('direction')))
                            filters=(get('owner'),get('direction'),get('stage') if w is not None else '',get('route'),get('province'))
                            result=sales_list(c,w,*filters)
                            if u.path=='/work/export':return self.send(200,('\ufeff'+sales_csv(result)).encode('utf-8'),'text/csv; charset=utf-8')
                            return self.answer(result)
                        finally:
                            if w is not None:w.close()
                    if u.path=='/work/templates':return self.answer(templates(get('direction')))
                    if u.path=='/work/cards':
                        a=action_cards(c,get('id') or None)
                        if workspace:
                            with open_workspace(workspace) as w:
                                relations={r['site_id']:r['relationship'] for r in records(w,'SELECT site_id,relationship FROM customer_relationships')}
                            for r in a:
                                r['relationship']=relations.get(r['site_id'],'未标记')
                        return self.answer(a)
                    if u.path=='/work/report':return self.send(200,report(c,get('id')).encode('utf-8'),'text/plain; charset=utf-8')
                    if u.path in ('/work/market-pools','/work/pool-export'):
                        w=open_workspace(workspace) if workspace else None
                        try:
                            r=market_pools(c,w,get('salt','硝酸钠'),get('solution') or None)
                            if u.path=='/work/pool-export':return self.send(200,('\ufeff'+pool_csv(r,get('category'))).encode('utf-8'),'text/csv; charset=utf-8')
                            return self.answer(r)
                        finally:
                            if w is not None:w.close()
                    if u.path=='/work/salt-leads':return self.answer(salt_leads(c,get('salts','硝酸钠').split(',')))
                    if u.path=='/work/review-export':return self.send(200,('\ufeff'+export_reviews(c)).encode('utf-8'),'text/csv; charset=utf-8')
                    if u.path=='/work/development-reviews':
                        w=open_workspace(workspace) if workspace else None
                        try:return self.answer(review_cards(c,w))
                        finally:
                            if w is not None:w.close()
                    if u.path=='/work/timing':return self.answer(timing(c,get('id') or None))
                    if u.path=='/work/solution-options':return self.answer({'salts':list(SALTS),'processes':list(PROCESSES),'costs':COSTS})
                    if u.path=='/work/brief':return self.answer(brief(c,get('id')))
                    if u.path=='/work/diagrams':return self.answer(diagrams(c,get('id')))
                    if u.path=='/work/stream':return self.answer(stream_profile(c,get('site_id'),get('water_id')))
                    if u.path=='/work/actual-review':return self.answer(rows(c,'SELECT * FROM v_workbench_actual_review ORDER BY site_id,water_id'))
                    if u.path=='/work/detail':
                        d=full_detail(c,get('id'))
                        if d is None:return self.answer({'error':'not found'},404)
                        if workspace:
                            with open_workspace(workspace) as w:
                                d['followups']=records(w,'SELECT * FROM followups WHERE site_id=? ORDER BY id DESC',(get('id'),))
                                d['relationship']=records(w,'SELECT * FROM customer_relationships WHERE site_id=?',(get('id'),))
                                d['private_projects']=list_projects(w,c,get('id'))
                        return self.answer(d)
                    if not workspace:return self.answer({'error':'workspace not configured'},403)
                    with open_workspace(workspace) as w:
                        if u.path=='/work/solutions':return self.answer(solutions(w))
                        if u.path=='/work/solution-scan':
                            a=scan(w,c,get('id'),get('version') or None);return self.answer({'streams':a,'customers':customer_queue(a)})
                        if u.path=='/work/solution-upgrades':return self.answer(upgrades(w,c,get('id'),get('old'),get('new')))
                        if u.path=='/work/cases':return self.answer(cases(w))
                        if u.path=='/work/similar':return self.answer(similar_cases(w,c,get('id')))
                        if u.path=='/work/projects':return self.answer(list_projects(w,c,get('site_id')))
                        if u.path=='/work/project':return self.answer(project_detail(w,c,get('id')))
                        if u.path=='/work/upgrades':return self.answer(upgrade_list(w,c,get('old'),get('new')))
                        if u.path=='/work/capabilities':return self.answer(capabilities(w))
                        if u.path=='/work/matches':return self.answer(match_market(w,c,get('version') or None))
                        if u.path=='/work/compare':return self.answer(compare_versions(w,c,get('old'),get('new')))
                        if u.path=='/work/followups':return self.answer(records(w,'SELECT * FROM followups ORDER BY id DESC'))
                        if u.path=='/work/management':return self.answer(management(w))
                        if u.path=='/work/tasks':return self.answer(task_list(w))
                        if u.path=='/work/observations':return self.answer(stream_observations(w,get('site_id'),get('water_id')))
                        if u.path=='/work/economics':return self.answer(rows(c,'SELECT * FROM v_workbench_economics WHERE site_id=? ORDER BY period,item',(get('site_id'),)))
                return self.answer({'error':'not found'},404)
            except (ValueError,KeyError) as e:return self.answer({'error':str(e)},400)
        def do_POST(self):
            if not self.allowed() or not workspace:return self.answer({'error':'local workspace required'},403)
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.answer({'error':'JSON required'},400)
            origin=self.headers.get('Origin')
            if origin and origin!='http://'+self.headers.get('Host',''):return self.answer({'error':'origin'},403)
            try:
                x=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
                with open_workspace(workspace) as w,connect(database) as c:
                    if self.path=='/work/pool-handoff':return self.answer(pool_handoff(w,c,x),201)
                    if self.path=='/work/review-handoff':return self.answer(handoff(w,c,x),201)
                    if self.path=='/work/solutions':return self.answer(save_solution(w,c,x),201)
                    if self.path=='/work/solution-cost':return self.answer(compare_cost(get_solution(w,x['id'])['profile'],x))
                    if self.path=='/work/case-cost':
                        r=next((v for v in cases(w) if v['id']==int(x['id'])),None)
                        if not r:raise ValueError('案例不存在')
                        return self.answer(cost_compare(r['profile'],x.get('old'),x.get('volume'),x.get('unit'),x.get('boundary'),x.get('period')))
                    if self.path=='/work/cases':return self.answer(save_case(w,c,x),201)
                    if self.path=='/work/relationship':return self.answer(set_relationship(w,c,x))
                    if self.path=='/work/projects':return self.answer(create_project(w,c,x),201)
                    if self.path=='/work/project-advance':return self.answer(advance(w,x))
                    if self.path=='/work/sample':return self.answer(save_sample(w,c,x),201)
                    if self.path=='/work/trial':return self.answer(save_trial(w,x),201)
                    if self.path=='/work/project-scenarios':return self.answer(save_scenarios(w,x),201)
                    if self.path=='/work/capabilities':return self.answer(save_capability(w,x),201)
                    if self.path=='/work/followups':return self.answer(add_followup(w,c,x),201)
                    if self.path=='/work/followup-complete':return self.answer({'completed':complete_followup(w,x['id'])})
                    if self.path=='/work/observations':return self.answer(save_stream_observation(w,c,x),201)
                    if self.path=='/work/evaluate':
                        v=next((r for r in capabilities(w) if r['id']==int(x['id'])),None)
                        return self.answer(evaluate(dict(version_id=str(v['id']),constraints=v['constraints']) if v else None,x.get('observations',{})))
                    if self.path=='/work/scenarios':return self.answer(scenarios(x))
                    if self.path=='/work/economics':return self.answer(dict(calc(x),cashflow=cashflow(x.get('cash_events'))))
                return self.answer({'error':'not found'},404)
            except (ValueError,KeyError,TypeError) as e:return self.answer({'error':str(e)},400)
    return Handler
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('database');p.add_argument('--workspace');p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    if a.workspace and Path(a.workspace).resolve()==Path(a.database).resolve():raise SystemExit('workspace must be separate')
    if a.workspace:
        with open_workspace(a.workspace):pass
    print('http://127.0.0.1:'+str(a.port)+' — local single-user trial')
    ThreadingHTTPServer(('127.0.0.1',a.port),make_handler(a.database,a.workspace)).serve_forever()
