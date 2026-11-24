"""Small dependency-free Touchstone reader for S-parameter inspection."""
from dataclasses import dataclass
from pathlib import Path
import re
import csv
from array import array
import threading
import numpy as np


@dataclass
class Touchstone:
    path: str
    frequency_hz: np.ndarray
    values: np.ndarray
    z0: float
    data_format: str
    available_parameters: tuple = ()
    parameter_names: dict = None

    @property
    def nports(self):
        return int(self.values.shape[1])

    def label(self, row, col):
        return (self.parameter_names or {}).get((row,col),f"S{row + 1}{col + 1}")


def minmax_display_indices(*series,max_points=8000):
    """Return display-only indices that retain each bin's extrema and endpoints."""
    arrays=[np.asarray(values) for values in series]
    if not arrays:return np.empty(0,dtype=np.intp)
    count=len(arrays[0])
    if any(values.ndim!=1 or len(values)!=count for values in arrays):
        raise ValueError('Seriile pentru decimarea graficului trebuie să aibă aceeași lungime.')
    if count==0:return np.empty(0,dtype=np.intp)
    limit=max(2,int(max_points))
    if count<=limit:return np.arange(count,dtype=np.intp)
    bins=max(1,(limit-2)//(2*len(arrays)))
    edges=np.linspace(0,count,min(bins,count)+1,dtype=np.intp)
    indices=[0,count-1]
    for start,end in zip(edges[:-1],edges[1:]):
        if end<=start:continue
        for values in arrays:
            chunk=values[start:end];valid=np.flatnonzero(np.isfinite(chunk))
            if not len(valid):continue
            finite=chunk[valid]
            indices.append(int(start+valid[int(np.argmin(finite))]))
            indices.append(int(start+valid[int(np.argmax(finite))]))
    return np.unique(np.asarray(indices,dtype=np.intp))


def frequency_order(frequency):
    """Return 1/-1 for monotonic sweeps and 0 otherwise, using bounded temporaries."""
    frequency=np.asarray(frequency)
    if frequency.ndim!=1:raise ValueError('Frecvența trebuie să fie o serie unidimensională.')
    count=len(frequency)
    if count<2:return 1
    ascending=frequency[0]<=frequency[-1]
    if not np.isfinite(frequency[0]):return 0
    for start in range(1,count,1_000_000):
        end=min(count,start+1_000_000);left=frequency[start-1:end-1];right=frequency[start:end]
        if not np.all(np.isfinite(right)) or ascending and np.any(right<left) or not ascending and np.any(right>left):return 0
    return 1 if ascending else -1


def visible_display_indices(frequency,*series,limits=None,max_points=8000,order=None):
    """Decimate only the visible frequency range and retain boundary neighbours."""
    frequency=np.asarray(frequency)
    if frequency.ndim!=1 or any(len(values)!=len(frequency) for values in series):
        raise ValueError('Frecvența și seriile trebuie să aibă aceeași lungime.')
    count=len(frequency)
    if not count:return np.empty(0,dtype=np.intp)
    order=frequency_order(frequency) if order is None else int(order)
    if order not in (-1,1):return minmax_display_indices(*series,max_points=max_points)
    ascending=order==1
    if limits is None:left,right=float(np.min(frequency)),float(np.max(frequency))
    else:left,right=sorted(map(float,limits))
    ordered=frequency if ascending else frequency[::-1]
    first=int(np.searchsorted(ordered,left,side='left'));last=int(np.searchsorted(ordered,right,side='right'))
    first=max(0,first-1);last=min(count,last+1)
    if last<=first:
        first=min(count-1,first);last=first+1
    start,end=(first,last) if ascending else (count-last,count-first)
    selected=[np.asarray(values)[start:end] for values in series]
    return minmax_display_indices(*selected,max_points=max_points)+start


def _port_count(path):
    match = re.search(r"\.s(\d+)p$", Path(path).name.lower())
    if not match:
        raise ValueError("Fișierul trebuie să aibă extensia .s1p, .s2p sau .sNp.")
    ports = int(match.group(1))
    if ports < 1 or ports > 32:
        raise ValueError("Numărul de porturi Touchstone trebuie să fie între 1 și 32.")
    return ports


def _check_cancelled(cancelled):
    if cancelled is not None and cancelled.is_set():raise InterruptedError('Importul S-parameter a fost anulat.')


def _counted_lines(handle,total,progress,cancelled,consumed=0):
    last_reported=consumed;line_number=0
    while True:
        if line_number&255==0:_check_cancelled(cancelled)
        line=handle.readline()
        if not line:return
        line_number+=1
        consumed+=len(line.encode('utf-8',errors='replace'))
        if progress is not None and (consumed-last_reported>=262144 or consumed>=total):
            progress(min(consumed,total),total);last_reported=consumed
        yield line


def load_touchstone(path,cancelled=None,progress=None):
    path = Path(path)
    ports = _port_count(path)
    frequency_scale = {"hz": 1., "khz": 1e3, "mhz": 1e6, "ghz": 1e9}
    unit = "ghz"; data_format = "ma"; z0 = 50.; numbers = array('d')
    total=path.stat().st_size
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in _counted_lines(handle,total,progress,cancelled):
            line = raw.split("!", 1)[0].strip()
            if not line: continue
            if line.startswith("#"):
                tokens = line[1:].split()
                for token in tokens:
                    low = token.lower()
                    if low in frequency_scale: unit = low
                    elif low in {"ri", "ma", "db"}: data_format = low
                    elif low == "r": continue
                    else:
                        try:
                            if tokens[tokens.index(token) - 1].lower() == "r": z0 = float(token)
                        except (ValueError, IndexError): pass
                continue
            try: numbers.extend(float(x) for x in line.replace(",", " ").split())
            except ValueError: continue
    _check_cancelled(cancelled)
    if progress is not None:progress(total,total)
    record_size = 1 + 2 * ports * ports
    if len(numbers) < record_size or len(numbers) % record_size:
        raise ValueError(f"Date Touchstone incomplete: aștept {record_size} valori pe punct.")
    records = np.asarray(numbers, dtype=float).reshape(-1, record_size)
    frequency = records[:, 0] * frequency_scale[unit]
    raw_values = records[:, 1:].reshape(-1, ports * ports, 2)
    if data_format == "ri": complex_values = raw_values[..., 0] + 1j * raw_values[..., 1]
    elif data_format == "ma": complex_values = raw_values[..., 0] * np.exp(1j * np.deg2rad(raw_values[..., 1]))
    else: complex_values = 10. ** (raw_values[..., 0] / 20.) * np.exp(1j * np.deg2rad(raw_values[..., 1]))
    matrix = np.empty((len(records), ports, ports), dtype=complex)
    for index in range(ports * ports):
        column, row = divmod(index, ports)
        matrix[:, row, column] = complex_values[:, index]
    return Touchstone(str(path.resolve()), frequency, matrix, float(z0), data_format,
                      tuple((row,col) for row in range(ports) for col in range(ports)), {})


def _csv_header(handle,limit=65536):
    """Bound detection reads even for files with an oversized/blank first line."""
    remaining=limit
    while remaining>0:
        line=handle.readline(remaining+1)
        if not line:break
        remaining-=len(line)
        if remaining<0:raise ValueError('Antetul CSV depășește limita de 64 KiB.')
        if line.strip():return line
    raise ValueError('CSV-ul nu are un antet valid în primii 64 KiB.')


def _header_columns(line):
    safe=re.sub(r"(S\s*\(\s*[^,\)]+)\s*,\s*([^\)]+\))",r"\1;\2",line,flags=re.I)
    return [cell.replace(';',',') for cell in next(csv.reader([safe]))]


def _sparameter_header(header):
    frequency=any(re.search(r'freq|[kmgt]?hz',cell,re.I) for cell in header)
    parameter=any(re.search(r'\bs\s*(?:[1-9]\d*\s*[1-9]\d*|\(\s*(?:[1-9]\d*|diff[^,)]*)\s*,\s*(?:[1-9]\d*|diff[^)]*)\s*\))',cell,re.I) for cell in header)
    return frequency and parameter


def is_sparameter_file(path):
    """Inspect extension/header only; never parse numeric rows on the UI thread."""
    path=Path(path)
    if re.fullmatch(r'\.s\d+p',path.suffix,re.I):return True
    if path.suffix.lower()!='.csv':return False
    try:
        with path.open('r',encoding='utf-8-sig',errors='replace') as handle:
            return _sparameter_header(_header_columns(_csv_header(handle)))
    except (OSError,ValueError,csv.Error):return False


def load_sparameter_csv(path,cancelled=None,progress=None):
    """Load common VNA CSV exports containing frequency and Sij columns."""
    path=Path(path)
    # Reject waveform/eye CSVs before allocating arrays. Stream accepted rows
    # into a numeric buffer instead of retaining text + row lists + floats.
    numeric=array('d')
    with path.open('r',encoding='utf-8-sig',errors='replace') as handle:
        header=_header_columns(_csv_header(handle))
        if not _sparameter_header(header):raise ValueError('CSV-ul nu conține frecvență și coloane S11/S21 etc. în antet.')
        total=path.stat().st_size;consumed=handle.tell()
        for row in csv.reader(_counted_lines(handle,total,progress,cancelled,consumed)):
            if not any(cell.strip() for cell in row):continue
            if len(row)!=len(header):raise ValueError('Număr de coloane inconsistent în CSV-ul S-parameter.')
            for cell in row:
                try:numeric.append(float(cell.strip().replace(',','.')))
                except ValueError:numeric.append(np.nan)
    _check_cancelled(cancelled)
    if progress is not None:progress(total,total)
    def norm(text):return re.sub(r"[^a-z0-9]+","",text.lower())
    freq_col=next((i for i,h in enumerate(header) if any(k in norm(h) for k in ("frequency","freq","hz","ghz","mhz"))),0)
    values=np.frombuffer(numeric,dtype=np.float64).reshape(-1,len(header))
    values=values[np.isfinite(values[:,freq_col])]
    if not len(values):raise ValueError("CSV-ul nu conține frecvențe numerice.")
    freq_header=norm(header[freq_col]); scale=1e9 if "ghz" in freq_header else 1e6 if "mhz" in freq_header else 1e3 if "khz" in freq_header else 1.
    frequency=values[:,freq_col]*scale
    groups={}
    parameter_names={}
    for i,h in enumerate(header):
        match=re.search(r"s\s*\(\s*([1-9][0-9]*)\s*,\s*([1-9][0-9]*)\s*\)",h.lower())
        if not match:
            diff=re.search(r"s\s*\(\s*([^,\)]+)\s*,\s*([^\)]+)\s*\)",h.lower())
            if diff and diff.group(1).strip().startswith("diff") and diff.group(2).strip().startswith("diff"):
                first,second=diff.group(1).strip(),diff.group(2).strip()
                # Ansys writes differential transfer terms as S(Diff2,Diff1)
                # for S21 and S(Diff1,Diff2) for S12: the first argument is
                # the response port, just like ordinary S(2,1) notation.
                match=(1,0) if first.endswith("2") and second.endswith("1") else (0,1)
                parameter_names[match]=f"S{match[0]+1}{match[1]+1} ({diff.group(1).strip()}→{diff.group(2).strip()})"
            else: match=re.search(r"s\s*([1-9][0-9]*)\s*([1-9][0-9]*)",h.lower())
        if not match or i==freq_col:continue
        key=match if isinstance(match,tuple) else (int(match.group(1))-1,int(match.group(2))-1); label=norm(h)
        kind="db" if "db" in label or "logmag" in label else "phase" if any(k in label for k in ("phase","angle","deg")) else "real" if "real" in label else "imag" if any(k in label for k in ("imag","imaginary")) else "db"
        groups.setdefault(key,{})[kind]=i
    if not groups:raise ValueError("CSV-ul nu conține coloane S11/S21 etc. în antet.")
    ports=max(max(row,col) for row,col in groups)+1
    if not 1<=ports<=32:raise ValueError('Numărul de porturi S-parameter trebuie să fie între 1 și 32.')
    matrix=np.zeros((len(values),ports,ports),dtype=complex)
    for (row,col),parts in groups.items():
        if "real" in parts or "imag" in parts:
            real=values[:,parts["real"]] if "real" in parts else np.zeros(len(values)); imag=values[:,parts["imag"]] if "imag" in parts else np.zeros(len(values)); matrix[:,row,col]=real+1j*imag
        else:
            magnitude=values[:,parts.get("db",parts.get("phase"))]
            if "db" in parts:magnitude=10**(magnitude/20)
            phase=np.deg2rad(values[:,parts["phase"]]) if "phase" in parts else 0.
            matrix[:,row,col]=magnitude*np.exp(1j*phase)
    return Touchstone(str(path.resolve()),frequency,matrix,50.,"CSV",
                      tuple(sorted(groups)),parameter_names)


def load_sparameter_file(path,cancelled=None,progress=None):
    path=Path(path)
    _check_cancelled(cancelled)
    return load_sparameter_csv(path,cancelled,progress) if path.suffix.lower()==".csv" else load_touchstone(path,cancelled,progress)
