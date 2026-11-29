from pathlib import Path
import shutil,sys
root=Path(__file__).resolve().parent
src=root.parent/'app'
assets=root/'app/src/main/assets';py=root/'app/src/main/python'
assets.mkdir(parents=True,exist_ok=True);py.mkdir(parents=True,exist_ok=True)
for p in src.glob('*.py'):
    if not p.name.startswith('test_'):shutil.copy2(p,py/p.name)
shutil.copy2(root/'mobile_server.py',py/'mobile_server.py')
shutil.copy2(sys.argv[1],assets/'catalyst.sqlite')
h=(src/'workbench.html').read_text()
h=h.replace('</style>',(root/'mobile.css').read_text()+'\n</style>',1)
h=h.replace('工业废水 · 技术商务工作台','水研 · 市场工作台',1)
h=h.replace("role=page;serial++;nav();main.replaceChildren();","role=page;serial++;mobileDetail=null;mobileNav();main.replaceChildren();mobileSubnav(page);window.scrollTo(0,0);")
h=h.replace("if(page==='home')return homePage();","if(page==='home')return mobileHome();if(page==='library')return mobileCatalog();")
h=h.replace("if(page==='tags')return tagsPage();","if(page==='tags')return mobileMarket();")
h=h.replace("tab('证据',()=>showRows(panel,x.sources", "tab('全部标签',()=>mobileCustomerTags(panel,siteId));tab('全部资料',()=>mobileCatalog(panel,siteId));tab('证据',()=>showRows(panel,x.sources")
h=h.replace("tab('水质测点',async()=>{const m=await get('/api/metrics',{id:siteId,limit:100,offset:0});if(n!==serial)return;note(panel,'水质指标 '+m.total+' 条，最多显示100条。');showRows(panel,m.items,['point','metric','value_num','value_text','unit','result_kind','period','source_id'])});","tab('水质测点',()=>mobileCatalog(panel,siteId).then(()=>{const s=panel.querySelector('select');s.value='water_metrics';s.dispatchEvent(new Event('change'))}));")
h=h.replace("node('strong',k+'：',l)","node('strong',(columnLabels[k]||k)+'：',l)")
h=h.replace("drawGraph(body,r.graph);","mobileGraph(body,r.graph);")
assert "mobileGraph(body,r.graph)" in h
h=h.replace("</script></html>",(root/'mobile_ui.js').read_text()+"\n</script></html>")
assert 'return mobileMarket()' in h and "tab('全部资料'" in h
(assets/'workbench.html').write_text(h)
