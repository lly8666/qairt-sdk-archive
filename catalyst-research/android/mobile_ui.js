
let mobileDetail=null,mobileListScroll=0;
const marketState={q:'',province:'',basis:'all',mode:'all',scope:'site',version:'',selected:new Set(),group:'盐种',page:0,site:'',enterprise:{subject:'',owner:'',product:'',channel:'',relationship:'',opportunity:'',data_depth:'',sort:''}};
const navGroups=[['home','⌂\n首页',['home']],['tags','⌕\n市场',['tags','business','tech','pools','cards','timing','review']],['capability','◇\n技术',['capability','solutions','cases','economics','scenarios']],['projects','✓\n项目',['projects','tasks','action','management']],['library','▤\n资料',['library','market']]];
function mobileNav(){const n=$('nav');n.replaceChildren();for(const [k,t,a] of navGroups)button(n,t,()=>open(k),a.includes(role)?'active':'')}
function mobileSubnav(page){const menus={projects:[['项目','projects'],['开发跟进','action'],['待办','tasks'],['管理概览','management']],capability:[['技术版本','capability'],['完整方案','solutions'],['工程案例','cases'],['经济测算','economics'],['三情景','scenarios']]};for(const menu of Object.values(menus)){if(menu.some(x=>x[1]===page)){const r=node('div',null,main,'mobile-subnav');for(const [n,k] of menu)button(r,n,()=>open(k),page===k?'active':'');break}}}
function mobileBack(){if(diagramOverlay){closeDiagram();return true}if(mobileDetail&&mobileDetail.isConnected&&mobileDetail.classList.contains('visible')){mobileDetail.classList.remove('visible');mobileDetail.parentElement.classList.remove('has-detail');marketState.site='';mobileDetail.replaceChildren();note(mobileDetail,'选择企业，查看完整技术商务档案。');return true}if(role!=='home'){open('home');return true}return false}
function mobileLink(p,title,desc,fn){const b=button(p,title,fn);node('small',desc,b);return b}
function mobileHome(){
    $('mode').textContent='离线数据库 117 · 私有工作区';
    const hero=node('section',null,main,'mobile-hero');node('div','MARKET INTELLIGENCE / 水研',hero,'eyebrow');node('h2','从水样找到下一单',hero);note(hero,'现有方案复制、成本替代、技术演进。以盐种、工艺和证据为核心筛选。');button(hero,'开始多标签筛选',()=>open('tags'));
    const k=node('div',null,main,'mobile-kpis');for(const [v,t] of [[stats.subjects,'市场主体'],[stats.water_records,'废水记录'],[17358,'企业标签']]){const b=node('div',null,k,'mobile-kpi');node('strong',v,b);node('small',t,b)}
    const f=node('div',null,main,'mobile-search'),q=node('input',null,f);q.placeholder='搜索企业、产品或城市';button(f,'搜索',()=>{marketState.q=q.value;open('tags')},'primary');q.onkeydown=e=>{if(e.key==='Enter'){marketState.q=q.value;open('tags')}};
    node('h3','业务与技术',main);const g=node('div',null,main,'mobile-actions');
    for(const [n,d,p] of [['三类客户','复制 · 降本 · 研发','pools'],['重点核实','证据、机会与采购时机','review'],['完整方案','公司案例与成本优势','solutions'],['技术版本','能力演进与市场重扫','capability'],['项目跟进','样品、小试、报价与待办','projects'],['全库资料','原始水质、工艺及证据','library']])mobileLink(g,n,d,()=>open(p));
    get('/work/tasks').then(t=>{if(role!=='home')return;const b=node('div',null,main,'panel');node('h3','今天与逾期待办',b);const a=[...t.overdue,...t.today];if(!a.length)note(b,'暂无到期任务');for(const r of a.slice(0,5))note(b,r.next_action+' · '+r.site_id);button(b,'全部待办',()=>open('tasks'))});
}
function sourceTag(p,t){const z=tag(p,t.tag_name+' · '+(t.source_label==='实例基本确定＋合理推测'?'双':t.source_label==='合理推测'?'推':t.source_label==='内部记录'?'内':'实'));if(t.source_label==='合理推测')z.classList.add('inferred');if(t.source_label==='实例基本确定＋合理推测')z.classList.add('both');return z}
async function mobileMarket(){
    node('h2','市场发现',main);note(main,'实＝实例基本确定 · 推＝合理推测 · 双＝两类依据。默认全部。');
    const quick=node('div',null,main,'row');for(const [n,p] of [['三类市场','pools'],['重点客户','cards'],['项目时机','timing'],['技术商务核实','review']])button(quick,n,()=>open(p));
    const f=node('div',null,main,'mobile-filters'),r=node('div',null,f,'mobile-search'),q=node('input',null,r);q.placeholder='企业 / 产品 / 城市';q.value=marketState.q;button(r,'搜索',()=>load(true),'primary');q.onkeydown=e=>{if(e.key==='Enter')load(true)};
    const grid=node('div',null,f,'formgrid'),basis=select(grid,'标签来源',[['all','全部'],['inferred','合理推测'],['supported','实例基本确定']]),province=select(grid,'地区',[['','全国'],...stats.provinces.map(x=>[x.province,x.province])]),scope=select(grid,'范围',[['site','企业级'],['stream','同一原始流股']]),mode=select(grid,'组合',[['all','全部满足'],['any','任一满足']]);
    const vs=await get('/work/capabilities');if(role!=='tags')return;const ver=select(f,'技术版本',[['','全部市场'],...vs.map(v=>[String(v.id),v.module+' V'+v.version])]);
    for(const [a,k] of [[basis,'basis'],[province,'province'],[scope,'scope'],[mode,'mode'],[ver,'version']])a.value=marketState[k];
    const ent=node('details',null,f,'enterprise-filters');ent.open=Object.entries(marketState.enterprise).some(([k,v])=>k!=='sort'&&v);const entTitle=node('summary','企业筛选',ent);
    const eg=node('div',null,ent,'formgrid');
    const ownersCN={private_controlled:'民企',central_state_controlled:'央企',local_state_controlled:'地方国企',foreign_controlled:'外资',mixed_control_unclear:'混合控制待核',other:'其他',unknown:'所有制待核'};
    const controls={
      subject:select(eg,'主体类型',[['','全部'],['facility_scope','生产基地 / 厂区'],['project_scope','建设 / 技改项目'],['candidate','候选主体'],['organization','集团 / 法人'],['research','研发主体'],['inactive','退出 / 停止']]),
      owner:select(eg,'企业所有制',[['','全部'],...Object.entries(ownersCN)]),
      product:select(eg,'产品 / 工艺族（含推测）',[['','全部'],...['金属盐制备/共沉淀','分子筛/载体合成','SCR催化剂制造/再生','废催化剂回收/再生','贵金属催化/湿法精炼','有机合成/配体催化','煤化工/无机催化','载体涂覆/装配','功能材料/载体','含氟化工催化','干法/机械/经营路线'].map(x=>[x,x])]),
      channel:select(eg,'公开工作入口',[['','不限'],['yes','已有工作入口'],['no','待寻找入口']]),
      relationship:select(eg,'客户关系（本机）',[['','不限'],['unserved','排除已服务'],['潜在客户','潜在客户'],['已服务客户','已服务客户'],['合作伙伴','合作伙伴'],['暂缓','暂缓'],['未标记','未标记']]),
      opportunity:select(eg,'开发时机',[['','不限'],['seed','历史重点客户'],['expansion','扩建 / 技改线索'],['procurement','采购历史 / 计划']]),
      data_depth:select(eg,'资料深度',[['','不限'],['water','有废水记录'],['metric','有水质指标'],['cost','有经济费用'],['no_water','无废水记录']]),
      sort:select(eg,'排序',[['','重点与渠道优先'],['water','废水记录最多'],['metric','水质指标最多'],['channel','工作入口最多'],['name','企业名称']])
    };
    for(const [k,a] of Object.entries(controls))a.value=marketState.enterprise[k]||'';
    note(ent,'企业条件同时满足，不受标签 AND/OR 或来源档影响。所有制优先法人、其次集团；采购为历史或计划线索。');
    button(ent,'重置企业条件',()=>{for(const a of Object.values(controls))a.value='';load(true)});
    const chips=node('div',null,f,'row'),facetArea=node('details',null,f);facetArea.open=false;node('summary','选择盐种 / 水样 / 工艺等标签',facetArea);const groups=node('div',null,facetArea),choices=node('div',null,facetArea,'row facets');
    const status=node('div',null,main,'row'),split=node('div',null,main,'market-split'),list=node('section',null,split,'market-list'),detail=node('section',null,split,'market-detail');mobileDetail=detail;note(detail,'选择企业，查看完整技术商务档案。');
    let options=[],data=null,active=null,seq=0;
    function params(){const p=new URLSearchParams({q:marketState.q,province:marketState.province,basis:marketState.basis,mode:marketState.mode,scope:marketState.scope,version:marketState.version,...marketState.enterprise});for(const k of marketState.selected)p.append('tag',k);return p}
    async function load(reset=false){
        const n=++seq;Object.assign(marketState,{q:q.value,province:province.value,basis:basis.value,mode:mode.value,scope:scope.value,version:ver.value});for(const [k,a] of Object.entries(controls))marketState.enterprise[k]=a.value;entTitle.textContent='企业筛选 · '+Object.entries(marketState.enterprise).filter(([k,v])=>k!=='sort'&&v).length+' 项';if(reset){marketState.page=0;marketState.site='';split.classList.remove('has-detail');detail.classList.remove('visible');detail.replaceChildren();note(detail,'选择企业，查看完整技术商务档案。');}
        const p=params();status.replaceChildren();note(status,'筛选中…');
        try{const z=await get('/work/tag-search',p);if(n!==seq||role!=='tags')return;data=z;
            const all=await get('/work/tag-search',{version:ver.value,basis:basis.value});if(n!==seq||role!=='tags')return;options=all.facets;
            chips.replaceChildren();for(const k of marketState.selected)button(chips,k.split(' / ')[1]+' ×',()=>{marketState.selected.delete(k);load(true)},'active');if(marketState.selected.size)button(chips,'清空',()=>{marketState.selected.clear();load(true)});
            groups.replaceChildren();const g=select(groups,'标签类别',data.groups.map(x=>[x,x]));g.value=marketState.group;g.onchange=()=>{marketState.group=g.value;renderFacets()};function renderFacets(){choices.replaceChildren();for(const t of options.filter(x=>x.group===g.value)){const count=data.facets.find(x=>x.key===t.key)?.count||0;button(choices,t.name+' · '+count+'（实 '+t.supported+' / 推 '+t.inferred+'）',()=>{marketState.selected.has(t.key)?marketState.selected.delete(t.key):marketState.selected.add(t.key);load(true)},marketState.selected.has(t.key)?'active':'')}}renderFacets();
            status.replaceChildren();node('strong',data.total+' 个主体',status);button(status,'导出当前筛选',()=>exportMobile('/work/tag-export?'+p,'市场筛选.csv'));render();
        }catch(e){status.textContent=e.message}
    }
    function render(){list.replaceChildren();const start=marketState.page*25;for(const s of data.items.slice(start,start+25)){const b=node('article',null,list,'market-card');if(s.site_id===marketState.site)b.classList.add('selected');node('h3',s.name,b);note(b,[s.province,s.category,s.water_count+'条废水','公开入口 '+s.usable_channels,(s.ownership||[]).map(x=>ownersCN[x]||x).join('、')+(s.ownership?.length?'（'+s.ownership_scope+'）':'所有制待核'),s.relationship].filter(Boolean).join(' · '));const relevant=s.tags.filter(t=>marketState.selected.has(t.tag_group+' / '+t.tag_name)),base=s.tags.filter(t=>['盐种','水样类型','推广阶段','版本匹配'].includes(t.tag_group));const unique=new Map([...relevant,...base].map(t=>[t.tag_group+' / '+t.tag_name,t]));for(const t of [...unique.values()].slice(0,9))sourceTag(b,t);if(s.matched_water_ids?.length)note(b,'同股命中 '+s.matched_water_ids.join('、'));b.tabIndex=0;b.setAttribute('role','button');b.onclick=()=>openCustomer(s,b);b.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openCustomer(s,b)}}}
        if(!data.total)node('div','没有符合条件的主体，尝试取消一个标签或企业条件。',list,'empty');
        const pag=node('div',null,list,'row');const prev=button(pag,'上一页',()=>{marketState.page--;render();list.scrollTop=0});prev.disabled=marketState.page===0;node('span',(data.total?start+1:0)+'–'+Math.min(start+25,data.total)+' / '+data.total,pag,'page-counter');const next=button(pag,'下一页',()=>{marketState.page++;render();list.scrollTop=0});next.disabled=start+25>=data.total;
    }
    async function openCustomer(s,b){marketState.site=s.site_id;list.querySelectorAll('.selected').forEach(x=>x.classList.remove('selected'));b.classList.add('selected');split.classList.add('has-detail');detail.classList.add('visible');detail.replaceChildren();button(detail,'‹ 返回市场列表',()=>mobileBack(),'detail-back');const content=node('div',null,detail);await show(s.site_id,content);detail.scrollTop=0;if(innerWidth<600)window.scrollTo(0,0)}
    for(const a of [basis,province,scope,mode,ver,...Object.values(controls)])a.onchange=()=>load(true);await load();
}
function exportMobile(path,name){if(window.WaterAndroid)WaterAndroid.exportFile(path,name);else{const a=node('a',null,document.body);a.href=path;a.download=name;a.click();a.remove()}}
const tableLabels={sites:'企业与项目主体',sources:'公开证据来源',site_sources:'企业证据映射',capacity:'产品及产能',wastewater:'废水原始记录',projects:'建设及技改项目',water_metrics:'全部水质指标',water_economics:'费用与收益',process_diagrams:'全部工艺图（含历史）',process_diagram_evidence:'工艺图证据',membrane_units:'膜设备',membrane_reviews:'膜技术审查',membrane_retrofits:'膜改造分析',business_contacts:'公开联系渠道',market_tag_assignments:'所有标签依据',v_market_subject_tags:'企业多标签',v_market_stream_tags:'流股多标签',v_market_tag_evidence:'标签有效来源',market_procurement_observations:'采购观察',market_ownership_observations:'所有制观察',market_entities:'标准化主体',market_salt_chemistry:'盐种与离子组成',market_salt_route_rules:'生产路线推测规则',evidence_notes:'研究证据笔记'};
const columnLabels={site_id:'主体编号',water_id:'废水编号',source_id:'来源编号',name:'名称',stream:'流股',stage:'阶段',flow:'水量',flow_unit:'单位',flow_basis:'水量口径',pollutants:'水质',process:'工艺',destination:'去向',residuals:'残余物',notes:'备注',point:'测点',metric:'指标',value_num:'数值',value_text:'原文数值',unit:'单位',result_kind:'结果类型',period:'时期',url:'来源链接',title:'标题',document_date:'文献日期',tag_group:'标签类别',tag_name:'标签',basis:'原来源',effective_basis:'有效来源',reason:'依据',province:'省份',city:'城市',category:'产品类别'};
async function mobileCatalog(parent=main,sid='',initial=''){
    const box=node('section',null,parent,'mobile-catalog');node('h2',sid?'客户完整资料':'全库原始资料',box);note(box,'全部表与视图均可分页查看；不是截取的客户摘要。公开资料的外部原文链接需联网查看。');
    if(!sid){const b=node('div',null,box,'panel');node('h3','私有工作区',b);note(b,'客户关系、工程案例、技术版本、项目和成本只保存在手机内。换机或升级前导出备份。');button(b,'导出备份',()=>window.WaterAndroid?WaterAndroid.backup():exportMobile('/mobile/backup','workspace.sqlite'));button(b,'导入已有工作区',()=>window.WaterAndroid?WaterAndroid.restore():note(b,'请在Android APK中使用导入功能'));button(b,'市场与统计',()=>open('market'))}
    const tables=await get('/mobile/catalog'),f=node('div',null,box,'panel'),table=select(f,'资料表（'+tables.length+'）',tables.sort((a,b)=>(tableLabels[a.name]?0:1)-(tableLabels[b.name]?0:1)||a.name.localeCompare(b.name)).map(x=>[x.name,(tableLabels[x.name]||x.name)+' · '+(x.type==='view'?'视图':'原表')]));table.value=initial||(sid?'wastewater':'sites');const q=field(f,'在此表内搜索','任意字段关键词'),out=node('div',null,box);let offset=0;
    async function load(reset=false){if(reset)offset=0;out.replaceChildren();note(out,'读取中…');try{const a=await get('/mobile/table',{name:table.value,id:sid,q:q.value,offset,limit:25});out.replaceChildren();note(out,(tableLabels[table.value]||table.value)+' · 共 '+a.total+' 行'+(a.scope?' · '+a.scope:''));for(const x of a.items){const b=node('div',null,out,'panel');for(const k of a.columns){const v=x[k];if(v===null||v==='')continue;const d=node('div',null,b);node('strong',(columnLabels[k]||k)+'：',d);if(k==='url'||k==='source_url')linkValue(d,'原文',String(v));else node('span',String(v),d)}}const r=node('div',null,out,'row'),p=button(r,'上一页',()=>{offset-=25;load()});p.disabled=offset===0;node('span',(offset+1)+'–'+Math.min(offset+25,a.total)+' / '+a.total,r);const n=button(r,'下一页',()=>{offset+=25;load()});n.disabled=offset+25>=a.total}catch(e){out.textContent=e.message}}
    button(f,'查询',()=>load(true),'primary');table.onchange=()=>load(true);q.onkeydown=e=>{if(e.key==='Enter')load(true)};await load(true);
}
document.addEventListener('click',e=>{const a=e.target.closest('a');if(!a||!window.WaterAndroid)return;if(a.download&&a.href.startsWith(location.origin+'/')){e.preventDefault();WaterAndroid.exportFile(a.href.slice(location.origin.length),a.download)}else if(/^https?:\/\//.test(a.href)&&!a.href.startsWith(location.origin+'/')){e.preventDefault();WaterAndroid.source(a.href)}});

async function mobileCustomerTags(parent,sid){
    const d=await get('/work/detail',{id:sid});
    note(parent,'全量企业标签；实=实例基本确定，推=合理推测，双=双来源。');
    const groups=new Map();for(const t of d.tags||[]){if(!groups.has(t.tag_group))groups.set(t.tag_group,[]);groups.get(t.tag_group).push(t)}
    for(const [g,a] of groups){const b=node('div',null,parent,'panel');node('h3',g,b);for(const t of a){t.source_label=t.supported_count&&t.inferred_count?'实例基本确定＋合理推测':t.inferred_count?'合理推测':'实例基本确定';sourceTag(b,t)}}
    button(parent,'查看全部标签原始依据',()=>{const p=node('div',null,parent);mobileCatalog(p,sid,'v_market_tag_evidence')});
}

let diagramOverlay=null,diagramClose=null;
function closeDiagram(){if(diagramClose)diagramClose()}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&diagramOverlay){e.preventDefault();closeDiagram()}});
function mobileGraph(parent,g){
    const shell=node('section',null,parent,'diagram-shell'),bar=node('div',null,shell,'diagram-toolbar');
    const view=node('div',null,shell,'diagram-viewport'),canvas=node('div',null,view,'diagram-canvas');
    drawGraph(canvas,g);
    const svg=canvas.querySelector('svg'),size=svg.viewBox.baseVal,W=size.width,H=size.height;
    canvas.replaceChildren(svg);svg.style.cssText='display:block;width:'+W+'px;height:'+H+'px;max-width:none;max-height:none;pointer-events:none';
    canvas.style.width=W+'px';canvas.style.height=H+'px';
    let scale=1,x=0,y=0,fitMode=true,oldWidth=0,oldHeight=0,ready=false;
    const pointers=new Map();
    const label=node('span','',bar,'diagram-scale');
    function dims(){return [view.clientWidth,view.clientHeight]}
    function fitScale(){const [w,h]=dims();return Math.min((w-18)/W,(h-18)/H,1)}
    function paint(){canvas.style.transform='translate('+x+'px,'+y+'px) scale('+scale+')';label.textContent=Math.round(scale*100)+'%'}
    function fit(){const [w,h]=dims();if(w<20||h<20)return;scale=fitScale();x=(w-W*scale)/2;y=(h-H*scale)/2;fitMode=true;oldWidth=w;oldHeight=h;ready=true;paint()}
    function zoom(factor,cx,cy){const [w,h]=dims();if(!ready)return;const next=Math.max(fitScale()*.5,Math.min(Math.max(4,fitScale()*12),scale*factor)),r=next/scale;cx=cx??w/2;cy=cy??h/2;x=cx-(cx-x)*r;y=cy-(cy-y)*r;scale=next;fitMode=false;paint()}
    function relative(e){const r=view.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top}}
    function gesture(){const a=[...pointers.values()];if(a.length>=2)return {x:(a[0].x+a[1].x)/2,y:(a[0].y+a[1].y)/2,d:Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)};return a[0]}
    view.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;pointers.set(e.pointerId,relative(e));view.setPointerCapture(e.pointerId);e.preventDefault()});
    view.addEventListener('pointermove',e=>{if(!pointers.has(e.pointerId))return;const before=gesture();pointers.set(e.pointerId,relative(e));const after=gesture();if(before.d&&after.d)zoom(after.d/before.d,before.x,before.y);x+=after.x-before.x;y+=after.y-before.y;fitMode=false;paint()});
    for(const name of ['pointerup','pointercancel','lostpointercapture'])view.addEventListener(name,e=>pointers.delete(e.pointerId));
    view.addEventListener('wheel',e=>{e.preventDefault();const p=relative(e);zoom(Math.exp(-e.deltaY*.002),p.x,p.y)},{passive:false});
    view.addEventListener('dblclick',e=>{const p=relative(e);zoom(1.7,p.x,p.y)});
    button(bar,'−',()=>zoom(1/1.35)).setAttribute('aria-label','缩小流程图');
    button(bar,'＋',()=>zoom(1.35)).setAttribute('aria-label','放大流程图');
    button(bar,'适应窗口',fit);
    const full=button(bar,'全屏',()=>{if(diagramOverlay)closeDiagram();else expand()},'primary');
    node('small','双指缩放 · 单指拖动 · 双击放大',shell,'diagram-help');
    if(g.unparsed?.length)note(parent,'有 '+g.unparsed.length+' 行未转换，请查看原图文本。');
    function expand(){
        const anchor=document.createComment('diagram-position');shell.before(anchor);
        const saved={scale,x,y,fitMode,oldWidth,oldHeight};
        const overlay=node('div',null,document.body,'diagram-fullscreen');overlay.setAttribute('role','dialog');overlay.setAttribute('aria-label','全屏工艺流程图');
        const title=node('div',null,overlay,'diagram-full-title');node('strong','工艺流程图',title);button(title,'关闭 ×',closeDiagram);
        overlay.appendChild(shell);diagramOverlay=overlay;full.textContent='退出全屏';document.body.classList.add('diagram-open');fit();
        diagramClose=()=>{anchor.replaceWith(shell);overlay.remove();diagramOverlay=null;diagramClose=null;document.body.classList.remove('diagram-open');full.textContent='全屏';scale=saved.scale;x=saved.x;y=saved.y;fitMode=saved.fitMode;oldWidth=saved.oldWidth;oldHeight=saved.oldHeight;paint();if(fitMode)fit()};
    }
    const observer=new ResizeObserver(()=>{const [w,h]=dims();if(w<20||h<20)return;if(!ready||fitMode){fit();return}if(w!==oldWidth||h!==oldHeight){x+=(w-oldWidth)/2;y+=(h-oldHeight)/2;oldWidth=w;oldHeight=h;paint()}});
    observer.observe(view);requestAnimationFrame(fit);
}
