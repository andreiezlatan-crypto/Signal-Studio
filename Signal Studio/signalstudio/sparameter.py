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


def validate_sparameter_data(frequency_hz, values):
    """Return import-quality diagnostics without changing the source data.

    The parser deliberately remains permissive so an unusual VNA export can
    still be inspected.  These diagnostics make the assumptions visible in
    the UI/report instead of silently treating a malformed sweep as a normal
    one.
    """
    frequency = np.asarray(frequency_hz, dtype=float)
    matrix = np.asarray(values)
    warnings = []
    if frequency.ndim != 1:
        warnings.append('frecvența nu este un vector unidimensional')
    if matrix.ndim != 3 or matrix.shape[0] != len(frequency):
        warnings.append('dimensiunea matricii S nu corespunde frecvenței')
    finite_frequency = np.isfinite(frequency)
    nonfinite_frequency = int(np.count_nonzero(~finite_frequency))
    if nonfinite_frequency:
        warnings.append(f'{nonfinite_frequency} frecvențe nefinite')
    finite_values = np.isfinite(matrix.real) & np.isfinite(matrix.imag) if matrix.ndim == 3 else np.empty(0, dtype=bool)
    nonfinite_values = int(np.count_nonzero(~finite_values)) if finite_values.size else 0
    if nonfinite_values:
        warnings.append(f'{nonfinite_values} valori S nefinite')
    order = frequency_order(frequency) if frequency.ndim == 1 and len(frequency) else 0
    if order == 0:
        warnings.append('frecvența nu este monotonă')
    differences = np.diff(frequency[finite_frequency]) if frequency.ndim == 1 and np.count_nonzero(finite_frequency) > 1 else np.empty(0)
    duplicate_count = int(np.count_nonzero(differences == 0))
    if duplicate_count:
        warnings.append(f'{duplicate_count} frecvențe duplicate')
    return dict(
        valid=not warnings,
        warning_count=len(warnings),
        warnings=warnings,
        point_count=int(len(frequency)),
        frequency_order={-1: 'descending', 0: 'non_monotonic', 1: 'ascending'}.get(order, 'invalid'),
        duplicate_frequency_count=duplicate_count,
        nonfinite_frequency_count=nonfinite_frequency,
        nonfinite_value_count=nonfinite_values,
    )


def sparameter_metrics(frequency_hz, values, row=1, col=0, threshold_db=-3.0):
    """Calculate stable, report-friendly metrics for one Sij trace.

    All values are derived from the imported complex S-parameter.  No plot
    decimation, interpolation or windowing is used, so exported reports can
    be reproduced from the original source file.
    """
    frequency = np.asarray(frequency_hz, dtype=float)
    trace = np.asarray(values, dtype=complex)
    if frequency.ndim != 1 or trace.ndim != 1 or len(frequency) != len(trace):
        raise ValueError('Frecvența și parametrul S trebuie să aibă aceeași lungime.')
    finite = np.isfinite(frequency) & np.isfinite(trace.real) & np.isfinite(trace.imag)
    if not np.any(finite):
        raise ValueError('Parametrul S nu conține puncte finite.')
    frequency = frequency[finite]
    trace = trace[finite]
    order = np.argsort(frequency, kind='stable')
    frequency = frequency[order]
    trace = trace[order]
    magnitude_db = 20.0 * np.log10(np.maximum(np.abs(trace), 1e-15))
    minimum_index = int(np.argmin(magnitude_db))
    maximum_index = int(np.argmax(magnitude_db))
    peak_db = float(magnitude_db[maximum_index])
    passband = magnitude_db >= peak_db + float(threshold_db)
    passband_indices = np.flatnonzero(passband)
    if len(passband_indices):
        breaks = np.flatnonzero(np.diff(passband_indices) > 1)
        starts = np.r_[0, breaks + 1]
        stops = np.r_[breaks, len(passband_indices) - 1]
        longest = int(np.argmax(passband_indices[stops] - passband_indices[starts]))
        passband_indices = passband_indices[starts[longest]:stops[longest] + 1]
    passband_frequency = frequency[passband_indices]
    result = dict(
        parameter=f'S{row + 1}{col + 1}',
        minimum_db=float(magnitude_db[minimum_index]),
        minimum_frequency_hz=float(frequency[minimum_index]),
        maximum_db=peak_db,
        maximum_frequency_hz=float(frequency[maximum_index]),
        threshold_db=float(threshold_db),
        threshold_reference_db=peak_db + float(threshold_db),
        threshold_band_start_hz=float(passband_frequency[0]) if len(passband_frequency) else None,
        threshold_band_stop_hz=float(passband_frequency[-1]) if len(passband_frequency) else None,
        threshold_bandwidth_hz=float(passband_frequency[-1] - passband_frequency[0]) if len(passband_frequency) > 1 else 0.0,
        sample_count=int(len(frequency)),
    )
    if row == col:
        result['return_loss_min_db'] = float(-peak_db)
        result['return_loss_worst_db'] = float(-peak_db)
    else:
        result['insertion_loss_best_db'] = float(-peak_db)
        result['insertion_loss_worst_db'] = float(-np.min(magnitude_db))
    unique = np.concatenate(([True], np.diff(frequency) > 0))
    frequency = frequency[unique]
    trace = trace[unique]
    if len(frequency) >= 3:
        phase = np.unwrap(np.angle(trace))
        group_delay = -np.gradient(phase, 2.0 * np.pi * frequency)
        finite_delay = group_delay[np.isfinite(group_delay)]
        if len(finite_delay):
            result['group_delay_median_s'] = float(np.median(finite_delay))
            result['group_delay_min_s'] = float(np.min(finite_delay))
            result['group_delay_max_s'] = float(np.max(finite_delay))
    return result


