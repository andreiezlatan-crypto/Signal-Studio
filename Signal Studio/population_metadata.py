"""CSV-bound eye settings for automatic, reproducible reimport."""
from pathlib import Path
import hashlib
import json
import math
import os
import tempfile


def metadata_path(path):
    return Path(path).with_suffix(".population.json")


def csv_digest(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def save_metadata(path,settings):
    target=metadata_path(path);temporary=None
    payload=dict(schema="signal-studio-eye-population",version=1,csv_sha256=csv_digest(path),settings=settings)
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=target.parent,prefix=".eye_settings_",suffix=".tmp",delete=False) as f:
            temporary=Path(f.name);json.dump(payload,f,indent=2,ensure_ascii=False)
        os.replace(temporary,target);temporary=None
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    return str(target)


def read_metadata(path):
    target=metadata_path(path)
    if not target.is_file():return None
    try:
        if target.stat().st_size>262144:return None
        payload=json.loads(target.read_text(encoding="utf-8"));s=payload["settings"]
        if payload.get("schema")!="signal-studio-eye-population" or payload.get("version")!=1:return None
        if payload.get("csv_sha256")!=csv_digest(path):return None
        if not isinstance(s["ui_ps"],(int,float)) or not math.isfinite(s["ui_ps"]) or s["ui_ps"]<=0:return None
        if type(s["window_uis"]) is not int or s["window_uis"] not in (1,2):return None
        if s.get("axis_mode") not in ("central","from_zero"):return None
        if s.get("csv_coordinates",s["axis_mode"]) not in ("central","from_zero"):return None
        for key in ("time_min_ps","time_max_ps","eye_center_ps"):
            if not isinstance(s[key],(int,float)) or not math.isfinite(s[key]):return None
        if not s["time_min_ps"]<s["eye_center_ps"]<s["time_max_ps"]:return None
        if not math.isclose(s["time_max_ps"]-s["time_min_ps"],s["ui_ps"]*s["window_uis"],rel_tol=1e-9):return None
        return dict(s,generation_sha256=payload["csv_sha256"])
    except (OSError,ValueError,KeyError,TypeError):return None
