"""Serve room chat updates on the same port as the HTTP application."""
import sys, json, select
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'vendor'/'ws'))
from wsproto import WSConnection, ConnectionType
from wsproto.events import AcceptConnection, Request, CloseConnection, Ping, TextMessage
from wsproto.utilities import RemoteProtocolError, LocalProtocolError
import accounts

def stream(h):
    s=h.server
    if h.headers.get('Origin')!='http://'+h.headers.get('Host','') or h.headers.get('Upgrade','').lower()!='websocket':
        return h.send(b'',403)
    with s.lock:
        admin,valid,_=h.route()
        if not valid or not accounts.identity(h,admin):return h.send(b'',403)
        if not admin and s.devices.get(h.sid,{}).get('status')!='ok':return h.send(b'',403)
    ws=WSConnection(ConnectionType.SERVER)
    h.close_connection=True
    sock=h.connection
    sock.settimeout(8)
    try:
        ws.initiate_upgrade_connection([(k.encode(),v.encode()) for k,v in h.headers.items()],h.path)
        if not any(isinstance(e,Request) for e in ws.events()):return
        sock.sendall(ws.send(AcceptConnection()))
        last=None
        while True:
            with s.lock:
                if not h.route()[1] or not accounts.identity(h,admin) or (not admin and s.devices.get(h.sid,{}).get('status')!='ok'):
                    sock.sendall(ws.send(CloseConnection(code=1000)))
                    return
                chat=s.chat
            if last is not chat:
                sock.sendall(ws.send(TextMessage(data=json.dumps(chat,ensure_ascii=False))))
                last=chat
            if select.select([sock],[],[],0.15)[0]:
                data=sock.recv(4096)
                if not data:return
                ws.receive_data(data)
                for event in ws.events():
                    if isinstance(event,Ping):sock.sendall(ws.send(event.response()))
                    elif isinstance(event,CloseConnection):
                        sock.sendall(ws.send(event.response()))
                        return
                    else:return
    except (OSError,RemoteProtocolError,LocalProtocolError,ValueError):return

