"""Read the existing changelog; no invented historical releases."""
import re
from .paths import DOCS_DIR


def version_tuple(value):
    match = re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', value)
    if not match: raise ValueError('Versiune invalidă: '+str(value))
    return tuple(map(int, match.groups()))


def history(path=None):
    text = (path or DOCS_DIR/'CHANGELOG.md').read_text(encoding='utf-8')
    entries = []
    for section in re.split(r'(?m)^## ', text)[1:]:
        heading, _, body = section.partition('\n')
        match = re.match(r'(\d+\.\d+\.\d+)\s+[—–-]\s+(\d{4}-\d\d-\d\d)', heading)
        if match: entries.append(dict(version=match[1], date=match[2], body=body.strip()))
    return sorted(entries, key=lambda e: version_tuple(e['version']), reverse=True)


def release_notes(version, path=None):
    for entry in history(path):
        if entry['version'] == version:
            return '# Signal Studio '+version+'\n\n'+entry['date']+'\n\n'+entry['body']+'\n'
    raise ValueError('Lipsește intrarea din CHANGELOG pentru '+version)
