"""Usable multi-label customer search. Inferred labels are included by default."""
import csv,io
from collections import defaultdict
from workspace import records,match_market
GROUPS=['水样类型','盐种','离子','离子组合','污染物','产生环节','现有工艺','推广方向','研发方向','产品工艺','商务条件','资料条件','水量级别','运行形态','浓度区间','经济价值','改造方式','技术难点','推广阶段','版本匹配']
DIRECTION_TAGS={'high_salt':'高盐膜浓缩','ammonia':'盐氨协同分离','metal_recovery':'金属资源回收','organic':'有机废水预处理与减量','evaporation':'蒸发负荷替代','reuse':'清洗水回用','external_disposal':'废液减量降本','membrane_optimization':'现有膜升级'}
def has_source(t,basis):
    if basis=='inferred':return bool(t.get('inferred_count',t['basis']=='工艺推测'))
    if basis=='supported':return bool(t.get('supported_count',t['basis']=='资料支持')) or t['basis']=='内部记录'
    return True
def source_label(t):
    if t['basis']=='内部记录':return '内部记录'
    a=bool(t.get('supported_count',t['basis']=='资料支持'));b=bool(t.get('inferred_count',t['basis']=='工艺推测'))
    return '实例基本确定＋合理推测' if a and b else '实例基本确定' if a else '合理推测'
def all_tags(c,w=None,version=None):
    out=defaultdict(list)
    for r in records(c,'SELECT * FROM v_market_subject_tags ORDER BY tag_group,tag_name'):out[r['site_id']].append(r)
    if w is not None:
        for r in records(w,'SELECT site_id,relationship FROM customer_relationships'):
            out[r['site_id']].append(dict(site_id=r['site_id'],tag_group='商务条件',tag_name=r['relationship'],basis='内部记录',water_records=0,evidence_count=1))
        if version:
            from workspace import capabilities
            v=next((v for v in capabilities(w) if v['id']==int(version)),None)
            if v is None:raise ValueError('技术版本不存在')
            def add(sid,label,basis):
                if not any(x['tag_group']=='版本匹配' and x['tag_name']==label for x in out[sid]):
                    out[sid].append(dict(site_id=sid,tag_group='版本匹配',tag_name=label,basis=basis,water_records=0,evidence_count=1))
            ds={DIRECTION_TAGS[d] for d in v['directions'] if d in DIRECTION_TAGS}
            for sid,a in list(out.items()):
                if any(t['tag_group']=='推广方向' and t['tag_name'] in ds for t in a):add(sid,'本版本方向可推广调查','工艺推测')
            for r in match_market(w,c,version):
                sid=r['site_id']
                if r['fit']=='conditional':add(sid,'本版本条件适配','内部记录')
                if r['fit']=='incompatible':add(sid,'本版本硬约束超限','内部记录')
                if r.get('reference_fit')=='reference_candidate':add(sid,'本版本公开参数参考','资料支持')
                if r.get('reference_fit') in ('reference_outside','reference_conflict'):add(sid,'本版本公开超限/冲突','资料支持')
    return out
