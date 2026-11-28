"""Private complete-solution profiles and explainable market replication."""
import json,math,re
from collections import defaultdict,Counter
from workspace import records,capabilities,match_market,DIRECTIONS
from decision import action_cards,case_similarity
from projects import site
SALTS={'硝酸钠':('硝酸钠','NaNO3'),'硫酸钠':('硫酸钠','Na2SO4'),'氯化钠':('氯化钠','NaCl'),'氯化铵':('氯化铵','NH4Cl'),'硫酸铵':('硫酸铵','(NH4)2SO4'),'硝酸铵':('硝酸铵','NH4NO3'),'混合盐':('混合盐','杂盐')}
PROCESSES={'膜浓缩':('膜浓缩','CFRO','DTRO','反渗透','纳滤','超高压膜'),'蒸发结晶':('蒸发结晶','MVR','多效蒸发','三效蒸发','蒸发器'),'氨回收':('蒸氨','脱氨','氨回收','吹脱'),'沉淀/预处理':('絮凝','沉淀','离子交换','预处理'),'生化处理':('生化','活性污泥','MBR','A/O'),'废液外委':('外委','委外','委托处置')}
COSTS=('电','蒸汽','药剂','膜/耗材','人工','维修','污泥/浓水/盐处置','其他')
def init_solutions(w):
    w.execute("""CREATE TABLE IF NOT EXISTS complete_solutions(id INTEGER PRIMARY KEY,title TEXT NOT NULL,site_id TEXT,capability_id INTEGER,profile TEXT NOT NULL,updated TEXT DEFAULT CURRENT_TIMESTAMP)""")
def solutions(w):
    return [dict(r,profile=json.loads(r['profile'])) for r in records(w,'SELECT * FROM complete_solutions ORDER BY id DESC')]
def get_solution(w,i):
    r=next((x for x in solutions(w) if x['id']==int(i)),None)
    if r is None:raise ValueError('方案不存在')
    return r
def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def save_solution(w,c,x):
    title=x['title'].strip();sid=x.get('site_id') or None;cap=x.get('capability_id') or None;p=x['profile']
    if not title:raise ValueError('填写方案名称')
    if sid:site(c,sid)
    if cap and not any(v['id']==int(cap) for v in capabilities(w)):raise ValueError('技术版本不存在')
    if not set(p.get('directions',[]))<=DIRECTIONS or not set(p.get('salts',[]))<=set(SALTS) or not set(p.get('existing_processes',[]))<=set(PROCESSES):raise ValueError('方向、盐种或原工艺无效')
    scale=p.get('scale',{});lo=scale.get('min');hi=scale.get('max')
    if any(v is not None and (not finite(v) or v<0) for v in (lo,hi)) or lo is not None and hi is not None and lo>hi:raise ValueError('规模范围无效')
    if (lo is not None or hi is not None) and scale.get('unit') not in ('m3/h','m3/d','m3/a','t/h','t/d','t/a'):raise ValueError('填写规模单位')
    for r in p.get('parameters',[]):
        if not r.get('parameter') or not r.get('unit') or not finite(r.get('value')):raise ValueError('填写有效进水指标')
    cost=p.get('cost',{});components=cost.get('components',{})
    if not set(components)<=set(COSTS) or any(v is not None and (not finite(v) or v<0) for v in components.values()):raise ValueError('成本分项必须为非负数')
    if cost.get('complete') and (set(components)!=set(COSTS) or any(v is None for v in components.values()) or not cost.get('boundary') or not cost.get('period') or cost.get('unit') not in ('m3/a','t/a')):raise ValueError('完整成本需填写所有分项（无则0）、边界、期间和单位')
    for key in ('electricity_kwh','steam_kg','recovery_pct'):
        v=p.get('performance',{}).get(key)
        if v is not None and (not finite(v) or v<0 or key=='recovery_pct' and v>100):raise ValueError('运行表现数值无效')
    if x.get('id'):
        get_solution(w,x['id']);w.execute('UPDATE complete_solutions SET title=?,site_id=?,capability_id=?,profile=?,updated=CURRENT_TIMESTAMP WHERE id=?',(title,sid,cap,json.dumps(p,ensure_ascii=False),x['id']));i=x['id']
    else:i=w.execute('INSERT INTO complete_solutions(title,site_id,capability_id,profile) VALUES(?,?,?,?)',(title,sid,cap,json.dumps(p,ensure_ascii=False))).lastrowid
    w.commit();return {'id':i}
