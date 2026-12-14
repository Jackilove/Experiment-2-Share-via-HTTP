"""Isolated protocol tests. No production database or network interface."""
import unittest, tempfile, http.client, json, hashlib, time
from pathlib import Path
import app

class System(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s=app.start('127.0.0.1',Path(tmp.name)/'test.sqlite3')
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)
        self.cookies={}
        self.a=self.s.key
        self.call(self.a,'enter',dict(name='Demo',password='test-only-password'))
        self.call(self.a,'open',dict(pin='12345',cap=1,minutes=1))
        self.g=self.s.room
        self.call(self.g,'enter',dict(name='phone',password='wrong'),403)
        self.call(self.g,'enter',dict(name='phone',password='12345'))
        self.call(self.g,'chat',dict(text='wait'),403)
        self.dev=next(iter(self.s.devices))
        self.toggle('ok')

    def call(self,who,path,data=None,expected=200,offset=0):
        c=http.client.HTTPConnection(self.s.host,timeout=5)
        body=data if isinstance(data,bytes) else json.dumps(data).encode() if data is not None else None
        c.request('GET' if data is None else 'POST','/'+who+'/'+path,body,{'Cookie':self.cookies.get(who,''),'X-Transfer':'1','X-Offset':str(offset)})
        r=c.getresponse()
        if r.getheader('Set-Cookie'):self.cookies[who]=r.getheader('Set-Cookie').split(';')[0]
        b=r.read()
        c.close()
        self.assertEqual(r.status,expected,path)
        return b

    def toggle(self,action):
        self.call(self.a,'device',dict(id=self.dev,action=action))

    def test_resume(self):
        b=b'a'*1048576+b'last'
        d={'name':'resume.bin','size':len(b),'hash':hashlib.sha256(b).hexdigest()}
        self.assertEqual(self.call(self.g,'begin',d),b'0')
        self.call(self.g,'chunk',b[:-4])
        self.assertEqual(self.call(self.g,'begin',d),b'1048576')
        self.call(self.g,'chunk',b'last',409)
        self.call(self.g,'chunk',b'last',offset=1048576)
        self.call(self.g,'finish',{})
        key=next(iter(self.s.inbox))
        self.assertEqual(self.call(self.a,key),b)
        self.call(self.a,'save',dict(id=key))
        self.call(self.a,'clear',{})
        self.assertEqual(self.call(self.a,key),b)
        self.call(self.g,'vault',None,403 if not self.s.devices[self.dev]['down'] else 404)
        self.call(self.a,'trash',dict(id=key))
        self.call(self.a,'erase',dict(id=key))
        self.call(self.a,key,None,404)

    def test_limits(self):
        d={'name':'check.txt','size':3,'hash':hashlib.sha256(b'abc').hexdigest()}
        self.call(self.a,'begin',d)
        self.call(self.a,'chunk',b'bad')
        self.call(self.a,'finish',{},422)
        self.assertFalse(self.s.outbox)
        self.call(self.a,'begin',d)
        self.call(self.a,'chunk',b'abc')
        self.call(self.a,'finish',{})
        key=next(iter(self.s.outbox))
        self.toggle('down')
        self.call(self.g,key,None,403)
        self.toggle('down')
        self.assertEqual(self.call(self.g,key),b'abc')
        self.call(self.g,key,None,429)
        self.toggle('up')
        self.call(self.g,'begin',d,403)
        self.toggle('up')
        self.call(self.g,'begin',d)
        self.call(self.g,'cancel',{})
        self.assertFalse(self.s.parts)
        self.toggle('blocked')
        self.call(self.g,'chat',{'text':'no'},403)
        self.s.deadline=time.time()-1
        self.call(self.g,'state',None,404)
        self.assertFalse(self.s.outbox)

if __name__=='__main__':unittest.main()