def search(c,w=None,selected=(),mode='all',basis='all',q='',province='',version=None,stream_mode=False,enterprise=None):
    tags=all_tags(c,w,version)
    enterprise=enterprise or {}
    owner_by_site=defaultdict(lambda:defaultdict(set))
    for r in records(c,"SELECT DISTINCT site_id,link_role,ownership_class FROM v_market_ownership_review WHERE evidence_state='evidence_linked'"):
        owner_by_site[r['site_id']][r['link_role']].add(r['ownership_class'])
    relations={r['site_id']:r['relationship'] for r in records(w,'SELECT site_id,relationship FROM customer_relationships')} if w is not None else {}
    chosen=set(selected)
    stream_keys=defaultdict(set)
    if stream_mode:
        for r in records(c,'SELECT site_id,water_id,tag_group,tag_name,basis,supported_count,inferred_count FROM v_market_stream_tags'):
            if not has_source(r,basis):continue
            stream_keys[(r['site_id'],r['water_id'])].add(r['tag_group']+' / '+r['tag_name'])
    by_site=defaultdict(list)
    for (sid,wid),keys in stream_keys.items():by_site[sid].append((wid,keys))
    counts=defaultdict(lambda:{'supported':0,'inferred':0,'internal':0,'both':0,'count':0})
    items=[]
    for s in records(c,'SELECT site_id,name,province,city,category,subject_scope,usable_channels,seed_count,water_count,metric_count,cost_count,procurement_count,status,record_type FROM v_workbench_sales_scope ORDER BY seed_count DESC,usable_channels DESC,site_id'):
        sid=s['site_id'];a=tags[sid]
        if q and q.lower() not in (s['name']+' '+(s['category'] or '')+' '+(s['city'] or '')).lower():continue
        if province and s['province']!=province:continue
        legal=owner_by_site[sid]['legal_subject'];group=owner_by_site[sid]['group_scope']
        own=legal or group
        s.update(ownership=sorted(own),ownership_scope='法人' if legal else '集团' if group else '待核',relationship=relations.get(sid,'未标记'))
        product_tags={t['tag_name'] for t in a if t['tag_group']=='产品工艺'}
        business_tags={t['tag_name'] for t in a if t['tag_group']=='商务条件'}
        e=enterprise
        if e.get('subject') and s['subject_scope']!=e['subject']:continue
        if e.get('owner') and (bool(own) if e['owner']=='unknown' else e['owner'] not in own):continue
        if e.get('product') and e['product'] not in product_tags:continue
        if e.get('channel')=='yes' and not s['usable_channels']:continue
        if e.get('channel')=='no' and s['usable_channels']:continue
        if e.get('relationship')=='unserved' and s['relationship']=='已服务客户':continue
        if e.get('relationship') and e['relationship']!='unserved' and s['relationship']!=e['relationship']:continue
        if e.get('opportunity')=='seed' and not s['seed_count']:continue
        if e.get('opportunity')=='procurement' and not s['procurement_count']:continue
        if e.get('opportunity')=='expansion' and '扩建/技改项目' not in business_tags:continue
        if e.get('data_depth')=='water' and not s['water_count']:continue
        if e.get('data_depth')=='metric' and not s['metric_count']:continue
        if e.get('data_depth')=='cost' and not s['cost_count']:continue
        if e.get('data_depth')=='no_water' and s['water_count']:continue
        shown=[dict(t,source_label=source_label(t)) for t in a if has_source(t,basis)]
        keys={t['tag_group']+' / '+t['tag_name'] for t in shown}
        if chosen and not (chosen<=keys if mode=='all' else chosen&keys):continue
        if stream_mode and chosen:
            # Business and company-level filters stay on the site; technical filters intersect on one record.
            technical={k for k in chosen if k.split(' / ',1)[0] in ('水样类型','盐种','离子','离子组合','污染物','产生环节','现有工艺','水量级别','浓度区间','技术难点','推广方向','改造方式','经济价值','研发方向')}
            matched=[wid for wid,ks in by_site[sid] if (technical<=ks if mode=='all' else technical&ks)] if technical else []
            if technical and not matched and (mode=='all' or not ((chosen-technical)&keys)):continue
            s['matched_water_ids']=matched
        for t in shown:
            key=t['tag_group']+' / '+t['tag_name'];v=counts[key];v['count']+=1
            if t['basis']=='内部记录':v['internal']+=1
            else:
                supported=bool(t.get('supported_count',t['basis']=='资料支持'));inferred=bool(t.get('inferred_count',t['basis']=='工艺推测'))
                v['supported']+=supported;v['inferred']+=inferred;v['both']+=supported and inferred
        s['tags']=shown;items.append(s)
    sort=enterprise.get('sort')
    if sort=='water':items.sort(key=lambda s:(-s['water_count'],s['site_id']))
    elif sort=='metric':items.sort(key=lambda s:(-s['metric_count'],s['site_id']))
    elif sort=='channel':items.sort(key=lambda s:(-s['usable_channels'],s['site_id']))
    elif sort=='name':items.sort(key=lambda s:(s['name'],s['site_id']))
    facets=[dict(key=k,group=k.split(' / ',1)[0],name=k.split(' / ',1)[1],**v) for k,v in counts.items()]
    facets.sort(key=lambda x:(GROUPS.index(x['group']) if x['group'] in GROUPS else 99,-x['count'],x['name']))
    return {'total':len(items),'items':items,'facets':facets,'selected':list(selected),'groups':GROUPS}
def evidence(c,sid):
    return records(c,'SELECT a.*,w.stream,w.stage,s.url AS source_url FROM v_market_tag_evidence a LEFT JOIN wastewater w USING(water_id) LEFT JOIN sources s ON s.source_id=a.source_id WHERE a.site_id=? ORDER BY a.tag_group,a.tag_name,a.basis,a.water_id,a.assignment_id',(sid,))
def export_csv(result):
    f=io.StringIO();cols=['site_id','name','province','city','category','subject_scope','record_type','status','ownership','ownership_scope','relationship','usable_channels','water_count','metric_count','cost_count','procurement_count','matched_water_ids']+GROUPS
    writer=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');writer.writeheader()
    for s in result['items']:
        row=dict(s,ownership='；'.join(s.get('ownership',[])),matched_water_ids='；'.join(s.get('matched_water_ids',[])))
        for g in GROUPS:row[g]='；'.join(t['tag_name']+'（'+source_label(t)+'）' for t in s['tags'] if t['tag_group']==g)
        writer.writerow(row)
    return f.getvalue()
