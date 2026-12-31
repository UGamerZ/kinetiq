"""Isolated Linux/glibc allocator sensitivity diagnostic, never a release rate."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import sys

measure = run_path('sustained/measure.py')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('binary', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--seconds', type=float, default=3)
parser.add_argument('--warmup', type=float, default=0.5)
parser.add_argument('--runs', type=int, default=4)
parser.add_argument('--bytes', nargs='+', type=int, choices=[64, 1024, 16384], default=[16384, 1024, 64])
args = parser.parse_args()
variable = 'MALLOC_TRIM_THRESHOLD_'
if platform.libc_ver()[0] != "glibc" or any(k in os.environ for k in [variable, 'GLIBC_TUNABLES','LD_PRELOAD']):
    sys.exit('Expected glibc with default allocator settings')
if os.environ.get('BLOOD_THREADS') != "2" or len(os.sched_getaffinity(0)) != 2:
    sys.exit('Use BLOOD_THREADS=2 and taskset to select two available CPUs')
if args.runs <= 0 or args.runs % 4 or len(args.bytes) != len(set(args.bytes)):
    sys.exit('Use multiples of four rotations and distinct sizes')
args.before = args.original = None
args.warmup_ms, args.duration_ms = round(args.warmup * 1000), round(args.seconds * 1000)
args.binary = args.binary.resolve(strict=True)
args.output.mkdir(parents=True, exist_ok=False)
meta = measure['metadata'](args)
meta.update(libc=platform.libc_ver(), setting=variable, threshold=8*1024*1024,
            script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(args.output/'environment.json').write_text(json.dumps(meta,indent=2)+'\n')
modes = [('core','default'),('raw','8MiB'),('raw','default'),('core','8MiB')]
rows = []
with (args.output/'samples.csv').open('x',newline='') as stream:
    for size in args.bytes:
        for i in range(args.runs):
            k = i % 4
            for engine, setting in modes[k:]+modes[:k]:
                if setting=='8MiB':
                    os.environ[variable] = str(meta['threshold'])
                else:
                    os.environ.pop(variable,None)
                row = measure['measure'](args, size, engine, i+1)
                row['trim'] = setting
                if not rows:
                    writer=csv.DictWriter(stream, fieldnames=list(row),lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
                stream.flush()
                rows.append(row)
        for engine, setting in modes:
            a=[r for r in rows if (r['payload_bytes'],r['engine'],r['trim'])==(size,engine,setting)]
            print(size,engine,setting,*(median(r[key] for r in a) for key in
                      ('deliveries_s','e2e_p99_ns','peak_rss_bytes','voluntary_cs')),flush=True)
os.environ.pop(variable,None)
if meta['source_sha256'] != measure['sources']() or meta['binary_sha256'] != hashlib.sha256(args.binary.read_bytes()).hexdigest():
    sys.exit('Inputs changed during measurements')
