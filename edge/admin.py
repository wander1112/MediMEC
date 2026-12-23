"""Explicit remote shutdown. Requires the matching operator-provided token."""
import argparse
import os
import zmq

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--endpoint',required=True)
    args=p.parse_args()
    token=os.environ.get('MEDIMEC_SHUTDOWN_TOKEN')
    if not token: p.error('MEDIMEC_SHUTDOWN_TOKEN is required')
    sock=zmq.Context.instance().socket(zmq.REQ)
    sock.setsockopt(zmq.RCVTIMEO,2000)
    sock.setsockopt(zmq.SNDTIMEO,2000)
    sock.setsockopt(zmq.LINGER,0)
    sock.connect(args.endpoint)
    try:
        sock.send_json(dict(op='stop',token=token))
        result=sock.recv_json()
        print(result)
        if result.get('ok') is not True: raise SystemExit(1)
    finally: sock.close(0)

if __name__=='__main__':main()
