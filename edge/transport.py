"""Local or explicit remote ZeroMQ endpoints; no implicit public discovery."""
import multiprocessing as mp
import os
import zmq
from .services import serve

class Node:
    def __init__(self, zone):
        endpoint = os.getenv(f'MEDIMEC_ZONE{zone}_ENDPOINT', '').strip()
        self.zone = zone
        self.process = None
        if endpoint:
            if not endpoint.startswith('tcp://'):
                raise ValueError('Only explicit tcp:// endpoints supported')
            self.endpoint = endpoint
        else:
            parent, child = mp.Pipe(False)
            self.process = mp.Process(target=serve, args=(zone,child), daemon=True)
            self.process.start()
            child.close()
            if not parent.poll(12):
                self.process.terminate()
                raise TimeoutError('MEC startup timeout')
            self.endpoint = 'tcp://127.0.0.1:'+str(parent.recv())
            parent.close()
        self.socket = zmq.Context.instance().socket(zmq.REQ)
        self.socket.setsockopt(zmq.RCVTIMEO, 4000)
        self.socket.setsockopt(zmq.SNDTIMEO, 4000)
        self.socket.setsockopt(zmq.LINGER, 0)
        self.socket.connect(self.endpoint)

    def ask(self, op, **fields):
        try:
            self.socket.send_json(dict(op=op, **fields))
            result = self.socket.recv_json()
        except zmq.ZMQError as exc:
            self.socket.close(0)
            self.socket = zmq.Context.instance().socket(zmq.REQ)
            self.socket.setsockopt(zmq.RCVTIMEO, 4000)
            self.socket.setsockopt(zmq.SNDTIMEO, 4000)
            self.socket.setsockopt(zmq.LINGER, 0)
            self.socket.connect(self.endpoint)
            raise TimeoutError(f'Edge endpoint {self.endpoint} unavailable') from exc
        if 'error' in result and op != 'probe':
            raise RuntimeError(result)
        return result

    def health(self):
        return self.ask('health')

    def close(self):
        if self.process is not None and self.process.is_alive():
            try:
                self.ask('stop')
            except (zmq.ZMQError, TimeoutError):
                self.process.terminate()
        self.socket.close(0)
        if self.process is not None:
            self.process.join(3)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join()
