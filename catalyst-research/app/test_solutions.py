"""B0010: complete solution, distinct stream replication, costs and dated market events."""
import sys,tempfile,json,threading,urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from app import connect
from workspace import open_workspace,save_capability,workspace_root
from projects import set_relationship
from solutions import save_solution,solutions,scan,customer_queue,compare_cost,timing,scale_reference,COSTS,upgrades
from workbench import make_handler
db=sys.argv[1]
with connect(db) as c:
    assert workspace_root('/tmp/downloads/trial/app/workspace.py')==Path('/tmp/downloads/trial')
    assert any(r['site_id']=='CN0261' and '2027' in r['status'] for r in timing(c))
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'private.sqlite'
        with open_workspace(path) as w:
            v=save_capability(w,{'module':'SYNTHETIC','directions':['high_salt','evaporation'],'constraints':[{'parameter':'COD','unit':'mg/L','max':100000}]})
            set_relationship(w,c,{'site_id':'CN0015','relationship':'已服务客户','notes':'SYNTHETIC TEST'})
            p={'directions':['high_salt','evaporation','reuse'],'salts':['硝酸钠'],'existing_processes':['蒸发结晶'],'stages':['SYNTHETIC PRETREATMENT','SYNTHETIC MEMBRANE'],'parameters':[],'scale':{'min':10,'max':100,'unit':'m3/h'},'performance':{'electricity_kwh':2},'cost':{'components':{k:1 for k in COSTS},'complete':True,'boundary':'same','period':'2026','unit':'m3/a'}}
            i=save_solution(w,c,{'title':'SYNTHETIC','site_id':'CN0015','capability_id':v['id'],'profile':p})['id']
            r=scan(w,c,i);q=customer_queue(r)
            assert len(r)==len({(x['site_id'],x['water_id']) for x in r}) and len(q)==len({x['site_id'] for x in r})
            assert any(x['water_id']=='W013-001' and '硝酸钠' in x['salt_overlap'] and x['scale_reference']['state']=='within_reference' for x in r)
            assert any(x['site_id']=='CN0015' and x['route']=='served' for x in r)
            assert any('蒸发结晶' in x['process_overlap'] for x in r)
            assert scale_reference({'flow':50,'flow_unit':'m³/h','stream':'共享站','quantity_class':'capacity_or_storage'},p['scale'])['state']=='scope_review'
            assert compare_cost(p,{'old':10,'volume':1000,'boundary':'same','period':'2026','unit':'m3/a','extra_net_recovery':100})['annual_saving']==2100
            assert compare_cost(p,{'old':10,'volume':1000,'boundary':'different','period':'2026','unit':'m3/a'})['state']=='unknown'
            assert compare_cost({'cost':{'complete':False}}, {})['state']=='unknown'
            assert save_solution(w,c,{'id':i,'title':'SYNTHETIC edited','profile':p})['id']==i
            assert len(solutions(w))==1
            print('B0010 synthetic scan unique streams',len(r),'subjects',len(q),'salt references',sum(bool(x['salt_overlap']) for x in r),'process references',sum(bool(x['process_overlap']) for x in r))
        srv=ThreadingHTTPServer(('127.0.0.1',0),make_handler(db,path));t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            url='http://127.0.0.1:'+str(srv.server_port)
            assert json.load(urllib.request.urlopen(url+'/work/solutions',timeout=30))[0]['title']=='SYNTHETIC edited'
            assert '硝酸钠' in json.load(urllib.request.urlopen(url+'/work/solution-options',timeout=30))['salts']
            assert json.load(urllib.request.urlopen(url+'/work/timing?id=CN0261',timeout=30))
        finally:srv.shutdown();srv.server_close();t.join()
print('B0010 solution replication regression PASS')
