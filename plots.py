"""Generate a standalone measured chart using only the standard library."""
from statistics import mean
from pathlib import Path
import csv

def chart(rows,folder):
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="750" viewBox="0 0 1060 750">',
         '<rect width="1060" height="750" fill="#f2f6f8"/>',
         '<g font-family="Segoe UI,Arial" fill="#143144"><text x="40" y="52" font-size="27" font-weight="700">MediMEC   /   Corridor experiment</text>',
         '<text x="40" y="82" font-size="17">Mean of '+str(len(rows)//5)+' paired runs per condition. Simulation seconds and measured worker milliseconds are separate.</text>']
    for i,(title,field,names) in enumerate([
        ('Journey duration (simulation s)','trip_s',['Baseline','FCFS load']),
        ('Stopped time (simulation s)','stopped_s',['Baseline','FCFS load']),
        ('Queue wait during bursts (wall ms)','burst_wait_ms',['FCFS load','Assisted']),
        ('Missed 5 ms worker deadlines per run','missed',['FCFS load','Assisted']),
        ('Hospital ACK time (simulation s)','ack_s',['Assisted','Hospital outage']),
        ('Peak analytics backlog (messages)','max_cloud_queue',['Assisted','Cloud outage'])]):
        x,y=40+500*(i%2),112+198*(i//2)
        vals=[mean(float(r[field]) for r in rows if r['name']==n) for n in names]
        svg.append(f'<rect x="{x}" y="{y}" width="478" height="178" rx="12" fill="white"/><text x="{x+18}" y="{y+36}" font-size="19" font-weight="700">{title}</text>')
        for j,(n,v) in enumerate(zip(names,vals)):
            z=y+82+48*j
            color=['#58728a','#007d71'][j]
            svg.append(f'<text x="{x+18}" y="{z}" font-size="16">{n}</text><rect x="{x+150}" y="{z-16}" width="{226*v/(max(vals) or 1)}" height="20" fill="{color}"/><text x="{x+457}" y="{z}" text-anchor="end" font-size="16">{v:.3f}</text>')
    svg.append('<text x="40" y="726" font-size="15">FCFS load enables signal priority with FCFS. Assisted uses the priority queue. Each panel has its own scale.</text></g></svg>')
    file=folder/'measurements.svg'
    file.write_text(''.join(svg),encoding='utf8')
    (Path(__file__).parent/'web/measurements.svg').write_bytes(file.read_bytes())