def tags(text,options):
    s=(text or '').lower()
    return [k for k,words in options.items() if any(word.lower() in s for word in words)]
def scale_reference(r,scale):
    unit=(r.get('flow_unit') or '').replace('³','3').replace('吨/年','t/a')
    flow=r.get('flow');scope=(r.get('stream') or '')+' '+(r.get('flow_basis') or '')
    out={'state':'unknown','value':flow,'unit':unit,'basis':r.get('flow_basis'),'quantity_class':r.get('quantity_class')}
    if flow is None or not finite(flow) or unit!=scale.get('unit') or not any(scale.get(k) is not None for k in ('min','max')):return out
    if any(t in scope for t in ('全厂','总排','共享','混合站','综合站','生活','合计','总量','储罐','容积','许可','排放总')):out['state']='scope_review';return out
    if r.get('quantity_class') not in ('actual_or_monitoring_candidate','capacity_or_storage','design_or_estimate'):return out
    lo=scale.get('min');hi=scale.get('max')
    out['state']='within_reference' if (lo is None or flow>=lo) and (hi is None or flow<=hi) else 'outside_reference'
    return out
def route(s):
    legal=s.get('legal_ownership') or '';group=s.get('group_ownership') or '';classes=set(filter(None,(legal+','+group).split(',')))
    if len(classes)>1:return 'control_review','控制权观察存在差异，核时期及法人'
    if 'private_controlled' in classes:return 'private_direct','优先核环保/生产技术负责人及直接采购机制'
    if classes & {'central_state_controlled','local_state_controlled'}:return 'state_partner','优先核集团采购准入、实际采购包及EPC合作'
    if 'foreign_controlled' in classes:return 'foreign_route','核本地工程/采购及集团技术审批边界'
    return 'unknown','先核法人、控制权及采购路径'
def cost_total(p):
    cost=p.get('cost',{})
    if not cost.get('complete') or set(cost.get('components',{}))!=set(COSTS) or any(not finite(v) for v in cost['components'].values()):return None
    return sum(cost['components'].values())
def compare_cost(p,x):
    total=cost_total(p);cost=p.get('cost',{})
    if total is None:return {'state':'unknown','reason':'完整方案成本分项尚未录全'}
    if any(not cost.get(k) or cost.get(k)!=x.get(k) for k in ('boundary','period','unit')):return {'state':'unknown','reason':'同边界、同期间、同处理量单位才可比较'}
    old=x.get('old');volume=x.get('volume');recovery=x.get('extra_net_recovery')
    if not all(finite(v) and v>=0 for v in (old,volume)) or (recovery is not None and not finite(recovery)):return {'state':'unknown','reason':'需可比年量及现状成本'}
    return {'state':'scenario','new_unit_cost':total,'unit_saving':old-total,'annual_saving':(old-total)*volume+(recovery or 0),'extra_net_recovery':recovery,'boundary':cost['boundary'],'unit':cost['unit'],'period':cost['period'],'reason':'输入情景，新增净回收收益不得与成本分项重复；非报价'}
def timing(c,sid=None):
    # Original dated event, never an assertion that a tender is now open.
    args=(sid,) if sid else ()
    a=records(c,"SELECT p.site_id,s.name,p.project,p.status,p.date,p.water_change,p.source_id FROM projects p JOIN sites s USING(site_id) WHERE (p.status LIKE '%采购%' OR p.status LIKE '%招标%' OR p.status LIKE '%扩建%' OR p.status LIKE '%技改%' OR p.project LIKE '%扩建%' OR p.project LIKE '%技改%' OR p.project LIKE '%扩能%')"+(" AND p.site_id=?" if sid else "")+" ORDER BY p.date DESC,p.project",args)
    for r in a:r['next_check']='核当前建设、采购公告或中标状态；历史计划不是开放招标'
    return a
