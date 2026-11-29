"""Local Android service: existing workbench backend, plus complete read-only data catalogue."""
import json,sqlite3,threading,secrets,io,csv
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import workbench,workspace
from app import connect,rows
from contextlib import closing
from http.cookies import SimpleCookie
server=None
root=None
db=None
private=None
def quote(s):return '"'+s.replace('"','""')+'"'
def catalog(c):
    return rows(c,"SELECT name,type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY type,name")
def table_rows(c,name,sid='',q='',offset=0,limit=25):
    if name not in {r['name'] for r in catalog(c)}:raise ValueError('数据表不存在')
    cols=[r['name'] for r in rows(c,'PRAGMA table_info('+quote(name)+')')]
    wh=[];args=[]
    if sid:
        if 'site_id' in cols:wh.append('site_id=?');args.append(sid)
        elif 'anchor_site_id' in cols:wh.append('anchor_site_id=?');args.append(sid)
        elif 'source_id' in cols:wh.append('source_id IN (SELECT source_id FROM site_sources WHERE site_id=?)');args.append(sid)
        elif 'review_id' in cols:wh.append('review_id IN (SELECT review_id FROM membrane_reviews WHERE site_id=?)');args.append(sid)
        elif 'diagram_id' in cols:wh.append('diagram_id IN (SELECT diagram_id FROM process_diagrams WHERE site_id=?)');args.append(sid)
        elif 'water_id' in cols:wh.append('water_id IN (SELECT water_id FROM wastewater WHERE site_id=?)');args.append(sid)
        else:return {'columns':cols,'total':0,'items':[],'scope':'该表无直接客户键；可在全库浏览'}
    if q:
        wh.append('('+' OR '.join('instr(lower(CAST('+quote(k)+' AS TEXT)),lower(?))>0' for k in cols)+')');args.extend([q]*len(cols))
    where=' WHERE '+' AND '.join(wh) if wh else ''
    sql=' FROM '+quote(name)+where
    n=c.execute('SELECT count(*)'+sql,args).fetchone()[0]
    return {'columns':cols,'total':n,'items':rows(c,'SELECT *'+sql+' LIMIT ? OFFSET ?',args+[min(100,max(1,limit)),max(0,offset)])}
def backup():
    out= root/'workspace-export.sqlite'
    with closing(sqlite3.connect(private)) as a,closing(sqlite3.connect(out)) as b:a.backup(b)
    return out
def restore(path):
    with closing(sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True)) as src:
        if src.execute('PRAGMA quick_check').fetchone()[0]!='ok' or not {'capabilities','followups','stream_observations'}<={r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}:raise ValueError('不是有效的私有工作区数据库')
        with closing(sqlite3.connect(private)) as old,closing(sqlite3.connect(root/'workspace-before-import.sqlite')) as bak:old.backup(bak)
        with closing(sqlite3.connect(private)) as dest:src.backup(dest)
    with closing(workspace.open_workspace(private)):pass
def start(directory,token):
    global root,db,private,server
    if server:server.shutdown();server.server_close()
    root=Path(directory);db=root/'catalyst-117.sqlite';private=root/'private'/'workspace.sqlite'
    workbench.ROOT=root
    # Android's embedded package and application data share the sandbox root.
    workspace.workspace_root=lambda:root/'embedded-code'
    with closing(workspace.open_workspace(private)):pass
    Base=workbench.make_handler(db,private)
    class Mobile(Base):
        def allowed(self):
            cookie=SimpleCookie()
            try:cookie.load(self.headers.get('Cookie',''))
            except Exception:return False
            return super().allowed() and 'water_session' in cookie and secrets.compare_digest(cookie['water_session'].value,token)
        def do_GET(self):
            if not self.allowed():return self.answer({'error':'local session required'},403)
            u=urlsplit(self.path);p=parse_qs(u.query);get=lambda k,d='':p.get(k,[d])[0]
            if not u.path.startswith('/mobile/'):return super().do_GET()
            try:
                if u.path=='/mobile/backup':return self.send(200,backup().read_bytes(),'application/octet-stream')
                with closing(connect(db)) as c:
                    if u.path=='/mobile/catalog':return self.answer(catalog(c))
                    if u.path=='/mobile/table':return self.answer(table_rows(c,get('name'),get('id'),get('q'),int(get('offset','0')),int(get('limit','25'))))
                return self.answer({'error':'not found'},404)
            except (ValueError,sqlite3.Error) as e:return self.answer({'error':str(e)},400)
        def log_message(self,*a):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Mobile)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server.server_port
