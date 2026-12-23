"""Probe configured endpoints without mutating session state."""
import argparse
import json
import os
import sys
from .transport import Node

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zones',nargs='+',type=int,default=[0,1,2])
    p.add_argument('--require-remote',action='store_true')
    args=p.parse_args()
    failed=False
    for zone in args.zones:
        endpoint=os.getenv(f'MEDIMEC_ZONE{zone}_ENDPOINT')
        if args.require_remote and not endpoint:
            print(json.dumps(dict(zone=zone,error='endpoint not configured')))
            failed=True
            continue
        node=None
        try:
            node=Node(zone)
            response=node.health()
            if response.get('zone')!=zone or not response.get('ok'):
                raise RuntimeError('unexpected worker identity')
            print(json.dumps(dict(endpoint=endpoint or 'local child',**response)))
        except Exception as exc:
            failed=True
            print(json.dumps(dict(zone=zone,error=str(exc))))
        finally:
            if node: node.close()
    return int(failed)

if __name__=='__main__':
    sys.exit(main())
