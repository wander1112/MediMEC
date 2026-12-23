import json
import os
import socket
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from edge.services import Worker,serve
from edge.transport import Node
from led.bridge import State,make_handler
from led.publisher import convert,publish

class Increment(unittest.TestCase):
    def test_worker_health_and_fencing(self):
        w=Worker(1)
        self.assertEqual(w.handle({'op':'health'})['stage'],'empty')
        self.assertEqual(w.handle({'op':'start','session':'S'}),{'started':True})
        self.assertEqual(w.handle({'op':'update','session':'S','epoch':2})['error'],'stale owner')
        self.assertEqual(w.handle({'op':'health'})['stage'],'active')

    def test_local_health(self):
        with patch.dict(os.environ,{'MEDIMEC_ZONE1_ENDPOINT':''}):
            n=Node(1)
            try: self.assertEqual(n.health()['zone'],1)
            finally: n.close()

    def test_remote_worker_shutdown_auth_and_identity(self):
        import multiprocessing as mp
        parent,child=mp.Pipe(False)
        proc=mp.Process(target=serve,args=(2,child),kwargs={'shutdown_token':'secret'})
        proc.start();child.close()
        self.assertTrue(parent.poll(5))
        port=parent.recv();parent.close()
        endpoint=f'tcp://127.0.0.1:{port}'
        try:
            with patch.dict(os.environ,{'MEDIMEC_ZONE2_ENDPOINT':endpoint}):
                n=Node(2)
                try:
                    self.assertIsNone(n.process)
                    self.assertEqual(n.health()['zone'],2)
                    with self.assertRaises(RuntimeError): n.ask('stop',token='wrong')
                    self.assertEqual(n.health()['stage'],'empty')
                    self.assertTrue(n.ask('stop',token='secret')['ok'])
                finally: n.close()
        finally:
            proc.join(3)
            if proc.is_alive(): proc.terminate();proc.join()
        self.assertEqual(proc.exitcode,0)

    def test_remote_timeout_recovery(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        with patch.dict(os.environ,{'MEDIMEC_ZONE1_ENDPOINT':f'tcp://127.0.0.1:{port}'}):
            n=Node(1)
            n.socket.setsockopt(__import__('zmq').RCVTIMEO,100)
            try:
                with self.assertRaises(TimeoutError):n.health()
                self.assertIsNone(n.process)
            finally:n.close()

    def test_led_stale_and_invalid(self):
        now=[0.0]
        state=State(timeout=2,clock=lambda:now[0])
        self.assertEqual(state.read()['colors'],['red','red'])
        state.publish(['green','yellow'])
        self.assertTrue(state.read()['fresh'])
        now[0]=2.1
        self.assertEqual(state.read()['colors'],['red','red'])
        with self.assertRaises(ValueError):state.publish(['blue','green'])
        self.assertEqual(convert(['Gr','yr']),['green','yellow'])

    def test_bridge_auth_publish_and_stale(self):
        now=[0.0];state=State(timeout=2,clock=lambda:now[0])
        server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(state,'secret'))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}'
        try:
            def post(token,colors):
                request=Request(url+'/publish',data=json.dumps({'colors':colors}).encode(),
                                headers={'X-Lab-Token':token},method='POST')
                return urlopen(request,timeout=1)
            with self.assertRaises(HTTPError) as err:post('wrong',['green','red'])
            self.assertEqual(err.exception.code,403)
            with self.assertRaises(HTTPError) as err:post('secret',['purple','red'])
            self.assertEqual(err.exception.code,400)
            post('secret',['green','red']).close()
            self.assertEqual(json.load(urlopen(url+'/state'))['colors'],['green','red'])
            now[0]=3
            self.assertEqual(json.load(urlopen(url+'/state'))['colors'],['red','red'])
            with patch.dict(os.environ,{'MEDIMEC_LED_ENABLED':'1','MEDIMEC_LED_URL':url,'MEDIMEC_LED_TOKEN':'secret'}):
                self.assertTrue(publish(['yr','Gr']))
            self.assertEqual(state.read()['colors'],['yellow','green'])
        finally:server.shutdown();server.server_close();thread.join(2)

    def test_disabled_led(self):
        with patch.dict(os.environ,{'MEDIMEC_LED_ENABLED':'0'}):
            self.assertFalse(publish(['Gr','Gr']))

if __name__=='__main__':unittest.main()
