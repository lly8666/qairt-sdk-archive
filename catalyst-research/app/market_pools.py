"""Three overlapping market pools. Public screening is not a sales or engineering verdict."""
import csv,io
from collections import defaultdict
from workspace import records,match_market,add_followup,capabilities
from solutions import solutions,route,tags,SALTS
from development import salt_leads

LABELS={'replication':'现有技术复制','substitution':'成本优势替代','research':'未来技术突破'}
CHALLENGES={'ammonia':'氨氮与盐分协同处理','organic':'有机污染与膜相容性','metal_recovery':'金属选择性分离与回收','high_salt':'高盐与结垢控制'}
def scope(r):
    s=r['stream'] or ''
    if any(t in s for t in ('产水','冷凝水','排口','结晶盐','结晶设施','回用水','生活污水','纯水制备','锅炉排污','循环水排污','许可废水','全厂','总排')):return 'scope_review'
    if any(t in s for t in ('浓水','母液','浓液')):return 'concentrate_or_mother_liquor'
    return 'stream_reference'
def market_pools(c,w=None,salt='硝酸钠',solution_id=None):
    ss=solutions(w) if w is not None else []
    sol=next((r for r in ss if r['id']==int(solution_id)),None) if solution_id else None
    if solution_id and sol is None:raise ValueError('方案不存在')
    salts=sol['profile'].get('salts',[]) if sol else [salt] if salt in SALTS else []
    sites={r['site_id']:r for r in records(c,'SELECT * FROM v_workbench_sales_scope')}
    water={(r['site_id'],r['water_id']):r for r in records(c,'SELECT w.*,s.url AS source_url,s.title AS source_title FROM wastewater w JOIN sources s USING(source_id)')}
    sig=defaultdict(dict)
    for r in records(c,"SELECT * FROM v_workbench_signal_evidence WHERE signal_strength='direct'"):sig[(r['site_id'],r['water_id'])][r['direction']]=r
    costs=defaultdict(list)
    for r in records(c,"SELECT * FROM v_workbench_economics WHERE economics_group='operating_reference' AND comparability='unit_reference_requires_same_scope_and_period' AND unit LIKE '元/%' AND water_id IS NOT NULL AND value IS NOT NULL"):
        costs[(r['site_id'],r['water_id'])].append(r)
    rel={r['site_id']:r['relationship'] for r in records(w,'SELECT site_id,relationship FROM customer_relationships')} if w is not None else {}
    matches=defaultdict(list)
    if sol and sol['capability_id']:
        for r in match_market(w,c,sol['capability_id']):
            if r.get('water_id'):matches[(r['site_id'],r['water_id'])].append(r)
    output={k:{} for k in LABELS}
    def add(cat,k,status,reason,action,extra=None):
        if k not in water:return
        r=water[k];s=sites[k[0]]
        if k not in output[cat]:
            kind,hint=route(s)
            relation=rel.get(k[0],'未标记')
            if relation=='已服务客户' or sol and sol['site_id']==k[0]:kind='served';hint='售后、扩容及案例复制，不作陌生开发'
            output[cat][k]=dict(site_id=k[0],water_id=k[1],name=s['name'],province=s['province'],subject_scope=s['subject_scope'],legal_ownership=s['legal_ownership'],group_ownership=s['group_ownership'],usable_channels=s['usable_channels'],procurement_count=s['procurement_count'],relationship=relation,route=kind,route_hint=hint,stream=r['stream'],stage=r['stage'],flow=r['flow'],flow_unit=r['flow_unit'],flow_basis=r['flow_basis'],process=r['process'],source_id=r['source_id'],source_url=r['source_url'],scope=scope(r),statuses=[],reasons=[],actions=[],costs=costs.get(k,[]))
        x=output[cat][k]
        if status not in x['statuses']:x['statuses'].append(status)
        if reason not in x['reasons']:x['reasons'].append(reason)
        if action not in x['actions']:x['actions'].append(action)
        if extra:x.setdefault('details',[]).append(extra)
    # A: exact salt evidence across all records, plus configured private technology check.
    for r in salt_leads(c,salts):
        k=(r['site_id'],r['water_id'])
        status='same_salt_reference' if r['salt_scope'] in ('pollutant_mention','stream_name') and scope(r)=='stream_reference' else 'adjacent_scope_review'
        add('replication',k,status,'、'.join(r['salts'])+' / '+r['salt_scope'],'核实际盐谱、杂质、分股量及原料回用目标；与完整方案对照')
    for k,a in matches.items():
        for r in a:
            if r['fit']=='conditional':add('replication',k,'private_conditional','已选技术版本参数初筛通过','核现场工况、浓水去向及小试；非工程确认')
            elif r.get('reference_fit')=='reference_candidate':add('replication',k,'public_reference_candidate','公开进水参考在已选版本边界内','取得实际进水及工程验证')
            if r['fit']=='incompatible':
                failed=[x['parameter'] for x in r['checks'] if x['state']=='fail' and x['hard']]
                add('research',k,'private_constraint_failure','所选版本硬约束超限：'+'、'.join(failed),'确认样品依据、复核瓶颈，评估下一版本或工艺组合',{'parameters':failed,'direction':r['direction']})
            elif r.get('reference_fit') in ('reference_outside','reference_conflict'):
                add('research',k,'public_reference_review','公开参考超限或时期冲突；非当前实测失配','确认实际原水及技术边界，判断是否需要研发')
    # B: direct cost-bearing process; downstream and generic summaries remain review-only.
    for k,d in sig.items():
        r=water[k];p=r['process'] or '';dest=r['destination'] or ''
        if 'evaporation' in d and any(t in p for t in ('蒸发','MVR','结晶')):
            add('substitution',k,'evaporation_reference','直接蒸发/结晶工艺证据','核蒸发进料实际量、蒸汽电耗和母液去向；比较膜预浓缩')
        if 'external_disposal' in d and any(t in dest for t in ('外委','委外','委托处置')):
            add('substitution',k,'external_disposal_reference','废水去向有外委线索','核废液而非固体残余物的外委实量、单价和处置边界')
        if 'membrane_optimization' in d and any(t in p for t in ('膜','RO','NF','UF','ED','电渗析','DTRO','CFRO','MBR')):
            add('substitution',k,'membrane_reference','原膜工艺直接证据','核膜用途、通量、回收率、清洗及耗材费用；比较升级')
    for k,a in costs.items():
        add('substitution',k,'unit_cost_reference','已有流股关联单位费用参考（历史/估算等口径见原文）','核同期间同边界现状费用和实际年量，再比较完整方案')
    # C: actual hard failure is distinct from a public research theme. Do not call missing data a technical failure.
    for k,d in sig.items():
        r=water[k]
        if scope(r)=='scope_review':continue
        p=(r['stream'] or '')+' '+(r['pollutants'] or '')
        direct=set(d)&set(CHALLENGES)
        if len(direct)>=2:
            add('research',k,'compound_demand','同记录多类处理线索：'+'、'.join(CHALLENGES[x] for x in sorted(direct)),'分股采样，确认共存及相互影响，再确定组合工艺研发')
        elif 'organic' in direct and any(t in p for t in ('高有机','高COD','高浓度','难降解')):
            add('research',k,'complex_demand','高有机/难降解文字线索','核有机组成、预处理与膜污染；判断现有技术能否解决')
        elif 'ammonia' in direct and any(t in p for t in ('高氨','高浓氨','含氨母液')):
            add('research',k,'complex_demand','明确高氨氮流股线索','核氨氮、pH、盐种和回收目标，判断是否需技术突破')
        elif 'high_salt' in direct and any(t in p for t in ('混合盐','杂盐','高盐')):
            add('research',k,'complex_demand','高盐/混合盐流股线索','核盐谱、硬度、硅与结垢，判断现有边界')
    out={}
    for cat,a in output.items():
        streams=sorted(a.values(),key=lambda x:(x['route']=='served',x['scope']=='scope_review',not bool(x['costs']) if cat=='substitution' else False,not bool(set(x['statuses'])&{'private_conditional','same_salt_reference','private_constraint_failure'}),-x['usable_channels'],x['site_id'],x['water_id']))
        grouped=defaultdict(list)
        for r in streams:grouped[r['site_id']].append(r)
        customers=[]
        for sid,rows in grouped.items():
            first=rows[0]
            customers.append({k:first[k] for k in ('site_id','name','province','subject_scope','legal_ownership','group_ownership','usable_channels','procurement_count','relationship','route','route_hint')}|{'records':len(rows),'statuses':sorted({v for r in rows for v in r['statuses']}),'examples':rows})
        out[cat]={'label':LABELS[cat],'subjects':len(customers),'prospects':sum(r['route']!='served' for r in customers),'records':len(streams),'customers':customers}
    return {'pools':out,'salt_reference':salts,'solution_selected':bool(sol),'unique_subjects':len({r['site_id'] for a in output.values() for r in a.values()}),'boundary':'三类可重叠。公开设计/历史/文字线索不是当前运行、技术确认或可比节约；未来研发需求不是已证明失配。已服务仅在本地识别。'}
