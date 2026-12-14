import sqlite3, secrets, hashlib, json, time
from http.cookies import SimpleCookie
from contextlib import closing

def db(s):
    return sqlite3.connect(s.database,timeout=10)

def setup(s):
    s.sessions={}
    s.failures=[]
    with closing(db(s)) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS owner(id INTEGER PRIMARY KEY CHECK(id=1), name TEXT, salt BLOB, digest BLOB);
        CREATE TABLE IF NOT EXISTS transfers(id INTEGER PRIMARY KEY, stamp TEXT, peer TEXT, ip TEXT, direction TEXT, filename TEXT, bytes INTEGER);
        """)
        s.registered=bool(c.execute("SELECT 1 FROM owner").fetchone())

def identity(h,admin):
    cookies=SimpleCookie()
    cookies.load(h.headers.get('Cookie',''))
    token=cookies.get('ferry')
    entry=h.server.sessions.get(token.value) if token else None
    if entry and entry[0]==admin and entry[2]>time.time():
        h.sid=hashlib.sha256(token.value.encode()).hexdigest()[:24]
        return entry[1]

def enter(h,admin):
    s=h.server
    n=int(h.headers.get('Content-Length',0))
    if not 0<n<=2048:return h.send(b'',400)
    try:
        data=json.loads(h.rfile.read(n))
        name=data['name'].strip()
        password=data.get('password','').encode()
    except (ValueError,KeyError,TypeError,AttributeError):return h.send(b'',400)
    if not 1<=len(name)<=32:return h.send(b'',400)
    with s.lock:
        if not h.route()[1]:return h.gone()
        if admin:
            s.failures=[t for t in s.failures if time.time()-t<60]
            if len(s.failures)>=5:return h.send(b'',429)
            with closing(db(s)) as c:
                row=c.execute('SELECT name,salt,digest FROM owner').fetchone()
                salt=row[1] if row else secrets.token_bytes(16)
                digest=hashlib.pbkdf2_hmac('sha256',password,salt,600000)
                if row:
                    if name!=row[0] or not secrets.compare_digest(row[2],digest):
                        s.failures.append(time.time())
                        return h.send(b'',403)
                else:
                    if len(data.get('password',''))<8:return h.send(b'',400)
                    c.execute('INSERT INTO owner VALUES(1,?,?,?)',(name,salt,digest))
                    c.commit()
                s.registered=True
                s.failures.clear()
        token=secrets.token_urlsafe(32)
        s.sessions={k:v for k,v in s.sessions.items() if v[2]>time.time()}
        if not admin:
            if len(s.devices)>=64:return h.send(b'',429)
            if s.pin and not secrets.compare_digest(hashlib.sha256(password).digest(),s.pin):return h.send(b'',403)
            sid=hashlib.sha256(token.encode()).hexdigest()[:24]
            s.devices[sid]=dict(id=sid,name=name,ip=h.client_address[0],status='pending',up=True,down=True,joined=time.strftime('%H:%M:%S'),seen=int(time.time()))
        s.sessions[token]=(admin,name,time.time()+43200)
        h.cookie='ferry='+token+'; HttpOnly; SameSite=Lax; Path=/'+h.path.split('/')[1]
    h.send()

def record(h,peer,direction,files):
    with closing(db(h.server)) as c:
        c.executemany("INSERT INTO transfers(stamp,peer,ip,direction,filename,bytes) VALUES(datetime('now','localtime'),?,?,?,?,?)",
                      [(peer,h.client_address[0],direction,n,len(b)) for n,b in files])
        c.commit()

def history(s):
    with closing(db(s)) as c:
        return json.dumps(c.execute('SELECT stamp,peer,ip,direction,filename,bytes FROM transfers ORDER BY id DESC').fetchall()).encode()
