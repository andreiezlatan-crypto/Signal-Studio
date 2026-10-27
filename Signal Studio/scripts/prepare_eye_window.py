"""Crop native eye columns without changing time scale or voltage amplitude."""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from signalstudio.analysis_core import load_signal
from signalstudio.eye_window import suggest_window, crop_eye


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('destination',type=Path)
    parser.add_argument('--xmin-ns',type=float);parser.add_argument('--xmax-ns',type=float)
    parser.add_argument('--keep-time',action='store_true');args=parser.parse_args()
    if (args.xmin_ns is None)!=(args.xmax_ns is None):parser.error('Supply both --xmin-ns and --xmax-ns, or neither for detection.')
    data=load_signal(args.source,kind='eye')
    bounds=suggest_window(data) if args.xmin_ns is None else dict(xmin_s=args.xmin_ns*1e-9,xmax_s=args.xmax_ns*1e-9)
    result=crop_eye(data,args.destination,xmin_s=bounds['xmin_s'],xmax_s=bounds['xmax_s'],centre_zero=not args.keep_time)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
