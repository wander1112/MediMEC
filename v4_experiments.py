"""Opt-in live SUMO experiment runner. Never writes web/ or older results."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from lab import ROOT, run_case, csvwrite


def main():
    p=argparse.ArgumentParser(description='LAB ONLY: V3 live SUMO predictive handover')
    p.add_argument('--seeds', type=int, nargs='+', default=[42])
    p.add_argument('--cases', nargs='+', choices=['Assisted','Hospital outage','Cloud outage'], default=['Assisted'])
    p.add_argument('--restart-tick', type=int, default=None)
    p.add_argument('--output', type=Path, default=None)
    args=p.parse_args()
    if not os.environ.get('MEDIMEC_RECOVERY_DB','').count('{zone}') == 1:
        p.error('Set MEDIMEC_RECOVERY_DB to an isolated, fresh absolute path containing {zone}')
    output=args.output or ROOT/'v4_results'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ_%f')
    output=output.resolve()
    if output.exists():
        p.error('Output already exists: choose a new directory')
    output.mkdir(parents=True)
    source=[ROOT/'lab.py', ROOT/'v4_experiments.py', *sorted((ROOT/'edge').glob('*.py')),
            *sorted((ROOT/'mobility/sumo').glob('*'))]
    manifest=dict(lab_only=True, synthetic=True, v3_live=True, seeds=args.seeds,
                  cases=args.cases, restart_tick=args.restart_tick,
                  recovery_db_template=os.environ['MEDIMEC_RECOVERY_DB'],
                  hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in source})
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2))
    totals=[]
    try:
        for seed in args.seeds:
            for case in args.cases:
                # Fresh DB for each case: never reuse an earlier session checkpoint.
                template=os.environ['MEDIMEC_RECOVERY_DB']
                for zone in (1,2):
                    path=Path(template.format(zone=zone))
                    if path.exists():
                        raise RuntimeError(f'Journal already exists: {path}; use a fresh directory')
                    path.parent.mkdir(parents=True,exist_ok=True)
                summary,rows,frames,events,analytics=run_case(case,seed,v3_live=True,
                                                    v3_failure_tick=args.restart_tick)
                sub=output/f'{seed}_{case.replace(" ","_")}'
                sub.mkdir()
                csvwrite(sub/'telemetry.csv',rows)
                if analytics: csvwrite(sub/'analytics.csv',analytics)
                (sub/'trace.json').write_text(json.dumps(dict(summary=summary,events=events,frames=frames)))
                totals.append(summary)
                for zone in (1,2):
                    Path(template.format(zone=zone)).unlink(missing_ok=True)
        csvwrite(output/'summary.csv',totals)
    except Exception as exc:
        (output/'FAILED.txt').write_text(repr(exc))
        raise
    print('New V4 experiment output:',output)

if __name__=='__main__':main()
