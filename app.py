import accounts
import secrets, socket, json, threading, webbrowser, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from email.parser import BytesParser
from email.policy import default
from urllib.parse import quote

ROOT=Path(__file__).parent
LIMIT=50*1024**2

def addresses():
    ips=['127.0.0.1']
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',80))
            ips.insert(0,s.getsockname()[0])
    except OSError: pass
    try: ips.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError: pass
    return list(dict.fromkeys(ips))

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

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

    def route(self):
        s=self.server
        base,_,tail=self.path[1:].partition('/')
        admin=base==s.key and self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==s.host
        return admin,admin or bool(s.room and base==s.room),tail

    def gone(self):
        self.send('<meta charset=utf-8><meta name=viewport content="width=device-width"><h2>404 · 连接已结束，请重新扫码</h2>'.encode(),404)

    def do_GET(self):
        if self.path in ['/vendor/lucide.min.js','/vendor/qrcode.js']:
            return self.send((ROOT/self.path[1:]).read_bytes(),mime='text/javascript')
        s=self.server
        with s.lock:
            admin,valid,tail=self.route()
            if not valid:return self.gone()
            peer=accounts.identity(self,admin)
            if not peer:
                if tail:return self.send(b'',401)
                cfg=json.dumps(dict(admin=admin,registered=s.registered))
                return self.send((ROOT/'login.html').read_text('utf-8-sig').replace('CONFIG_HERE',cfg).encode())
            if admin and tail=='history':return self.send(accounts.history(s),mime='application/json')
            if not tail:
                config=dict(admin=admin,ips=addresses() if admin else [])
                page=(ROOT/'index.html').read_text('utf-8-sig').replace('CONFIG_HERE',json.dumps(config))
                return self.send(page.encode())
            if tail=='state':
                def manifest(box):return [[k,n,len(b)] for k,(n,b) in box.items()]
                obj=dict(user=peer,room=s.room,outbox=manifest(s.outbox),inbox=manifest(s.inbox) if admin else [])
                return self.send(json.dumps(obj).encode(),mime='application/json')
            file=(s.inbox if admin else s.outbox).get(tail)
        if file:
            self.send(file[1],name=file[0])
            if not admin:accounts.record(self,peer,'发出',[file])
            return
        self.gone()

    def do_POST(self):
        s=self.server
        admin,valid,tail=self.route()
        if not valid or self.headers.get('X-Transfer')!='1':return self.send(b'',403)
        if tail=='enter':return accounts.enter(self,admin)
        peer=accounts.identity(self,admin)
        if not peer:return self.send(b'',401)
        if admin and tail=='logout':
            with s.lock:
                s.sessions.clear()
                s.room=''
                s.inbox={};s.outbox={}
            return self.send()
        if tail in ('open','stop','clear') and admin:
            with s.lock:
                if tail=='clear':s.inbox={}
                elif tail=='stop':s.room='';s.inbox={};s.outbox={}
                elif not s.room:s.room=secrets.token_urlsafe(20)
            return self.send()
        if tail!='upload' or not s.room:return self.send(b'',403)
        room=s.room
        size=int(self.headers.get('Content-Length',0))
        if not 0<size<=LIMIT+1024**2:return self.send(b'',413)
        content=self.headers.get('Content-Type','')
        if not content.startswith('multipart/form-data;'):return self.send(b'',400)
        if not s.slots.acquire(False):return self.send(b'',429)
        try:
            self.connection.settimeout(60)
            raw=self.rfile.read(size)
            if len(raw)!=size:return self.send(b'',400)
            msg=BytesParser(policy=default).parsebytes(('Content-Type: '+content+'\r\n\r\n').encode()+raw)
            files={}
            for part in msg.iter_parts():
                name=re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',part.get_filename() or '')
                if name and not part.is_multipart():
                    files[secrets.token_hex(12)]=(name,part.get_payload(decode=True))
            if not files or msg.defects:return self.send(b'',400)
            with s.lock:
                if s.room!=room:return self.gone()
                batch=files if admin else {**s.inbox,**files}
                if len(batch)>100 or sum(len(b) for n,b in batch.values())>LIMIT:return self.send(b'',413)
                if admin:s.outbox=batch
                else:
                    accounts.record(self,peer,'收到',files.values())
                    s.inbox=batch
            self.send()
        finally:s.slots.release()

def start(bind='0.0.0.0',database=ROOT/'ferry.sqlite3'):
    s=ThreadingHTTPServer((bind,0),Handler)
    s.database=database
    accounts.setup(s)
    s.host='127.0.0.1:'+str(s.server_port)
    s.key=secrets.token_urlsafe(24)
    s.room=''
    s.lock=threading.Lock()
    s.slots=threading.BoundedSemaphore(2)
    s.inbox={};s.outbox={}
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return s

if __name__=='__main__':
    server=start()
    url='http://'+server.host+'/'+server.key
    print('Local control only:',url)
    webbrowser.open(url)
    try:threading.Event().wait()
    except KeyboardInterrupt:server.shutdown()

