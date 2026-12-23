"""OPTIONAL MicroPython ESP32 tabletop LEDs; never wire to roadside equipment.
Copy to ESP32 as main.py ONLY after editing Wi-Fi and bridge values.
"""
import network
import socket
import time
from machine import Pin

WIFI_SSID='REPLACE_WITH_PRIVATE_LAB_WIFI'
WIFI_PASSWORD='REPLACE_WITH_PASSWORD'
BRIDGE_IP='192.168.1.10'  # numeric private LAN IP; change before use
BRIDGE_PORT=8765
PINS=((16,17,18),(19,21,22))  # (red,yellow,green) for junctions 1,2
outputs=[[Pin(n,Pin.OUT,value=0) for n in row] for row in PINS]

def show(colors):
    for row,color in zip(outputs,colors):
        for pin,kind in zip(row,('red','yellow','green')):
            pin.value(int(color==kind))

show(('red','red'))
sta=network.WLAN(network.STA_IF)
sta.active(True)
sta.connect(WIFI_SSID,WIFI_PASSWORD)
while True:
    try:
        if not sta.isconnected():
            show(('red','red'))
            sta.connect(WIFI_SSID,WIFI_PASSWORD)
            time.sleep(.5)
            continue
        sock=socket.socket()
        sock.settimeout(.6)
        try:
            sock.connect((BRIDGE_IP,BRIDGE_PORT))
            sock.send(b'GET /state HTTP/1.0\r\nHost: tabletop\r\nConnection: close\r\n\r\n')
            data=b''
            while True:
                part=sock.recv(256)
                if not part: break
                data+=part
                if len(data)>2048: raise ValueError('oversized reply')
            import json
            obj=json.loads(data.split(b'\r\n\r\n',1)[1])
            colors=obj['colors']
            if not obj.get('fresh') or len(colors)!=2 or any(c not in ('red','yellow','green') for c in colors):
                raise ValueError('stale or invalid')
            show(colors)
        finally:
            sock.close()
    except Exception:
        show(('red','red'))
    time.sleep(.2)
