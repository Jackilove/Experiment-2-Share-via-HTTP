import livechat, accounts, time, hashlib, secrets, json, threading, webbrowser, socket, re
from pathlib import Path
from urllib.parse import quote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing

ROOT=Path(__file__).parent
LIMIT=256*1024**2
def addresses():
    ips=['127.0.0.1']
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(('192.0.2.1',80))
            ips.insert(0,sock.getsockname()[0])
        ips.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:pass
    return list(dict.fromkeys(ips))

def reset(s):
    s.room=''
    s.devices={}
    s.chat=[]
    s.inbox={}
    s.outbox={}
    s.parts={}
    s.used=0
    s.sessions={k:v for k,v in s.sessions.items() if v[0]}

def expire(s):
    if s.room and time.time()>=s.deadline:reset(s)

def manifest(box):
    return [[k,n,len(b),digest] for k,(n,b,digest) in box.items()]

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,body=b'',status=200,name=None,mime='text/html; charset=utf-8'):
        self.send_response(status)
        if hasattr(self,'cookie'):self.send_header('Set-Cookie',self.cookie)
        if name:
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(name,safe=''))
            mime='application/octet-stream'
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def result(self,obj):
        self.send(json.dumps(obj).encode(),mime='application/json')
    def gone(self):self.send('<meta charset=utf-8>连接已结束，请重新扫码'.encode(),404)
    def route(self):
        s=self.server
        expire(s)
        base,_,tail=self.path[1:].partition('/')
        admin=base==s.key and self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==s.host
        return admin,admin or bool(s.room and base==s.room),tail
    def do_GET(self):
        s=self.server
        if self.path.endswith('/live'):return livechat.stream(self)
        if self.path in ['/vendor/'+x+'.js' for x in ['lucide.min','qrcode','sha256.min','echarts.min']]:
            return self.send((ROOT/self.path[1:]).read_bytes(),mime='text/javascript')
        with s.lock:
            admin,valid,t=self.route()
            if not valid:return self.gone()
            peer=accounts.identity(self,admin)
            if not t:
                cfg=dict(admin=admin,registered=s.registered,ips=addresses() if admin else [],protected=bool(s.pin) and not admin)
                page='index.html' if peer else 'login.html'
                return self.send((ROOT/page).read_text('utf-8-sig').replace('CONFIG_HERE',json.dumps(cfg)).encode())
            if not peer:return self.send(b'',401)
            dev=s.devices.get(self.sid,{})
            if not admin:dev['seen']=int(time.time())
            if t=='state':
                if not admin and dev.get('status')!='ok':return self.result(dict(wait=dev.get('status','blocked')))
                return self.result(dict(user=peer,prefs=s.prefs if admin and not self.headers.get('X-Ready') else {},room=s.room,chat=None if self.headers.get('X-Live')=='yes' else s.chat,devices=list(s.devices.values()) if admin else [],
                    outbox=manifest(s.outbox) if admin or dev['down'] else [],inbox=manifest(s.inbox) if admin else [],
                    upload=admin or dev['up'],until=s.deadline if s.room else 0,used=s.used,cap=s.cap))
            if admin and t=='history':return self.send(accounts.history(s),mime='application/json')
            if admin and t=='vault':
                with closing(accounts.db(s)) as c:
                    return self.result(c.execute('SELECT id,name,length(data),digest,star,trash FROM vault ORDER BY rowid DESC').fetchall())
            if admin:
                f=s.inbox.get(t) or s.outbox.get(t)
                if not f:
                    with closing(accounts.db(s)) as c:f=c.execute('SELECT name,data,digest FROM vault WHERE id=?',(t,)).fetchone()
            else:
                if dev.get('status')!='ok' or not dev['down']:return self.send(b'',403)
                f=s.outbox.get(t)
                if f and s.cap and s.used>=s.cap:return self.send(b'',429)
                if f:s.used+=1
            if not f:return self.gone()
        self.send(f[1],name=f[0])
        if not admin:accounts.record(self,peer,'发出',[f[:2]])

    def do_POST(self):
        try:self.process()
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):self.send(b'',400)
    def process(self):
        s=self.server
        if self.headers.get('X-Transfer')!='1':return self.send(b'',403)
        with s.lock:
            admin,valid,t=self.route()
            if not valid:return self.gone()
        if t=='enter':return accounts.enter(self,admin)
        n=int(self.headers.get('Content-Length',0))
        if not 0<=n<=1048576:return self.send(b'',413)
        self.connection.settimeout(45)
        raw=self.rfile.read(n)
        if len(raw)!=n:return self.send(b'',400)
        d=json.loads(raw) if raw and t!='chunk' else {}
        with s.lock:
            if not self.route()[1]:return self.gone()
            peer=accounts.identity(self,admin)
            if not peer:return self.send(b'',401)
            dev=s.devices.get(self.sid,{})
            if not admin and dev.get('status')!='ok':return self.send(b'',403)
            if admin:
                if t=='prefs':
                    with closing(accounts.db(s)) as c:
                        c.execute('INSERT OR REPLACE INTO settings VALUES(1,?)',(json.dumps(d),))
                        c.commit()
                    s.prefs=d
                    return self.send()
                if t=='logout':
                    reset(s);s.sessions.clear()
                    return self.send()
                if t=='stop':
                    reset(s)
                    return self.send()
                if t=='open':
                    if not s.room:
                        minutes=int(d.get('minutes',60))
                        cap=int(d.get('cap',0))
                        if not 1<=minutes<=1440 or not 0<=cap<=9999:return self.send(b'',400)
                        s.cap=cap
                        s.pin=hashlib.sha256(d['pin'].encode()).digest() if d.get('pin') else None
                        s.deadline=time.time()+minutes*60
                        s.room=secrets.token_urlsafe(22)
                    return self.send()
                if t=='clear':
                    s.inbox={}
                    return self.send()
                if t=='device':
                    target=s.devices[d['id']]
                    action=d['action']
                    if action in ['ok','blocked']:target['status']=action
                    elif action in ['up','down']:target[action]=not target[action]
                    return self.send()
                if t in ['save','star','trash','erase']:
                    key=d['id']
                    with closing(accounts.db(s)) as c:
                        if t=='save':
                            name,b,digest=(s.inbox.get(key) or s.outbox[key])
                            c.execute('INSERT OR IGNORE INTO vault VALUES(?,?,?,?,0,0)',(key,name,b,digest))
                        elif t=='erase':c.execute('DELETE FROM vault WHERE id=? AND trash=1',(key,))
                        else:c.execute(f'UPDATE vault SET {t}=1-{t} WHERE id=?',(key,))
                        c.commit()
                    return self.send()
            if not s.room:return self.gone()
            if t=='chat':
                msg=d['text'].strip()
                if not 1<=len(msg)<=2000:return self.send(b'',400)
                s.chat=(s.chat+[[peer,time.strftime('%H:%M:%S'),msg,admin]])[-100:]
                return self.send()
            if not admin and not dev['up']:return self.send(b'',403)
            key=self.sid
            if t=='cancel':
                s.parts.pop(key,None)
                return self.send()
            if t=='begin':
                size=int(d['size'])
                name=re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',d['name'])[:220]
                if not name or not 0<=size<=LIMIT or not re.fullmatch('[0-9a-f]{64}',d['hash']):return self.send(b'',400)
                part=s.parts.get(key)
                meta=(name,size,d['hash'])
                if not part or part[0]!=meta:s.parts[key]=(meta,bytearray())
                return self.result(len(s.parts[key][1]))
            meta,buf=s.parts[key]
            name,size,digest=meta
            if t=='chunk':
                if len(buf)!=int(self.headers['X-Offset']) or len(buf)+n>size:return self.send(b'',409)
                if sum(len(x[1]) for x in s.parts.values())+n>LIMIT:return self.send(b'',413)
                buf.extend(raw)
                return self.send()
            if t!='finish':return self.send(b'',400)
            if len(buf)!=size or hashlib.sha256(buf).hexdigest()!=digest:
                del s.parts[key]
                return self.send(b'',422)
            box=s.outbox if admin else s.inbox
            if admin and d.get('replace'):box={}
            if len(box)>=100 or size+sum(len(x[1]) for x in box.values())>LIMIT:return self.send(b'',413)
            data=bytes(buf)
            del s.parts[key]
            box[secrets.token_hex(16)]=(name,data,digest)
            if admin:s.outbox=box
            else:accounts.record(self,peer,'收到',[(name,data)])
            self.send()

def start(bind='0.0.0.0',database=ROOT/'ferry.sqlite3'):
    s=ThreadingHTTPServer((bind,0),Handler)
    s.database=database
    accounts.setup(s)
    with closing(accounts.db(s)) as c:
        c.execute('CREATE TABLE IF NOT EXISTS vault(id TEXT PRIMARY KEY,name TEXT,data BLOB,digest TEXT,star INTEGER,trash INTEGER)')
        c.execute('CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,value TEXT)')
        row=c.execute('SELECT value FROM settings WHERE id=1').fetchone()
        s.prefs=json.loads(row[0]) if row else {}
    s.host='127.0.0.1:'+str(s.server_port)
    s.key=secrets.token_urlsafe(24)
    s.lock=threading.RLock()
    s.pin=None
    s.cap=0
    reset(s)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return s

if __name__=='__main__':
    server=start()
    url='http://'+server.host+'/'+server.key
    print('Local control only:',url)
    webbrowser.open(url)
    try:
        while True:
            time.sleep(1)
            with server.lock:expire(server)
    except KeyboardInterrupt:server.shutdown()
