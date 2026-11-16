"""Validate release version/history and write the notes used by GitHub Releases."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from signalstudio.version import __version__
from signalstudio.release_history import history,release_notes,version_tuple

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--notes');parser.add_argument('--tag')
    args=parser.parse_args()
    if args.tag and args.tag!='v'+__version__:raise ValueError('Tag-ul nu coincide cu version.py.')
    entries=history();versions=[e['version'] for e in entries]
    if len(versions)!=len(set(versions)):raise ValueError('Versiuni duplicate în CHANGELOG.')
    if not entries or entries[0]['version']!=__version__:raise ValueError('Prima intrare CHANGELOG trebuie să fie versiunea curentă.')
    notes=release_notes(__version__)
    if args.notes:Path(args.notes).write_text(notes,encoding='utf-8')
    print(__version__)

if __name__=='__main__':main()
