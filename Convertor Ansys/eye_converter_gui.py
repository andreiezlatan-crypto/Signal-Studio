#!/usr/bin/env python3
"""CSV -> Ansys. Launch: python3 eye_converter_gui.py."""
from __future__ import annotations

import contextlib
import csv
import io
import math
import queue
import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from convert_eye_csv_for_ansys import (
    convert, detect_delimiter, open_text, TIME_UNITS, VOLT_UNITS, _kind, analyze_source,
)

FORMAT_LABELS = {"Automat": "auto", "Eye-grid (metadate)": "eye",
                 "Tabel timp / tensiune": "table", "Matrice cu axe": "matrix"}
DELIMITER_LABELS = {"Automat": "auto", "Virgula ,": ",", "Punct si virgula ;": ";",
                    "TAB": "\t", "Bara |": "|"}
PRESETS = {
    "auto": ("Automat / altele", "Detecteaza structura si unitatile din fisier.", ()),
    "pcie": ("PCIe", "Pentru exporturi PCIe; sugereaza canalul diferential daca este unic.",
             (r"\b(?:vdiff|diff|differential|pcie)\b",)),
    "ddr": ("DDR / RAM", "Pentru DDR/RAM; alege DQ, DQS sau alt semnal din lista.",
            (r"\b(?:dq\d*|dqs\d*|ddr\d*|dram)\b",)),
    "ethernet": ("Ethernet", "Pentru exporturi Ethernet; sugereaza MDI sau semnalul diferential.",
                 (r"\b(?:mdi\d*|ethernet|eth|diff|differential)\b",)),
    "usb": ("USB", "Pentru exporturi USB; sugereaza canalul diferential daca este unic.",
            (r"\b(?:usb|vdiff|diff|differential)\b",)),
    "manual": ("Manual", "Alege explicit formatul, coloanele, unitatile si scarile.", ()),
}
AUTO_CHANNEL = "Automat (din fisier)"
IMPORT_MODES = {
    "Complet (fara reducere)": None,
    "Eye-grid rapid: max. 50.000 puncte": 50000,
    "Eye-grid previzualizare: max. 20.000 puncte": 20000,
    "Eye-grid detaliat: max. 100.000 puncte": 100000,
    "Eye-grid detaliat: max. 150.000 puncte": 150000,
    "Personalizat (eye-grid)": "custom",
}


def suggest_channel(headers, preset):
    """A suggestion is safe only when one matching voltage channel exists."""
    generic = [i for i, h in enumerate(headers) if _kind(h) == "voltage"]
    if len(generic) == 1:
        return generic[0]
    patterns = PRESETS[preset][2]
    matches = [i for i, h in enumerate(headers)
               if _kind(h) not in ("time", "population")
               and any(re.search(pattern, h.replace("_", " "), re.I) for pattern in patterns)]
    return matches[0] if len(matches) == 1 else None


def inspect_source(path: Path, delimiter="auto"):
    """Read only a bounded preview; conversion validates the entire file."""
    sep = detect_delimiter(path) if delimiter == "auto" else delimiter
    preview, headers, mode = [], [], "table"
    with open_text(path) as f:
        reader = csv.reader(f, delimiter=sep, strict=True)
        for _, row in zip(range(80), reader):
            if not row or not any(c.strip() for c in row):
                continue
            row = [c.strip() for c in row]
            if row[0].lower().startswith("sep="):
                continue
            preview.append(row)
            if "time_per_column" in row[0].lower():
                mode = "eye"
                break
            if "time" in [_kind(h) for h in row]:
                headers = row
                break
            if not row[0]:
                mode = "matrix"
                break
    return sep, mode, headers