def sparameter_impedance(values, z0=50.0):
    """Convert a reflection coefficient to complex impedance and admittance."""
    values = np.asarray(values, dtype=complex)
    if not np.isfinite(z0) or z0 <= 0:
        raise ValueError('Z0 trebuie să fie pozitiv și finit.')
    denominator = 1.0 - values
    impedance = np.full(values.shape, np.nan + 1j * np.nan, dtype=complex)
    valid = np.abs(denominator) > 1e-15
    impedance[valid] = z0 * (1.0 + values[valid]) / denominator[valid]
    admittance = np.full(values.shape, np.nan + 1j * np.nan, dtype=complex)
    valid_admittance = valid & (np.abs(impedance) > 1e-15)
    admittance[valid_admittance] = 1.0 / impedance[valid_admittance]
    return impedance, admittance


def apply_port_extension(frequency_hz, values, delay_s, row=1, col=0):
    """Move a reference plane by a scalar delay using the declared convention.

    A positive delay removes that much propagation delay from the imported
    trace.  Transmission terms receive exp(+j 2πfτ); reflection terms receive
    exp(+j 2πf·2τ).  This is a scalar port extension, not a substitute for a
    measured 2xThru or TRL calibration.
    """
    frequency = np.asarray(frequency_hz, dtype=float)
    values = np.asarray(values, dtype=complex)
    if frequency.shape != values.shape or not np.isfinite(delay_s):
        raise ValueError('Frecvența, parametrul S și delay-ul trebuie să fie valide și compatibile.')
    factor = 2.0 if row == col else 1.0
    return values * np.exp(1j * 2.0 * np.pi * frequency * float(delay_s) * factor)


def s_to_abcd(values, z0=50.0):
    """Convert a 2-port S matrix to ABCD parameters, point by point."""
    values=np.asarray(values,dtype=complex)
    if values.ndim!=3 or values.shape[1:]!=(2,2):raise ValueError('Conversia ABCD necesită o matrice S de 2 porturi.')
    if not np.isfinite(z0) or z0<=0:raise ValueError('Z0 trebuie să fie pozitiv și finit.')
    s11,s12,s21,s22=values[:,0,0],values[:,0,1],values[:,1,0],values[:,1,1]
    denominator=2*s21
    if np.any(np.abs(denominator)<1e-15):raise ValueError('Conversia ABCD este singulară deoarece S21 este zero.')
    abcd=np.empty_like(values)
    abcd[:,0,0]=((1+s11)*(1-s22)+s12*s21)/denominator
    abcd[:,0,1]=z0*((1+s11)*(1+s22)-s12*s21)/denominator
    abcd[:,1,0]=((1-s11)*(1-s22)-s12*s21)/(z0*denominator)
    abcd[:,1,1]=((1-s11)*(1+s22)+s12*s21)/denominator
    return abcd


