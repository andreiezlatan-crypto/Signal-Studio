"""Offline English help articles sourced from the shipped user guide."""
from .paths import DOCS_DIR
from pathlib import Path
import re
from .localization import tr
from .characteristics_panel import GROUPS


def articles(article_type,controls):
    text=(DOCS_DIR/'USER_GUIDE.en.md').read_text(encoding='utf-8')
    sections=re.split(r'^## ',text,flags=re.MULTILINE)[1:]
    guides=[article_type(section.split('\n',1)[0],section.split('\n',1)[1].strip(),'User guide') for section in sections]
    measurements=[article_type(tr(title),tr(body),'Measurements') for rows in GROUPS.values() for _,title,body in rows]
    return guides+[article_type(tr(title),tr(body),'Controls') for title,body in controls.values()]+measurements
