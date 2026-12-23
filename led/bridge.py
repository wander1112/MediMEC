"""Opt-in tabletop LED bridge. No traffic controller protocols or physical outputs."""
import argparse
import hmac
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SAFE = ('red','red')
VALID = {'red','yellow','green'}

class State:
    def __init__(self, timeout=2.0, clock=time.monotonic):
        self.timeout=timeout
        self.clock=clock
        self.last=None
        self.values=SAFE
        self.lock=threading.Lock()

    def publish(self, colors):
        if not isinstance(colors,(list,tuple)) or len(colors)!=2 or any(c not in VALID for c in colors):
            raise ValueError('Expected exactly two red/yellow/green states')
        with self.lock:
            self.values=tuple(colors)
            self.last=self.clock()

    def read(self):
        with self.lock:
            fresh=self.last is not None and self.clock()-self.last<=self.timeout
            return dict(enabled=True,fresh=fresh,colors=list(self.values if fresh else SAFE))

def make_handler(state, token):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path!='/state': return self.reply(404,{'error':'not found'})
            self.reply(200,state.read())
        def do_POST(self):
            if self.path!='/publish': return self.reply(404,{'error':'not found'})
            if not hmac.compare_digest(self.headers.get('X-Lab-Token',''),token):
                return self.reply(403,{'error':'forbidden'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if size<1 or size>256: raise ValueError('invalid length')
                colors=json.loads(self.rfile.read(size))['colors']
                state.publish(colors)
            except (ValueError,KeyError,TypeError,UnicodeError):
                return self.reply(400,{'error':'invalid payload'})
            self.reply(200,{'ok':True})
        def reply(self,status,payload):
            data=json.dumps(payload).encode()
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def log_message(self,*args): pass
    return Handler

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--bind',default='127.0.0.1')
    p.add_argument('--port',type=int,default=8765)
    args=p.parse_args()
    import ipaddress
    ip=ipaddress.ip_address(args.bind)
    if not (ip.is_private or ip.is_loopback): p.error('Private IP or loopback required')
    if os.environ.get('MEDIMEC_LED_ENABLED')!='1': p.error('LED demo disabled; explicitly set MEDIMEC_LED_ENABLED=1')
    token=os.environ.get('MEDIMEC_LED_TOKEN','')
    if len(token)<16: p.error('Set MEDIMEC_LED_TOKEN (16+ characters)')
    with ThreadingHTTPServer((args.bind,args.port),make_handler(State(),token)) as server:
        print('Synthetic tabletop LED bridge started; stale/unavailable = both red',flush=True)
        server.serve_forever()

if __name__=='__main__':main()