def abcd_to_s(values, z0=50.0):
    """Convert ABCD parameters to a 2-port S matrix, point by point."""
    values=np.asarray(values,dtype=complex)
    if values.ndim!=3 or values.shape[1:]!=(2,2):raise ValueError('Conversia S necesită o matrice ABCD de 2 porturi.')
    a,b,c,d=values[:,0,0],values[:,0,1],values[:,1,0],values[:,1,1]
    denominator=a+b/z0+c*z0+d
    if np.any(np.abs(denominator)<1e-15):raise ValueError('Conversia S este singulară pentru cel puțin un punct.')
    result=np.empty_like(values)
    result[:,0,0]=(a+b/z0-c*z0-d)/denominator
    result[:,1,0]=2/denominator
    result[:,0,1]=2*(a*d-b*c)/denominator
    result[:,1,1]=(-a+b/z0-c*z0+d)/denominator
    return result


def deembed_2xthru(measured, thru, z0=50.0):
    """Remove a symmetric 2xThru fixture from a measured 2-port network.

    The 2xThru is split into two identical halves using an eigenvalue matrix
    square root in the ABCD domain.  This is deliberately labelled as a
    2xThru method: it is not TRL, SOLT, or a replacement for a validated
    calibration kit, and the returned diagnostics expose conditioning and
    branch ambiguity.
    """
    measured=np.asarray(measured,dtype=complex);thru=np.asarray(thru,dtype=complex)
    if measured.ndim!=3 or measured.shape[1:]!=(2,2) or thru.shape!=measured.shape:
        raise ValueError('Măsurarea și 2xThru trebuie să fie matrici S de aceeași dimensiune (N,2,2).')
    measured_abcd=s_to_abcd(measured,z0);thru_abcd=s_to_abcd(thru,z0);corrected=np.empty_like(measured)
    condition=[]
    for index,matrix in enumerate(thru_abcd):
        eigenvalues,eigenvectors=np.linalg.eig(matrix)
        if np.any(np.abs(eigenvalues)<1e-15):raise ValueError(f'2xThru singular la punctul {index}.')
        half=eigenvectors@np.diag(np.sqrt(eigenvalues))@np.linalg.inv(eigenvectors)
        condition.append(float(np.linalg.cond(half)))
        corrected_abcd=np.linalg.inv(half)@measured_abcd[index]@np.linalg.inv(half)
        corrected[index]=abcd_to_s(np.asarray([corrected_abcd]),z0)[0]
    return corrected,dict(method='symmetric_2xthru_abcd_sqrt',z0=float(z0),points=int(len(corrected)),max_half_condition=float(np.max(condition)),mean_half_condition=float(np.mean(condition)),warning='Requires a valid symmetric 2xThru; not a TRL/SOLT calibration.')


def evaluate_limit_line(frequency_hz, values_db, *, lower=None, upper=None):
    """Evaluate scalar or frequency-dependent limit lines without plotting."""
    frequency = np.asarray(frequency_hz, dtype=float)
    values = np.asarray(values_db, dtype=float)
    if frequency.ndim != 1 or values.shape != frequency.shape:
        raise ValueError('Frecvența și valorile limit line trebuie să aibă aceeași formă.')
    if lower is None and upper is None:
        raise ValueError('Este necesară cel puțin o limită inferioară sau superioară.')
    def line(value):
        if value is None:return None
        if np.isscalar(value):return np.full(len(frequency),float(value))
        array_value=np.asarray(value,dtype=float)
        if array_value.shape!=frequency.shape:raise ValueError('Limita dependentă de frecvență are dimensiune invalidă.')
        return array_value
    low,high=line(lower),line(upper)
    finite=np.isfinite(frequency)&np.isfinite(values)
    failing=np.zeros(len(frequency),dtype=bool)
    if low is not None:failing|=finite&(values<low)
    if high is not None:failing|=finite&(values>high)
    margins=[]
    if low is not None:margins.append(values-low)
    if high is not None:margins.append(high-values)
    margin=np.minimum.reduce(margins) if margins else np.full(len(values),np.nan)
    failed_indices=np.flatnonzero(failing)
    segments=[]
    if len(failed_indices):
        breaks=np.flatnonzero(np.diff(failed_indices)>1)
        starts=np.r_[0,breaks+1];stops=np.r_[breaks,len(failed_indices)-1]
        segments=[dict(start_hz=float(frequency[failed_indices[start]]),stop_hz=float(frequency[failed_indices[stop]]),points=int(stop-start+1)) for start,stop in zip(starts,stops)]
    finite_margin=margin[np.isfinite(margin)]
    return dict(pass_=not bool(np.any(failing)),failed_points=int(np.count_nonzero(failing)),total_points=int(np.count_nonzero(finite)),worst_margin_db=float(np.min(finite_margin)) if len(finite_margin) else None,segments=segments,lower=low,upper=high,failing=failing)


