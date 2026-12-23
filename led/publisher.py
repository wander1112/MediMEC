"""Explicit opt-in feed from recorded SUMO signal state to tabletop mock/bridge."""
import json
import os
from urllib.request import Request, urlopen

MAP={'G':'green','g':'green','y':'yellow','r':'red'}

def convert(lights):
    if len(lights)!=2 or any(not x or x[0] not in MAP for x in lights):
        raise ValueError('Unsupported SUMO light state')
    return [MAP[x[0]] for x in lights]

def publish(lights):
    if os.getenv('MEDIMEC_LED_ENABLED')!='1': return False
    url=os.environ.get('MEDIMEC_LED_URL')
    token=os.environ.get('MEDIMEC_LED_TOKEN')
    if not url or not token: raise RuntimeError('LED enabled but URL/token missing')
    # No external destinations; operator must explicitly opt in and configure bridge.
    from urllib.parse import urlsplit
    import ipaddress
    target=urlsplit(url)
    if target.scheme!='http' or not target.hostname:
        raise ValueError('LED URL must be http on a private numeric IP')
    ip=ipaddress.ip_address(target.hostname)
    if not (ip.is_private or ip.is_loopback): raise ValueError('LED bridge must use private IP')
    request=Request(url.rstrip('/')+'/publish',data=json.dumps({'colors':convert(lights)}).encode(),
                    headers={'Content-Type':'application/json','X-Lab-Token':token},method='POST')
    try:
        with urlopen(request,timeout=.35) as reply:
            return reply.status==200
    except OSError:
        return False  # bridge times out independently to both red
