#!/usr/bin/env python3
"""Convert CSV measurements to Time_s,Voltage_V,Population (standard library only).

Supported layouts: eye-grid metadata, time/voltage tables (optional population),
and matrices with time along the first row and voltage along the first column.
The signal protocol (PCIe, RAM, Ethernet, etc.) does not change the conversion.
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

OUTPUT_HEADER = ("Time_s", "Voltage_V", "Population")
TIME_UNITS = {"s": 1.0, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "ps": 1e-12, "fs": 1e-15}
VOLT_UNITS = {"V": 1.0, "mV": 1e-3, "uV": 1e-6, "nV": 1e-9}
FORMATS = ("auto", "eye", "table", "matrix")


def open_text(path: Path):
    """Handle UTF-8, UTF-16 (including unmarked LE/BE), and legacy Windows CSV."""
    with path.open("rb") as f:
        head = f.read(8192)
    if head.startswith((b"\xff\xfe", b"\xfe\xff")):
        enc = "utf-16"
    elif head[:100:2].count(0) > 10:
        enc = "utf-16-be"
    elif head[1:100:2].count(0) > 10:
        enc = "utf-16-le"
    else:
        try:
            # A sample can end inside a multi-byte UTF-8 character.
            import codecs
            codecs.getincrementaldecoder("utf-8-sig")().decode(head, final=False)
            enc = "utf-8-sig"
        except UnicodeDecodeError:
            enc = "cp1252"
    return path.open("r", encoding=enc, newline="")


def detect_delimiter(path: Path) -> str:
    with open_text(path) as f:
        lines = [line for _, line in zip(range(128), f) if line.strip()]
    if lines and re.fullmatch(r"sep=.", lines[0].strip(), re.I):
        return lines[0].strip()[-1]
    sample = "".join(lines[-40:])
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        scores = {}
        for delim in (",", ";", "\t", "|"):
            rows = list(csv.reader(lines, delimiter=delim))
            counts = Counter(len(r) for r in rows if len(r) > 1)
            width, frequency = counts.most_common(1)[0] if counts else (0, 0)
            scores[delim] = (frequency, width)
        return max(scores, key=scores.get)


def num(text: str, what: str, decimal_comma: bool = False) -> float:
    t = text.strip().translate(str.maketrans({"−": "-", "﹣": "-", "－": "-", "µ": "u", "μ": "u"}))
    if decimal_comma:
        if "." in t and "," in t:
            raise ValueError(f"{what}: separator zecimal ambiguu: {text!r}")
        t = t.replace(",", ".")
    t = re.sub(r"(?<=\d)[dD](?=[+-]?\d+$)", "e", t)
    try:
        value = float(t)
    except ValueError as exc:
        raise ValueError(f"Valoare numerica invalida pentru {what}: {text!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"Valoare non-finita pentru {what}: {text!r}")
    return value


def clean(row: list[str]) -> list[str]:
    row = [c.strip() for c in row]
    while row and row[-1] == "":
        row.pop()
    return row


def merge_decimal_commas(row: list[str], expected: int) -> list[str]:
    # Legacy unquoted decimal-comma metadata. Only used in known eye metadata.
    if len(row) == 2 * expected:
        return [f"{row[2*k]}.{row[2*k+1]}" for k in range(expected)]
    return row


def fmt(x: float) -> str:
    if not math.isfinite(x):
        raise ValueError("Rezultat non-finit dupa scalare; verifica unitatile/scarile.")
    return format(x, ".17g")


def _unit(text: str, units: dict) -> str | None:
    text = text.replace("µ", "u").replace("μ", "u").strip()
    for unit in sorted(units, key=len, reverse=True):
        if re.search(r"(?:\[|\(|_|\s)" + re.escape(unit) + r"(?:\]|\))?\s*$", text, re.I):
            return unit
    return text if text in units else None


def _name(text: str) -> str:
    text = text.replace("µ", "u").replace("μ", "u").strip().lstrip("%#").strip()
    for units in (TIME_UNITS, VOLT_UNITS):
        unit = _unit(text, units)
        if unit:
            text = re.sub(r"(?:\[|\(|_|\s)" + re.escape(unit) + r"(?:\]|\))?\s*$", "", text, flags=re.I)
            break
    return re.sub(r"[^a-z0-9]", "", text.casefold())


def _kind(text: str) -> str | None:
    name = _name(text)
    # Recognize the axis name even if its unit is unsupported, so we can
    # report that unit rather than skip the header and silently assume SI.
    if "[" in text or "(" in text:
        name = _name(re.split(r"[\[(]", text, maxsplit=1)[0])
    if name in ("time", "t", "timestamp", "temps", "timp"):
        return "time"
    if name in ("voltage", "volt", "volts", "v", "amplitude", "tensiune"):
        return "voltage"
    if name in ("population", "pop", "count", "counts", "hits", "density", "weight"):
        return "population"
    return None


def _scale(unit: str, header: str, units: dict, multiplier: float) -> float:
    inferred = _unit(header, units) if unit == "auto" else unit
    if unit == "auto" and inferred is None and re.search(r"[\[(][^\])]+[\])]", header):
        raise ValueError(f"Unitate nerecunoscuta in {header!r}. Selecteaza unitatea si scara explicit.")
    if inferred is not None and inferred not in units:
        raise ValueError(f"Unitate necunoscuta: {inferred}")
    return units.get(inferred, 1.0) * multiplier


def _integer(text: str, label: str, decimal_comma: bool, positive=False) -> int:
    value = num(text, label, decimal_comma)
    if not value.is_integer() or (positive and value <= 0):
        raise ValueError(f"{label}: este necesar un numar intreg" + (" pozitiv" if positive else ""))
    return int(value)


def _eye(rows, dc, ts, vs):
    headers, values, data = [], [], []
    for line, raw in rows:
        row = clean(raw)
        if row[0].startswith("%"):
            headers.append(row)
        elif headers:
            if len(values) < 4:
                values.append(row)
            else:
                data.append((line, row))
    if len(values) < 4 or not data:
        raise ValueError("Eye-grid: metadate incomplete sau lipsesc randurile de populatie.")
    if not dc:
        values[0] = merge_decimal_commas(values[0], 4)
    if len(values[0]) != 4 or len(values[2]) < 4 or len(values[3]) < 3:
        raise ValueError("Eye-grid: dimensiune incorecta a liniilor de metadate.")
    dt, t0, dv, v0 = [num(v, "pas/origine eye-grid", dc) for v in values[0]]
    dt, t0, dv, v0 = dt*ts, t0*ts, dv*vs, v0*vs
    if dt == 0 or dv == 0:
        raise ValueError("Pasii eye-grid trebuie sa fie nenuli (pot fi si negativi).")
    nr = _integer(values[2][0], "rows in grid", dc, True)
    ro = _integer(values[2][1], "first row index", dc)
    nc = _integer(values[2][2], "cols in grid", dc, True)
    co = _integer(values[2][3], "first col index", dc)
    totalc = _integer(values[3][1], "total columns", dc, True)
    totalr = _integer(values[3][2], "total rows", dc, True)
    shape = (len(data), len(data[0][1]))
    if any(len(row) != shape[1] for _, row in data):
        raise ValueError("Eye-grid: randuri cu lungimi diferite; datele lipsa nu se completeaza automat cu zero.")
    if shape == (nr, nc):
        pass
    elif shape == (totalr, totalc):
        ro = co = 0
    else:
        raise ValueError(f"Eye-grid: date {shape}, metadate grid {(nr, nc)} / total {(totalr, totalc)}. "
                         "Corecteaza dimensiunile; offseturile nu pot fi ghicite.")
    for i, (line, row) in enumerate(data):
        for j, value in enumerate(row):
            yield t0+(co+j)*dt, v0+(ro+i)*dv, num(value, f"populatie linia {line}, coloana {j+1}", dc)


def _column(selector, header, label):
    if selector is None or selector == "":
        return None
    if str(selector).isdigit():
        index = int(selector)-1
        if index < 0:
            raise ValueError(f"Coloana {label}: numerotarea incepe de la 1.")
        return index
    matches = [i for i, text in enumerate(header) if text.casefold() == str(selector).casefold()]
    if len(matches) != 1:
        raise ValueError(f"Coloana {label} {selector!r} nu exista sau nu este unica.")
    return matches[0]


def _table(rows, dc, time_column, voltage_column, population_column, tu, vu, ts, vs,
           require_population=False):
    header = []
    start = None
    for pos, (line, raw) in enumerate(rows):
        kinds = [_kind(c) for c in raw]
        if "time" in kinds:
            header, start = raw, pos+1
            break
        if raw[0].startswith(("#", "%")):
            continue
        try:
            # A numeric table without a header needs at least two numeric cells.
            num(raw[0], "time", dc)
            num(raw[1], "voltage", dc)
        except (ValueError, IndexError):
            # A custom header followed by numeric data can be mapped explicitly.
            if time_column and voltage_column and len(raw) >= 2:
                try:
                    ti = _column(time_column, raw, "time")
                    vi = _column(voltage_column, raw, "voltage")
                    following = next(r for _, r in rows[pos+1:] if not r[0].startswith(("#", "%")))
                    num(following[ti], "timp", dc)
                    num(following[vi], "tensiune", dc)
                except (ValueError, IndexError, StopIteration):
                    continue
                header, start = raw, pos+1
                break
            continue
        start = pos
        break
    if start is None or start >= len(rows):
        raise ValueError("Nu am gasit tabelul timp/tensiune. Alege formatul si coloanele explicit.")
    width = len(header) if header else len(rows[start][1])
    def choose(selector, kind, fallback=None):
        explicit = _column(selector, header, kind)
        if explicit is not None:
            return explicit
        matches = [i for i, h in enumerate(header) if _kind(h) == kind]
        if len(matches) > 1:
            raise ValueError(f"Mai multe coloane de {kind}; selecteaza una explicit.")
        return matches[0] if matches else fallback
    ti = choose(time_column, "time", 0 if width == 2 or not header and width == 3 else None)
    vi = choose(voltage_column, "voltage", 1 if width == 2 or not header and width == 3 else None)
    pi = None if isinstance(population_column, str) and population_column.casefold() == "none" else choose(
        population_column, "population", 2 if not header and width == 3 else None)
    if ti is None or vi is None:
        raise ValueError("Coloanele sunt ambigue. Specifica explicit timpul si tensiunea (numar sau antet).")
    selected = [i for i in (ti, vi, pi) if i is not None]
    if len(selected) != len(set(selected)) or max(selected) >= width:
        raise ValueError("Coloanele selectate trebuie sa existe si sa fie distincte.")
    tscale = _scale(tu, header[ti] if header else "", TIME_UNITS, ts)
    vscale = _scale(vu, header[vi] if header else "", VOLT_UNITS, vs)
    if pi is None:
        if require_population:
            raise ValueError("Import rapid este pentru eye-grid cu populatie, nu pentru waveform. "
                             "Alege Complet sau specifica o coloana de populatie reala.")
        print("Tabel waveform: Population=1 pentru fiecare esantion; nu se construieste o histograma eye.", file=sys.stderr)
    for line, row in rows[start:]:
        if row[0].startswith(("#", "%")):
            continue
        if len(row) != width:
            raise ValueError(f"Linia {line}: {len(row)} coloane, asteptate {width}.")
        yield (num(row[ti], f"timp linia {line}", dc)*tscale,
               num(row[vi], f"tensiune linia {line}", dc)*vscale,
               num(row[pi], f"populatie linia {line}", dc) if pi is not None else 1.0)


def _matrix(rows, dc, tu, vu, ts, vs):
    # First row: label (or empty cell), then time coordinates.
    # Subsequent rows: voltage coordinate, then populations.
    if len(rows) < 2 or len(rows[0][1]) < 2:
        raise ValueError("Matrice incompleta: prima linie trebuie sa contina axa timpului.")
    _, header = rows[0]
    tscale = _scale(tu, header[0], TIME_UNITS, ts)
    vscale = _scale(vu, header[0], VOLT_UNITS, vs)
    times = [num(v, "axa timp matrice", dc)*tscale for v in header[1:]]
    for line, row in rows[1:]:
        if len(row) != len(header):
            raise ValueError(f"Matrice: linia {line} are {len(row)} coloane, asteptate {len(header)}.")
        voltage = num(row[0], f"axa tensiune linia {line}", dc)*vscale
        for j, value in enumerate(row[1:]):
            yield times[j], voltage, num(value, f"populatie linia {line}, coloana {j+2}", dc)


def _aggregate_grid(factory, limit):
    """Coarsen adjacent axis cells; conserve counts, never decimate points.

    Two passes over the parsed source avoid materializing millions of tuples.
    Coordinates are fixed geometric bin centers, independent of populations.
    """
    times, volts = set(), set()
    original_count = 0
    original_population = 0.0
    for t, v, population in factory():
        if not all(math.isfinite(x) for x in (t, v, population)):
            raise ValueError("Rezultat non-finit in eye-grid.")
        if population < 0:
            raise ValueError("Populatie negativa in eye-grid; verifica alegerea coloanelor.")
        times.add(t)
        volts.add(v)
        original_count += 1
        original_population += population
    if not original_count:
        raise ValueError("Eye-grid nu contine puncte.")
    times, volts = sorted(times), sorted(volts)
    nt, nv = len(times), len(volts)
    # Desired aspect ratio stays proportional to the source grid dimensions.
    target_t = min(nt, limit, max(1, int(math.sqrt(limit * nt / nv))))
    target_v = min(nv, max(1, limit // target_t))
    # Rank partitions keep adjacent cells together with balanced group sizes.
    # They use the requested budget better than always rounding both steps up.
    def partition(axis, size):
        indices, first, last = {}, {}, {}
        for i, value in enumerate(axis):
            group = i * size // len(axis)
            indices[value] = group
            first.setdefault(group, value)
            last[group] = value
        return indices, [first[i]/2 + last[i]/2 for i in range(size)]
    tindex, tc = partition(times, target_t)
    vindex, vc = partition(volts, target_v)
    counts = {}
    for t, v, population in factory():
        key = (tindex[t], vindex[v])
        counts[key] = counts.get(key, 0.0) + population
    print(f"Eye-grid rapid: {original_count} puncte sursa -> {len(counts)} celule "
          f"(limita {limit}); grila {nt}x{nv} -> {len(tc)}x{len(vc)}; "
          "grupare de celule vecine pe ambele axe.", file=sys.stderr)
    print(f"Populatie totala: {fmt(original_population)} -> {fmt(math.fsum(counts.values()))}. "
          "Coordonatele sunt centrele grupurilor; rezolutia eye-ului este redusa.",
          file=sys.stderr)
    # Time is the primary sweep, voltage the secondary sweep.
    for (ti, vi), population in sorted(counts.items()):
        yield tc[ti], vc[vi], population


def prepare_source(input_path: Path, *, input_format="auto", delimiter="auto",
                   decimal="auto", time_column=None, voltage_column=None,
                   population_column=None, time_unit="auto", volt_unit="auto",
                   time_scale=1.0, volt_scale=1.0, require_population=False):
    """Return a repeatable point iterator; no temporary export is needed."""
    input_path = Path(input_path).resolve()
    for scale in (time_scale, volt_scale):
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Scarile trebuie sa fie finite si pozitive.")
    if input_format not in FORMATS or decimal not in ("auto", ".", ","):
        raise ValueError("Format sau separator zecimal necunoscut.")
    if time_unit not in ("auto", *TIME_UNITS) or volt_unit not in ("auto", *VOLT_UNITS):
        raise ValueError("Unitate necunoscuta.")
    delim = detect_delimiter(input_path) if delimiter == "auto" else delimiter
    if delim not in (",", ";", "\t", "|"):
        raise ValueError("Separator acceptat: virgula, punct si virgula, TAB sau |.")
    dc = (delim != ",") if decimal == "auto" else decimal == ","
    with open_text(input_path) as f:
        rows = [(line, [cell.strip() for cell in row])
                for line, row in enumerate(csv.reader(f, delimiter=delim, strict=True), 1)
                if row and any(cell.strip() for cell in row) and not row[0].lower().startswith("sep=")]
    if not rows:
        raise ValueError("Fisierul nu contine date.")
    mode = input_format
    if mode == "auto":
        mode = "eye" if any("time_per_column" in row[0].casefold() for _, row in rows) else "table"
        if mode == "table" and rows[0][1][0] == "":
            mode = "matrix"
    
    if mode == "eye":
        ts = _scale(time_unit, "", TIME_UNITS, time_scale)
        vs = _scale(volt_unit, "", VOLT_UNITS, volt_scale)
        factory = lambda: _eye(rows, dc, ts, vs)
    elif mode == "matrix":
        factory = lambda: _matrix(rows, dc, time_unit, volt_unit, time_scale, volt_scale)
    else:
        factory = lambda: _table(rows, dc, time_column, voltage_column, population_column,
                        time_unit, volt_unit, time_scale, volt_scale,
                        require_population=require_population)
    return mode, factory


def analyze_source(input_path, *, skip_zero=True, **options):
    """Exact source counts; output budget remains an upper bound after binning."""
    mode, factory = prepare_source(input_path, **options)
    count = nonzero = 0
    total = 0.0
    times, volts = set(), set()
    for t, v, population in factory():
        if not all(math.isfinite(x) for x in (t,v,population)) or population < 0:
            raise ValueError("Valori non-finite sau populatie negativa.")
        count += 1
        nonzero += population != 0
        total += population
        times.add(t); volts.add(v)
    if not count:
        raise ValueError("Fisierul nu contine puncte.")
    return dict(format=mode, points=count, nonzero=nonzero, eligible=nonzero if skip_zero else count,
                time_bins=len(times), voltage_bins=len(volts), population=total)


def convert(input_path: Path, output_path: Path, skip_zero: bool = False,
            time_scale: float = 1.0, volt_scale: float = 1.0, *,
            input_format: str = "auto", delimiter: str = "auto",
            decimal: str = "auto", time_column=None, voltage_column=None,
            population_column=None, time_unit: str = "auto", volt_unit: str = "auto",
            max_eye_points: int | None = None) -> int:
    input_path, output_path = Path(input_path).resolve(), Path(output_path).resolve()
    if input_path == output_path or (output_path.exists() and os.path.samefile(input_path, output_path)):
        raise ValueError("Fisierul de iesire nu poate fi cel sursa.")
    for scale in (time_scale, volt_scale):
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Scarile trebuie sa fie numere finite, strict pozitive.")
    if max_eye_points is not None and (isinstance(max_eye_points, bool) or
            not isinstance(max_eye_points, int) or max_eye_points < 1):
        raise ValueError("Limita eye-grid trebuie sa fie un numar intreg pozitiv.")
    mode, factory = prepare_source(input_path, input_format=input_format, delimiter=delimiter,
        decimal=decimal, time_column=time_column, voltage_column=voltage_column,
        population_column=population_column, time_unit=time_unit, volt_unit=volt_unit,
        time_scale=time_scale, volt_scale=volt_scale, require_population=max_eye_points is not None)
    print(f"Format: {mode}.", file=sys.stderr)
    points = factory() if max_eye_points is None else _aggregate_grid(factory, max_eye_points)
    # Atomic output: errors leave an existing destination untouched.
    temp_name = None
    written = 0
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="",
                prefix=output_path.name+".", suffix=".tmp", dir=output_path.parent, delete=False) as tmp:
            temp_name = tmp.name
            writer = csv.writer(tmp, lineterminator="\n")
            writer.writerow(OUTPUT_HEADER)
            seen = False
            for t, v, population in points:
                seen = True
                if not all(math.isfinite(x) for x in (t, v, population)):
                    raise ValueError("Rezultat non-finit dupa scalare.")
                if population < 0:
                    raise ValueError(f"Populatie negativa la timpul {fmt(t)}, tensiunea {fmt(v)}. "
                                     "Valorile negative sunt permise pe axe, nu pentru numarul de aparitii. "
                                     "Verifica alegerea coloanelor.")
                if skip_zero and population == 0:
                    continue
                writer.writerow((fmt(t), fmt(v), fmt(population)))
                written += 1
            if not seen:
                raise ValueError("Nu exista puncte de date dupa antet.")
        os.replace(temp_name, output_path)
        temp_name = None
    finally:
        if temp_name:
            os.unlink(temp_name)
    return written


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input_csv", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--format", dest="input_format", choices=FORMATS, default="auto")
    p.add_argument("--delimiter", choices=("auto", ",", ";", "tab", "|"), default="auto")
    p.add_argument("--decimal", choices=("auto", ".", ","), default="auto")
    p.add_argument("--time-column", help="numar (de la 1) sau antet exact")
    p.add_argument("--voltage-column", help="numar (de la 1) sau antet exact")
    p.add_argument("--population-column", help="numar, antet exact sau none pentru Population=1")
    p.add_argument("--time-unit", choices=("auto", *TIME_UNITS), default="auto")
    p.add_argument("--volt-unit", choices=("auto", *VOLT_UNITS), default="auto")
    p.add_argument("--time-scale", type=float, default=1.0, help="multiplicator suplimentar dupa conversia unitatilor")
    p.add_argument("--volt-scale", type=float, default=1.0, help="multiplicator suplimentar dupa conversia unitatilor")
    p.add_argument("--skip-zero", action="store_true", help="omite doar punctele cu Population=0")
    p.add_argument("--max-eye-points", type=int,
                   help="grupeaza celule eye-grid vecine, pastrand suma populatiilor")
    args = vars(p.parse_args())
    src = args.pop("input_csv")
    suffix = f"_ansys_fast_{args['max_eye_points']}.csv" if args["max_eye_points"] else "_ansys_import.csv"
    out = args.pop("output") or src.with_name(src.stem+suffix)
    if args["delimiter"] == "tab":
        args["delimiter"] = "\t"
    try:
        count = convert(src, out, **args)
    except (OSError, ValueError, csv.Error) as exc:
        p.error(str(exc))
    print(f"Creat: {out.resolve()}\nRanduri de date: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
