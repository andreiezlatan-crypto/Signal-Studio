"""Small independent desktop front-end; processing runs outside the GUI thread."""
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog
from prepare_import import prepare_bundle


def main():
    root=tk.Tk();root.title('Ansys 2026 — Import integral, fara pierderi');root.geometry('800x350')
    host=ttk.Frame(root,padding=18);host.pack(fill='both',expand=True)
    source=tk.StringVar();destination=tk.StringVar();status=tk.StringVar(value='Selecteaza exportul eye de pe osciloscop.')
    results=queue.Queue();busy=False
    ttk.Label(host,text='Toate celulele originale, inclusiv zero. Fara agregare sau reducere de rezolutie.',wraplength=750).pack(anchor='w',pady=(0,15))
    def choose_source():
        path=filedialog.askopenfilename(filetypes=[('Eye CSV','*.csv *.CSV *.tab'),('Toate','*')])
        if path:
            source.set(path);p=Path(path);destination.set(str(p.with_name(p.stem+'_AEDT_INTEGRAL')))
    def choose_destination():
        path=filedialog.askdirectory(title='Alege folderul parinte al pachetului')
        if path:destination.set(str(Path(path)/((Path(source.get()).stem or 'eye')+'_AEDT_INTEGRAL')))
    for title,value,callback in (('Sursa eye-grid',source,choose_source),('Folder rezultat nou',destination,choose_destination)):
        ttk.Label(host,text=title).pack(anchor='w');row=ttk.Frame(host);row.pack(fill='x',pady=(3,10))
        ttk.Entry(row,textvariable=value).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Alege...',command=callback).pack(side='right',padx=(8,0))
    bar=ttk.Progressbar(host,mode='indeterminate');bar.pack(fill='x',pady=6)
    ttk.Label(host,textvariable=status,wraplength=750).pack(anchor='w',pady=8)
    def start():
        nonlocal busy
        if busy:return
        a=source.get().strip();b=destination.get().strip()
        if not a or not b:status.set('Alege sursa si un folder rezultat nou.');return
        busy=True;button.state(['disabled']);bar.start(15)
        def work():
            try:
                data=prepare_bundle(a,b,progress=lambda text:results.put(('progress',text)))
                results.put(('done','Gata: %s celule verificate individual. Pachet: %s'%(data['checked_cells'],b)))
            except Exception as exc:results.put(('error',str(exc)))
        # A close of the window does not interrupt a file write halfway through.
        threading.Thread(target=work,daemon=False).start()
    button=ttk.Button(host,text='Pregateste si verifica TOATE datele',command=start);button.pack(anchor='e',pady=8)
    def poll():
        nonlocal busy
        try:
            while True:
                kind,message=results.get_nowait();status.set(message)
                if kind!='progress':busy=False;bar.stop();button.state(['!disabled'])
        except queue.Empty:pass
        root.after(100,poll)
    root.after(100,poll);root.mainloop()


if __name__=='__main__':main()