def run_conversion(src: Path, out_dir: Path, skip_zero: bool,
                   time_scale: float, volt_scale: float, **options):
    limit = options.get("max_eye_points")
    suffix = f"_ansys_fast_{limit}.csv" if limit else "_ansys_import.csv"
    out = out_dir / (src.stem + suffix)
    log = io.StringIO()
    with contextlib.redirect_stderr(log):
        rows = convert(src, out, skip_zero, time_scale, volt_scale, **options)
    return out, rows, log.getvalue().strip()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CSV -> Ansys")
        self.minsize(790, 570)
        self.columnconfigure(0, weight=1)
        self.src, self.dst = tk.StringVar(), tk.StringVar()
        self.preset = tk.StringVar(value="auto")
        self.profile_hint = tk.StringVar(value=PRESETS["auto"][1])
        self.file_info = tk.StringVar(value="Alege un fisier pentru detectarea formatului si a canalelor.")
        self.channel = tk.StringVar(value=AUTO_CHANNEL)
        self.skip_zero = tk.BooleanVar(value=True)
        self.import_mode = tk.StringVar(value="Complet (fara reducere)")
        self.custom_limit = tk.StringVar(value="100000")
        self.point_info = tk.StringVar(value="Numarul punctelor va fi calculat automat.")
        self.count_results = queue.Queue()
        self.count_revision = 0
        self.count_after = None
        self.source_stats = None
        self.time_scale, self.volt_scale = tk.StringVar(value="1"), tk.StringVar(value="1")
        self.format = tk.StringVar(value="Automat")
        self.delimiter = tk.StringVar(value="Automat")
        self.decimal = tk.StringVar(value="auto")
        self.time_unit, self.volt_unit = tk.StringVar(value="auto"), tk.StringVar(value="auto")
        self.time_column, self.voltage_column, self.population_column = (
            tk.StringVar(), tk.StringVar(), tk.StringVar())
        self.results = queue.Queue()
        self.headers = []
        self.channel_map = {}
        self.inspected_path = None
        self.advanced_window = None
        self.busy = False
        self.output_path = None
        self.editables = []

        frm = ttk.Frame(self, padding=18)
        frm.grid(sticky="nsew")
        frm.columnconfigure(1, weight=1)
        pad = {"padx": 5, "pady": 6}
        ttk.Label(frm, text="CSV pentru Ansys", font=("", 19, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(frm, text="1. Alege semnalul   /   2. Selecteaza fisierul   /   3. Converteste").grid(
            row=1, column=0, columnspan=3, sticky="w", **pad)

        profiles = ttk.LabelFrame(frm, text="Tipul semnalului", padding=10)
        profiles.grid(row=2, column=0, columnspan=3, sticky="ew", **pad)
        for i, (key, (label, _, _)) in enumerate(PRESETS.items()):
            button = ttk.Radiobutton(profiles, text=label, variable=self.preset,
                                     value=key, command=self.apply_preset)
            button.grid(row=i//3, column=i%3, sticky="w", padx=16, pady=5)
            self.editables.append(button)
        ttk.Label(profiles, textvariable=self.profile_hint, wraplength=700).grid(
            row=2, column=0, columnspan=3, sticky="w", padx=16, pady=6)
        for row, label, var, action in (
            (3, "Fisier CSV:", self.src, self.pick_file),
            (4, "Salveaza in:", self.dst, self.pick_folder),
        ):
            ttk.Label(frm, text=label).grid(row=row, column=0, sticky="w", **pad)
            entry = ttk.Entry(frm, textvariable=var, width=53)
            entry.grid(row=row, column=1, sticky="ew", **pad)
            button = ttk.Button(frm, text="Alege...", command=action)
            button.grid(row=row, column=2, **pad)
            self.editables.extend((entry, button))

        ttk.Label(frm, text="Semnal / canal:").grid(row=5, column=0, sticky="w", **pad)
        self.channel_box = ttk.Combobox(frm, textvariable=self.channel, values=[AUTO_CHANNEL], state="readonly")
        self.channel_box.grid(row=5, column=1, sticky="ew", **pad)
        self.channel_box.bind("<<ComboboxSelected>>", self.select_channel)
        self.src_entry_refresh = ttk.Button(frm, text="Detecteaza", command=self.refresh_source)
        self.src_entry_refresh.grid(row=5, column=2, **pad)
        self.editables.append(self.src_entry_refresh)
        ttk.Label(frm, textvariable=self.file_info, wraplength=730, justify="left").grid(
            row=6, column=0, columnspan=3, sticky="w", **pad)

        self.settings_summary = tk.StringVar()
        ttk.Label(frm, textvariable=self.settings_summary, wraplength=730).grid(
            row=7, column=0, columnspan=3, sticky="w", **pad)
        self.advanced_btn = ttk.Button(frm, text="Setari manuale...", command=self.show_advanced)
        ttk.Label(frm, text="Marime import:").grid(row=8, column=0, sticky="w", **pad)
        self.import_box = ttk.Combobox(frm, textvariable=self.import_mode,
                                      values=list(IMPORT_MODES), state="readonly")
        self.import_box.grid(row=8, column=1, columnspan=2, sticky="ew", **pad)
        ttk.Label(frm, text="Limita proprie:").grid(row=9, column=0, sticky="w", **pad)
        custom = ttk.Entry(frm, textvariable=self.custom_limit, width=15)
        custom.grid(row=9, column=1, sticky="w", **pad)
        self.editables.append(custom)
        ttk.Label(frm, text="puncte (alege Personalizat)").grid(row=9, column=2, **pad)
        ttk.Label(frm, textvariable=self.point_info, wraplength=730).grid(
            row=10, column=0, columnspan=3, sticky="w", **pad)
        self.advanced_btn.grid(row=11, column=0, sticky="w", **pad)
        self.editables.append(self.advanced_btn)
        self.preview_btn = ttk.Button(frm, text="Vezi fisierul", command=self.preview)
        self.preview_btn.grid(row=11, column=1, sticky="w", **pad)
        self.editables.append(self.preview_btn)
        self.btn = ttk.Button(frm, text="Converteste CSV", command=self.start)
        self.btn.grid(row=11, column=2, sticky="e", **pad)
        self.progress = ttk.Progressbar(frm, mode="indeterminate")
        self.progress.grid(row=12, column=0, columnspan=3, sticky="ew", **pad)
        self.status = tk.StringVar(value="Iesirea va fi salvata langa sursa, daca nu alegi alt folder.")
        ttk.Label(frm, textvariable=self.status, wraplength=730, justify="left").grid(
            row=13, column=0, columnspan=3, sticky="w", **pad)
        for var in (self.format, self.time_unit, self.volt_unit, self.time_scale,
                    self.volt_scale, self.skip_zero, self.time_column,
                    self.voltage_column, self.population_column, self.decimal, self.delimiter,
                    self.import_mode):
            var.trace_add("write", self.update_summary)
        for var in (self.src, self.format, self.delimiter, self.decimal, self.time_unit,
                    self.volt_unit, self.time_scale, self.volt_scale, self.time_column,
                    self.voltage_column, self.population_column, self.skip_zero):
            var.trace_add("write", self.schedule_count)
        self.import_mode.trace_add("write", self.update_point_hint)
        self.custom_limit.trace_add("write", self.update_point_hint)
        self.after(150, self.poll_counts)
        self.update_summary()

    def chosen_limit(self):
        value = IMPORT_MODES[self.import_mode.get()]
        if value == "custom":
            text = self.custom_limit.get().strip().replace(" ", "").replace(".", "")
            if not text.isdigit() or int(text) < 1:
                raise ValueError("Introdu o limita intreaga pozitiva, de exemplu 150000.")
            return int(text)
        return value

    def schedule_count(self, *_):
        self.count_revision += 1
        self.source_stats = None
        if self.count_after:
            self.after_cancel(self.count_after)
        self.count_after = self.after(600, self.launch_count)

    def launch_count(self):
        self.count_after = None
        if not self.src.get().strip():
            return
        try:
            ts, vs, options = self.conversion_options(ignore_limit=True)
        except (ValueError, KeyError):
            self.point_info.set("Corecteaza setarile pentru a numara punctele.")
            return
        options.pop("max_eye_points", None)
        options.update(time_scale=ts, volt_scale=vs, skip_zero=self.skip_zero.get())
        revision, path = self.count_revision, Path(self.src.get().strip())
        self.point_info.set("Se numara punctele din fisier...")
        def work():
            try:
                result = analyze_source(path, **options)
                self.count_results.put((revision, result, None))
            except Exception as exc:
                self.count_results.put((revision, None, str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def poll_counts(self):
        try:
            while True:
                revision, stats, error = self.count_results.get_nowait()
                if revision != self.count_revision:
                    continue
                self.source_stats = stats
                if error:
                    self.point_info.set("Numarare indisponibila: " + error)
                else:
                    self.update_point_hint()
        except queue.Empty:
            pass
        self.after(150, self.poll_counts)

    def update_point_hint(self, *_):
        if not self.source_stats:
            return
        stats = self.source_stats
        try:
            limit = self.chosen_limit()
            budget = min(stats["eligible"], limit) if limit else stats["eligible"]
            self.point_info.set(f"Sursa: {stats['points']:,} puncte; nenule: {stats['nonzero']:,}. "
                f"Export: {'cel mult ' if limit else ''}{budget:,} puncte. "
                "Numarul exact dupa grupare apare la final.")
        except ValueError as exc:
            self.point_info.set(str(exc))

    def update_summary(self, *_):
        extra = " / coloane personalizate" if any(
            v.get() for v in (self.time_column, self.voltage_column, self.population_column)) else ""
        self.settings_summary.set(
            f"Format: {self.format.get()} / timp: {self.time_unit.get()} / tensiune: {self.volt_unit.get()}"
            f" / scari: {self.time_scale.get()} si {self.volt_scale.get()}{extra}\n"
            "Unitati auto: citite din antet; fara unitati in fisier se presupun s si V.")
        if IMPORT_MODES[self.import_mode.get()]:
            self.settings_summary.set(self.settings_summary.get() +
                "\nReducere eye-grid: suma populatiilor pastrata, rezolutie mai mica (pentru vizualizare).")

    def apply_preset(self):
        if self.busy:
            return
        key = self.preset.get()
        self.profile_hint.set(PRESETS[key][1])
        if key == "manual":
            self.show_advanced()
            return
        for var, value in (
            (self.format, "Automat"), (self.delimiter, "Automat"),
            (self.decimal, "auto"), (self.time_unit, "auto"), (self.volt_unit, "auto"),
            (self.time_scale, "1"), (self.volt_scale, "1"),
            (self.time_column, ""), (self.voltage_column, ""), (self.population_column, ""),
        ):
            var.set(value)
        self.skip_zero.set(True)
        self.channel.set(AUTO_CHANNEL)
        self.refresh_source(quiet=True)

    @staticmethod
    def combo(parent, label, variable, values, row, col=0, width=25):
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=6, pady=6)
        box = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly", width=width)
        box.grid(row=row, column=col+1, padx=6, pady=6)
        return box

    def show_advanced(self):
        if self.busy:
            return
        if self.advanced_window and self.advanced_window.winfo_exists():
            self.advanced_window.lift()
            return
        win = self.advanced_window = tk.Toplevel(self)
        win.title("Setari manuale")
        win.transient(self)
        win.grab_set()
        frm = ttk.Frame(win, padding=14)
        frm.pack(fill="both", expand=True)
        self.combo(frm, "Format", self.format, list(FORMAT_LABELS), 0)
        self.combo(frm, "Separator CSV", self.delimiter, list(DELIMITER_LABELS), 1)
        self.combo(frm, "Separator zecimal", self.decimal, ["auto", ".", ","], 2)
        self.combo(frm, "Unitatea timpului", self.time_unit, ["auto", *TIME_UNITS], 3)
        self.combo(frm, "Unitatea tensiunii", self.volt_unit, ["auto", *VOLT_UNITS], 4)
        for row, label, var in (
            (5, "Multiplicator timp", self.time_scale), (6, "Multiplicator tensiune", self.volt_scale),
            (7, "Coloana timp", self.time_column), (8, "Coloana tensiune", self.voltage_column),
            (9, "Coloana populatie", self.population_column),
        ):
            ttk.Label(frm, text=label).grid(row=row, column=0, sticky="w", padx=6, pady=5)
            ttk.Entry(frm, textvariable=var, width=28).grid(row=row, column=1, padx=6, pady=5)
        ttk.Label(frm, text="Coloane: gol = automat; altfel numar de la 1 sau antet exact.\n"
                  "Populatie: none = un punct pentru fiecare esantion.\n"
                  "Unitatile se aplica inaintea multiplicatorilor.").grid(
            row=10, column=0, columnspan=2, sticky="w", padx=6, pady=8)
        ttk.Checkbutton(frm, text="Omite doar punctele cu Population = 0",
                        variable=self.skip_zero).grid(row=11, column=0, columnspan=2, sticky="w", padx=6)
        ttk.Button(frm, text="Gata", command=win.destroy).grid(row=12, column=0, columnspan=2, pady=12)

    def pick_file(self):
        path = filedialog.askopenfilename(title="Alege datele CSV",
                    filetypes=[("Date text", "*.csv *.CSV *.tsv *.txt"), ("Toate fisierele", "*.*")])
        if path:
            self.src.set(path)
            self.refresh_source()

    def pick_folder(self):
        path = filedialog.askdirectory(title="Folder export")
        if path:
            self.dst.set(path)

    def refresh_source(self, quiet=False):
        if self.busy:
            return
        if not self.src.get().strip():
            return
        try:
            path = Path(self.src.get().strip()).resolve()
            sep, mode, headers = inspect_source(path, DELIMITER_LABELS[self.delimiter.get()])
        except (OSError, ValueError, csv.Error) as exc:
            self.headers = []
            self.channel_map = {}
            self.channel_box.configure(values=[AUTO_CHANNEL])
            self.channel.set(AUTO_CHANNEL)
            self.inspected_path = None
            self.file_info.set("Nu am putut detecta fisierul: " + str(exc))
            if not quiet:
                messagebox.showerror("Detectare CSV", str(exc))
            return
        previous = self.channel.get()
        self.headers = headers
        self.channel_map = {f"{i+1}. {h}": str(i+1) for i, h in enumerate(headers)
                            if _kind(h) not in ("time", "population") and h}
        labels = [AUTO_CHANNEL, *self.channel_map]
        self.channel_box.configure(values=labels)
        if previous in self.channel_map:
            self.channel.set(previous)
        else:
            suggested = suggest_channel(headers, self.preset.get())
            label = f"{suggested+1}. {headers[suggested]}" if suggested is not None else AUTO_CHANNEL
            self.channel.set(label)
        self.inspected_path = path
        sep_label = {",": "virgula", ";": "punct si virgula", "\t": "TAB", "|": "|"}.get(sep, sep)
        mode_label = {"eye": "eye-grid", "table": "tabel", "matrix": "matrice cu axe"}[mode]
        self.file_info.set(f"Detectat: {mode_label} / separator: {sep_label}. "
                           + ("Alege canalul dorit din lista." if len(self.channel_map)>1 else
                              "Canalul si unitatile se verifica la conversie."))
        if self.preset.get() != "manual":
            self.voltage_column.set(self.channel_map.get(self.channel.get(), ""))

    def select_channel(self, _=None):
        self.voltage_column.set(self.channel_map.get(self.channel.get(), ""))

    def preview(self):
        try:
            with open_text(Path(self.src.get().strip())) as stream:
                sample = "".join(line for _, line in zip(range(25), stream))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Previzualizare", str(exc))
            return
        win = tk.Toplevel(self)
        win.title("Primele 25 linii din sursa")
        text = tk.Text(win, width=100, height=27, wrap="none")
        scroll = ttk.Scrollbar(win, orient="horizontal", command=text.xview)
        text.configure(xscrollcommand=scroll.set)
        text.pack(fill="both", expand=True); scroll.pack(fill="x")
        text.insert("1.0", sample); text.configure(state="disabled")

    def conversion_options(self, ignore_limit=False):
        ts, vs = (float(v.get().replace(",", ".")) for v in (self.time_scale, self.volt_scale))
        if not all(math.isfinite(x) and x > 0 for x in (ts, vs)):
            raise ValueError("Multiplicatorii trebuie sa fie numere finite, strict pozitive.")
        options = dict(input_format=FORMAT_LABELS[self.format.get()],
            delimiter=DELIMITER_LABELS[self.delimiter.get()], decimal=self.decimal.get(),
            time_unit=self.time_unit.get(), volt_unit=self.volt_unit.get(),
            time_column=self.time_column.get().strip() or None,
            voltage_column=self.voltage_column.get().strip() or None,
            population_column=self.population_column.get().strip() or None,
            max_eye_points=None if ignore_limit else self.chosen_limit())
        return ts, vs, options

    def set_busy(self, busy):
        self.busy = busy
        for widget in self.editables:
            widget.state(["disabled"] if busy else ["!disabled"])
        self.channel_box.configure(state="disabled" if busy else "readonly")
        self.import_box.configure(state="disabled" if busy else "readonly")
        self.btn.state(["disabled"] if busy else ["!disabled"])
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def start(self):
        src = self.src.get().strip()
        if not src:
            messagebox.showwarning("Alege fisierul", "Selecteaza mai intai fisierul CSV.")
            return
        if self.inspected_path != Path(src).resolve():
            self.refresh_source(quiet=True)
        try:
            ts, vs, options = self.conversion_options()
        except (ValueError, KeyError) as exc:
            messagebox.showwarning("Setari invalide", str(exc))
            return
        dst = Path(self.dst.get().strip()) if self.dst.get().strip() else Path(src).resolve().parent
        self.set_busy(True)
        self.status.set("Se converteste...")
        threading.Thread(target=self.worker,
            args=(Path(src), dst, self.skip_zero.get(), ts, vs, options), daemon=True).start()
        self.after(100, self.poll)

    def worker(self, src, dst, skip_zero, ts, vs, options):
        try:
            out, rows, log = run_conversion(src, dst, skip_zero, ts, vs, **options)
            self.results.put((f"Gata! {rows} puncte exportate.\n{out}\n{log}", None))
        except Exception as exc:
            self.results.put((None, str(exc)))

    def poll(self):
        try:
            ok, error = self.results.get_nowait()
        except queue.Empty:
            self.after(100, self.poll)
            return
        self.set_busy(False)
        self.status.set("Eroare: " + error if error else ok)
        if error:
            messagebox.showerror("Conversie esuata",
                str(error) + "\n\nAlege canalul sau deschide Setari manuale pentru acest export.")


if __name__ == "__main__":
    App().mainloop()
