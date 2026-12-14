import secrets, socket, json, html, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from email.parser import BytesParser
from email.policy import default
from urllib.parse import quote

def addresses():
    return sorted({'127.0.0.1', *socket.gethostbyname_ex(socket.gethostname())[2]})

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def send(self,body,status=200,name=None):
        self.send_response(status)
        if name:
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(name,safe=''))
        self.send_header('Content-Type','application/octet-stream' if name else 'text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def admin(self):
        return self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==self.server.host and self.path==self.server.key

    def do_GET(self):
        if self.admin():
            page=Path(__file__).with_name('index.html').read_text('utf-8-sig')
            return self.send(page.replace('IPS_HERE',json.dumps(addresses())).encode())
        path,files=self.server.batch
        if files and self.path==path:
            rows=''.join(f'<a download href="{path}/{i}">{html.escape(n)}　 ·　 {len(b):,} B　 ↓</a>' for i,(n,b) in enumerate(files))
            return self.send(('<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{background:#eff5f4;color:#143644;font:18px Microsoft YaHei;margin:10% auto;width:85%;max-width:720px}a{display:block;background:white;padding:22px;margin:12px 0;color:#007660;border-radius:14px;overflow-wrap:anywhere}</style>SHARE VIA HTTP　 /　 RECEIVE<h1>接收文件</h1>点击文件名下载到本机。'+rows).encode())
        for i,(name,data) in enumerate(files):
            if self.path==f'{path}/{i}':return self.send(data,name=name)
        self.send('<meta charset=utf-8><h1>404 · 分享已停止或链接无效</h1>'.encode(),404)

    def do_POST(self):
        if not self.admin() or self.headers.get('X-Local')!='1':return self.send(b'',403)
        size=int(self.headers.get('Content-Length',0))
        if not size:
            self.server.batch=('',[])
            return self.send(b'')
        if size>52*1024**2:return self.send(b'',413)
        msg=BytesParser(policy=default).parsebytes(('Content-Type: '+self.headers['Content-Type']+'\r\n\r\n').encode()+self.rfile.read(size))
        files=[(p.get_filename(),p.get_payload(decode=True)) for p in msg.iter_parts() if p.get_filename()]
        if not files:return self.send(b'',400)
        path='/s/'+secrets.token_urlsafe(18)
        self.server.batch=(path,files)
        self.send(path.encode())

def start(bind='0.0.0.0'):
    s=ThreadingHTTPServer((bind,0),Handler)
    s.host='127.0.0.1:'+str(s.server_port)
    s.key='/manage/'+secrets.token_urlsafe(24)
    s.batch=('',[])
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return s

if __name__=='__main__':
    server=start()
    url='http://'+server.host+server.key
    print('Local control only:',url)
    webbrowser.open(url)
    try:threading.Event().wait()
    except KeyboardInterrupt:server.shutdown()