def pool_csv(result,cat):
    s=io.StringIO();fields=['category','site_id','name','province','subject_scope','route','relationship','legal_ownership','group_ownership','usable_channels','procurement_count','water_id','stream','stage','flow','flow_unit','flow_basis','scope','statuses','reasons','actions','process','cost_references','source_id','source_url']
    writer=csv.DictWriter(s,fieldnames=fields,extrasaction='ignore');writer.writeheader()
    for x in result['pools'][cat]['customers']:
        for r in x['examples']:
            z=dict(r,category=LABELS[cat],statuses='；'.join(r['statuses']),reasons='；'.join(r['reasons']),actions='；'.join(r['actions']),cost_references='；'.join(str(v['item'])+' '+str(v['value'])+' '+v['unit']+' '+str(v['period'])+' '+v['source_id']+' '+str(v['notes'] or '') for v in r['costs']))
            writer.writerow(z)
    return s.getvalue()
def pool_handoff(w,c,x):
    data=market_pools(c,w,x.get('salt','硝酸钠'),x.get('solution_id'))
    r=next((r for s in data['pools'][x['category']]['customers'] for r in s['examples'] if r['site_id']==x['site_id'] and r['water_id']==x['water_id']),None)
    if r is None:raise ValueError('线索不存在')
    return add_followup(w,c,{'site_id':r['site_id'],'stage':'待确认','owner':x.get('owner',''),'next_date':x.get('next_date'),'next_action':x.get('next_action') or r['actions'][0],'notes':LABELS[x['category']]+' / '+r['water_id']+' / '+r['source_id']+'；'+r['route_hint']})
