"""Local read-only resource monitor. Python 3 + psutil + Tkinter."""
import datetime as dt
import json
import math
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import psutil


def collect(path):
    usage = psutil.disk_usage(path)
    ram = psutil.virtual_memory()
    net = psutil.net_io_counters()
    return dict(time=dt.datetime.now().isoformat(timespec='seconds'),
                cpu=psutil.cpu_percent(interval=None), ram=ram.percent,
                ram_gb=round(ram.total/2**30, 2), disk=usage.percent,
                free_gb=round(usage.free/2**30, 2),
                sent_mb=round(net.bytes_sent/2**20, 2),
                recv_mb=round(net.bytes_recv/2**20, 2))


def save_records(path, records):
    Path(path).write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')


def load_records(path):
    records = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(records, list):
        raise ValueError('Очікується список записів')
    for item in records:
        if not isinstance(item, dict) or not isinstance(item.get('time'), str):
            raise ValueError('Некоректний запис')
        for key in ('cpu', 'ram', 'disk', 'ram_gb', 'free_gb', 'sent_mb', 'recv_mb'):
            v = item.get(key)
            if type(v) not in (int, float) or not math.isfinite(v) or v < 0 or (key in ('cpu','ram','disk') and v > 100):
                raise ValueError('Некоректне значення: ' + key)
    return records


class Monitor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('System Monitor | Моніторинг ресурсів')
        self.geometry('850x490')
        self.minsize(700, 400)
        self.records = []
        self.current = None
        self.path = tk.StringVar(value=os.path.abspath(os.sep))
        self.status = tk.StringVar(value='Готово')
        self.values = {k: tk.StringVar(value='—') for k in ('cpu','ram','disk','free','sent','recv')}
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Title.TLabel', font=('DejaVu Sans', 18, 'bold'))
        style.configure('Value.TLabel', font=('DejaVu Sans', 15))
        ttk.Label(self, text='Моніторинг стану комп’ютера', style='Title.TLabel').pack(anchor='w', padx=20, pady=(16,8))
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill='both', expand=True, padx=20, pady=8)
        self.pages = []
        for title in ('Огляд системи','Накопичувачі','Мережа','Журнал'):
            f = ttk.Frame(self.tabs, padding=16)
            self.tabs.add(f, text=title); self.pages.append(f)
        self.metric(self.pages[0], 'Завантаження процесора', 'cpu')
        self.metric(self.pages[0], 'Використання оперативної пам’яті', 'ram')
        ttk.Label(self.pages[0], text='Поточні показники; оновіть для нового вимірювання.').pack(anchor='w', pady=12)
        p = self.pages[1]
        ttk.Label(p,text='Шлях для перевірки:').pack(anchor='w')
        row=ttk.Frame(p); row.pack(fill='x', pady=8)
        ttk.Entry(row,textvariable=self.path).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Обрати папку', command=self.choose).pack(side='left',padx=8)
        self.metric(p,'Заповненість накопичувача','disk')
        self.metric(p,'Вільний простір','free')
        self.metric(self.pages[2],'Передано даних (сукупний лічильник)','sent')
        self.metric(self.pages[2],'Отримано даних (сукупний лічильник)','recv')
        ttk.Label(self.pages[2],text='Лічильники ОС; не є вимірюванням швидкості інтернету.').pack(anchor='w', pady=12)
        p=self.pages[3]
        self.tree=ttk.Treeview(p, columns=('time','cpu','ram','disk'),show='headings',height=7)
        for key,title,width in [('time','Час',230),('cpu','ЦП, %',90),('ram','RAM, %',90),('disk','Диск, %',90)]:
            self.tree.heading(key,text=title); self.tree.column(key,width=width,anchor='center')
        self.tree.pack(fill='both',expand=True)
        row=ttk.Frame(p);row.pack(fill='x',pady=8)
        for label,cmd in [('Додати запис',self.add_record),('Зберегти JSON',self.save),('Відкрити JSON',self.load)]:
            ttk.Button(row,text=label,command=cmd).pack(side='left',padx=4)
        row=ttk.Frame(self);row.pack(fill='x',padx=20,pady=(0,12))
        ttk.Button(row,text='Оновити показники',command=self.refresh).pack(side='left')
        ttk.Label(row,textvariable=self.status).pack(side='left',padx=12)
        psutil.cpu_percent(interval=None)
        self.after(200,self.refresh)

    def metric(self,parent,label,key):
        ttk.Label(parent,text=label).pack(anchor='w',pady=(8,2))
        ttk.Label(parent,textvariable=self.values[key],style='Value.TLabel').pack(anchor='w',pady=(0,8))

    def choose(self):
        path=filedialog.askdirectory()
        if path: self.path.set(path); self.refresh()

    def refresh(self):
        try:
            x=collect(self.path.get())
            self.current=x
            for key,val in [('cpu',f'{x["cpu"]:.1f} %'),('ram',f'{x["ram"]:.1f} % / {x["ram_gb"]} ГіБ'),('disk',f'{x["disk"]:.1f} %'),('free',f'{x["free_gb"]} ГіБ'),('sent',f'{x["sent_mb"]} МіБ'),('recv',f'{x["recv_mb"]} МіБ')]: self.values[key].set(val)
            self.status.set('Оновлено: '+x['time'])
            return True
        except (OSError, ValueError, psutil.Error) as e:
            self.current=None
            for v in self.values.values(): v.set('—')
            self.status.set('Не вдалося отримати показники')
            messagebox.showerror('Помилка',str(e),parent=self)
            return False

    def render_records(self):
        self.tree.delete(*self.tree.get_children())
        for x in self.records: self.tree.insert('', 'end',values=(x['time'],x['cpu'],x['ram'],x['disk']))

    def add_record(self):
        if self.refresh():
            self.records.append(self.current.copy());self.render_records();self.status.set('Запис додано')

    def save(self):
        p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
        if p:
            try: save_records(p,self.records);self.status.set('Журнал збережено')
            except OSError as e: messagebox.showerror('Помилка',str(e),parent=self)

    def load(self):
        p=filedialog.askopenfilename(filetypes=[('JSON','*.json')])
        if p:
            try: self.records=load_records(p);self.render_records();self.status.set('Журнал завантажено')
            except (OSError, ValueError) as e: messagebox.showerror('Помилка',str(e),parent=self)

if __name__ == '__main__':
    Monitor().mainloop()