def sparameter_time_domain(frequency_hz, values, *, window='hann', points=None):
    """Create a band-pass time-domain trace from a frequency sweep.

    The result is explicitly marked band-pass because a sweep that does not
    start at DC cannot produce a true low-pass TDR response.  Missing or
    irregular frequency samples are linearly resampled only for the FFT; the
    original trace remains untouched.
    """
    frequency=np.asarray(frequency_hz,dtype=float); values=np.asarray(values,dtype=complex)
    valid=np.isfinite(frequency)&np.isfinite(values.real)&np.isfinite(values.imag)
    if frequency.ndim!=1 or values.ndim!=1 or frequency.shape!=values.shape or np.count_nonzero(valid)<4:
        raise ValueError('Transformarea în timp necesită cel puțin 4 puncte complexe finite.')
    frequency=frequency[valid];values=values[valid];order=np.argsort(frequency,kind='stable');frequency=frequency[order];values=values[order]
    unique=np.concatenate(([True],np.diff(frequency)>0));frequency=frequency[unique];values=values[unique]
    if len(frequency)<4:raise ValueError('Transformarea în timp necesită frecvențe distincte.')
    count=max(4,len(frequency));target=int(points or 1<<(count-1).bit_length())
    if target<4:target=4
    uniform=np.linspace(float(frequency[0]),float(frequency[-1]),target)
    real=np.interp(uniform,frequency,values.real);imag=np.interp(uniform,frequency,values.imag);trace=real+1j*imag
    if window.lower() in ('hann','hanning'):weights=np.hanning(target)
    elif window.lower() in ('blackman',):weights=np.blackman(target)
    elif window.lower() in ('rectangular','rect','none'):weights=np.ones(target)
    else:raise ValueError('Fereastra necunoscută. Folosește hann, blackman sau rectangular.')
    spectrum=trace*weights;response=np.fft.ifft(spectrum);df=float(uniform[1]-uniform[0]);time_axis=np.arange(target,dtype=float)/(target*df)
    return dict(time_s=time_axis,response=response,frequency_hz=uniform,window=window,df_hz=df,bandwidth_hz=float(uniform[-1]-uniform[0]),bandpass=True,source_frequency_start_hz=float(uniform[0]),source_frequency_stop_hz=float(uniform[-1]))


def time_gate(time_s, response, start_s, stop_s, window='rectangular'):
    """Apply a reversible display-time gate to a time-domain response."""
    time_axis=np.asarray(time_s,dtype=float);values=np.asarray(response,dtype=complex)
    if time_axis.ndim!=1 or values.shape!=time_axis.shape or not np.isfinite(start_s) or not np.isfinite(stop_s) or start_s>=stop_s:
        raise ValueError('Fereastra temporală este invalidă.')
    left,right=float(start_s),float(stop_s);weights=np.zeros(len(time_axis),dtype=float);inside=(time_axis>=left)&(time_axis<=right)
    if window.lower() in ('rectangular','rect','none'):weights[inside]=1.
    elif window.lower() in ('hann','hanning'):
        span=max(right-left,np.finfo(float).eps);phase=(time_axis[inside]-left)/span;weights[inside]=.5-.5*np.cos(2*np.pi*phase)
    elif window.lower()=='tukey':
        span=max(right-left,np.finfo(float).eps);phase=(time_axis[inside]-left)/span;alpha=.25;weights[inside]=np.where(phase<alpha/2,.5*(1+np.cos(2*np.pi*(phase/alpha-.5))),np.where(phase>1-alpha/2,.5*(1+np.cos(2*np.pi*(phase/alpha-1/alpha+.5))),1.))
    else:raise ValueError('Fereastră temporală necunoscută.')
    return values*weights,dict(start_s=left,stop_s=right,window=window,retained_points=int(np.count_nonzero(weights)),retained_fraction=float(np.mean(weights>0)))


def batch_sparameter_metrics(paths, parameter=(1,0), threshold_db=-3.0):
    """Load multiple files and return comparable metric records."""
    records=[]
    for path in paths:
        data=load_sparameter_file(path)
        row,col=parameter
        if (row,col) not in data.available_parameters:raise ValueError(f'{Path(path).name}: parametrul S{row+1}{col+1} lipsește.')
        records.append(dict(path=str(Path(path).resolve()),name=Path(path).name,parameter=data.label(row,col),validation=validate_sparameter_data(data.frequency_hz,data.values),metrics=sparameter_metrics(data.frequency_hz,data.values[:,row,col],row=row,col=col,threshold_db=threshold_db)))
    return records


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