def scan(w,c,i,version=None):
    s=get_solution(w,i);p=s['profile'];dirs=list(p.get('directions',[]))
    vid=version or s['capability_id'];fits={}
    if version is not None:
        v=next((v for v in capabilities(w) if v['id']==int(version)),None)
        if v is None:raise ValueError('技术版本不存在')
        dirs=list(dict.fromkeys(dirs+v['directions']))
    if not dirs:return []
    if vid:
        for r in match_market(w,c,vid):fits[(r['water_id'],r['direction'])]=r
    marks=','.join('?' for _ in dirs)
    relations={r['site_id']:r['relationship'] for r in records(w,'SELECT site_id,relationship FROM customer_relationships')}
    sites={r['site_id']:r for r in records(c,'SELECT * FROM v_workbench_sales_scope')}
    groups={}
    for r in records(c,'SELECT * FROM v_workbench_signal_evidence WHERE direction IN ('+marks+') ORDER BY site_id,water_id,direction',dirs):
        k=(r['site_id'],r['water_id'])
        if k not in groups:groups[k]=dict(r,directions=[],technical=[])
        g=groups[k];g['directions'].append(r['direction'])
        if (r['water_id'],r['direction']) in fits:
            f=fits[(r['water_id'],r['direction'])];g['technical'].append({'direction':r['direction'],'fit':f['fit'],'reference_fit':f.get('reference_fit','unknown'),'needed':f['needed']})
    out=[]
    for (sid,wid),r in groups.items():
        a=sites[sid];salt=tags((r['stream'] or '')+' '+(r['pollutants'] or ''),SALTS)
        proc=tags(r['process'],{k:v for k,v in PROCESSES.items() if k!='废液外委'})
        proc+=tags(r['destination'],{'废液外委':PROCESSES['废液外委']})
        overlap=[x for x in salt if x in p.get('salts',[])]
        current=[x for x in proc if x in p.get('existing_processes',[])]
        reuse=tags(r['destination'],{'原料回收':('原料回用','作为原料','资源回收'),'产水回用':('补水','产水回用','淡水回用','中水回用'),'其他回用线索':('回用','零排放')})
        similar=case_similarity(c,sid,wid,p) if p.get('parameters') else {'similarity':None,'coverage':0,'target_count':0,'comparisons':[]}
        kind,hint=route(a)
        relation=relations.get(sid,'未标记')
        if sid==s['site_id'] or relation=='已服务客户':kind='served';hint='已服务/标杆：售后、扩容、经验复制，不作陌生开发'
        out.append(dict(r,name=a['name'],province=a['province'],subject_scope=a['subject_scope'],legal_ownership=a['legal_ownership'],group_ownership=a['group_ownership'],usable_channels=a['usable_channels'],procurement_count=a['procurement_count'],relationship=relation,route=kind,route_hint=hint,salt_reference=salt,salt_overlap=overlap,process_reference=proc,process_overlap=current,scale_reference=scale_reference(r,p.get('scale',{})),numeric_similarity=similar,reuse_reference=reuse,substitution_hint='核蒸发进料、实际能耗及浓水接口，比较完整方案' if '蒸发结晶' in proc else '核外委实量与残液去向' if '废液外委' in proc else '核现有流程及处理目标',next_action='核盐谱、分股实际量、现有设施及同边界运行成本；确认采购机制'))
    # Evidence factors remain separate; sort is a simple review order, not a fit score.
    return sorted(out,key=lambda r:(r['route']=='served',not bool(r['salt_overlap']),not bool(r['process_overlap']),-r['numeric_similarity']['coverage'],r['scale_reference']['state']!='within_reference',-r['usable_channels'],r['site_id'],r['water_id']))
def customer_queue(rows):
    grouped=defaultdict(list)
    for r in rows:grouped[r['site_id']].append(r)
    return [{'site_id':sid,'name':a[0]['name'],'province':a[0]['province'],'route':a[0]['route'],'route_hint':a[0]['route_hint'],'subject_scope':a[0]['subject_scope'],'usable_channels':a[0]['usable_channels'],'streams':len(a),'salt_matches':sum(bool(r['salt_overlap']) for r in a),'process_matches':sum(bool(r['process_overlap']) for r in a),'scale_references':sum(r['scale_reference']['state']=='within_reference' for r in a),'examples':a[:3]} for sid,a in grouped.items()]
def upgrades(w,c,i,old,new):
    before=scan(w,c,i,old);after=scan(w,c,i,new)
    def states(r):return {x['direction']:(x['fit'],x['reference_fit']) for x in r['technical']}
    prev={(r['site_id'],r['water_id']):r for r in before};now={(r['site_id'],r['water_id']):r for r in after}
    out=[]
    for key in sorted(prev.keys()|now.keys()):
        a=states(prev[key]) if key in prev else {};b=states(now[key]) if key in now else {}
        changes=[{'direction':k,'before':a.get(k,('not_scanned','unknown')),'after':b.get(k,('not_scanned','unknown'))} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
        if changes:out.append(dict(now.get(key) or prev[key],changes=changes))
    return out
