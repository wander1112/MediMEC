"""Opt-in synthetic handover exercise against configured private-LAN workers."""
import argparse
import json
import sys
from .recovery import predict_crossing, transfer
from .transport import Node


def main():
    p=argparse.ArgumentParser(description='LAB ONLY: synthetic v3 handover, no signal or clinical controls')
    p.add_argument('--session',required=True,help='Unique new session identifier for this run')
    p.add_argument('--x',type=float,default=320)
    p.add_argument('--speed',type=float,default=10)
    p.add_argument('--boundary',type=float,default=400)
    p.add_argument('--horizon',type=float,default=12)
    args=p.parse_args()
    eta=predict_crossing(args.x,args.speed,args.boundary,args.horizon)
    if eta is None:
        print(json.dumps({'prediction':'outside horizon','handover':False}))
        return 0
    a=Node(1);b=Node(2)
    try:
        print(json.dumps({'eta_s':eta,'start':a.ask('v3_start',session=args.session,epoch=1)}))
        print(json.dumps({'update':a.ask('v3_update',session=args.session,epoch=1,seq=0,
                                          payload={'synthetic_x':args.x,'synthetic_speed':args.speed})}))
        result=transfer(a,b,args.session,1)
        print(json.dumps({'transfer':result,'old_owner':a.ask('v3_status',session=args.session),
                          'new_owner':b.ask('v3_status',session=args.session)}))
        print(json.dumps({'post_transfer_update':b.ask('v3_update',session=args.session,epoch=2,
                                                        seq=1,payload={'synthetic_x':args.boundary})}))
        return 0
    finally:
        a.close();b.close()

if __name__=='__main__':sys.exit(main())
