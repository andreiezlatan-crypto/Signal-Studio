"""Small dependency-free Touchstone reader for S-parameter inspection."""
from dataclasses import dataclass
from pathlib import Path
import re
import csv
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


def _port_count(path):
    match = re.search(r"\.s(\d+)p$", Path(path).name.lower())
    if not match:
        raise ValueError("Fișierul trebuie să aibă extensia .s1p, .s2p sau .sNp.")
    ports = int(match.group(1))
    if ports < 1 or ports > 32:
        raise ValueError("Numărul de porturi Touchstone trebuie să fie între 1 și 32.")
    return ports


def load_touchstone(path):
    path = Path(path)
    ports = _port_count(path)
    frequency_scale = {"hz": 1., "khz": 1e3, "mhz": 1e6, "ghz": 1e9}
    unit = "ghz"; data_format = "ma"; z0 = 50.; numbers = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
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


def load_sparameter_csv(path):
    """Load common VNA CSV exports containing frequency and Sij columns."""
    path=Path(path)
    raw_lines=[line for line in path.read_text(encoding="utf-8-sig",errors="replace").splitlines() if line.strip()]
    if not raw_lines:raise ValueError("CSV-ul S-parameter este gol.")
    # Some Ansys exports leave the comma inside S(2,1) unquoted. Protect it
    # while parsing only the header; numeric rows keep their normal delimiter.
    safe_header=re.sub(r"(S\s*\(\s*[^,\)]+)\s*,\s*([^\)]+\))", r"\1;\2", raw_lines[0], flags=re.I)
    header=next(csv.reader([safe_header]))
    header=[cell.replace(";",",") for cell in header]
    rows=[header]+list(csv.reader(raw_lines[1:]))
    rows=[row for row in rows if any(cell.strip() for cell in row)]
    if not rows:raise ValueError("CSV-ul S-parameter este gol.")
    header=rows[0]
    def norm(text):return re.sub(r"[^a-z0-9]+","",text.lower())
    freq_col=next((i for i,h in enumerate(header) if any(k in norm(h) for k in ("frequency","freq","hz","ghz","mhz"))),0)
    def number(text):
        try:return float(text.strip().replace(",","."))
        except (ValueError,AttributeError):return np.nan
    values=np.asarray([[number(cell) for cell in row] for row in rows[1:]],dtype=float)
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
    ports=max(max(row,col) for row,col in groups)+1; matrix=np.zeros((len(values),ports,ports),dtype=complex)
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


def load_sparameter_file(path):
    path=Path(path)
    return load_sparameter_csv(path) if path.suffix.lower()==".csv" else load_touchstone(path)
