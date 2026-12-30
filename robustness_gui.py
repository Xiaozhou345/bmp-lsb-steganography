"""Compare a saved carrier with Paint-processed BMP files in a small Tk window."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from bmp_lsb import BMP
from carrier_metadata import read_length


class RobustnessWindow:
    def __init__(self, parent):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title('JPEG 往返与剪裁（附加②③）')
        self.window.geometry('1050x700+220+120')
        self.window.minsize(880, 580)
        self.window.transient(parent)

        self.carrier = None
        self.expected = None
        self.length = None
        self.photos = {}
        self.result_labels = {}
        self.result_previews = {}

        ttk.Label(
            self.window,
            text='先选主界面保存的嵌入载体，再选择在画图中处理并另存为 BMP 的结果。',
            padding=(14, 12), wraplength=1000,
        ).pack(fill='x')

        source = ttk.LabelFrame(self.window, text='原始嵌入载体', padding=10)
        source.pack(fill='x', padx=12, pady=(0, 10))
        ttk.Button(source, text='选择载体 BMP', command=self.open_carrier).pack(side='left')
        self.source_info = tk.StringVar(value='尚未选择；消息长度将从 BMP 配套记录中读取。')
        ttk.Label(source, textvariable=self.source_info, padding=(10, 0),
                  wraplength=790).pack(side='left', fill='x', expand=True)

        columns = ttk.Frame(self.window, padding=(12, 0, 12, 10))
        columns.pack(fill='both', expand=True)
        columns.columnconfigure((0, 1), weight=1, uniform='result')
        columns.rowconfigure(0, weight=1)
        for column, (key, title, button_text) in enumerate((
                ('jpeg', '附加②：JPEG 往返', '选择 JPEG 转回的 BMP'),
                ('crop', '附加③：画图剪裁', '选择剪裁后的 BMP'))):
            group = ttk.LabelFrame(columns, text=title, padding=10)
            group.grid(row=0, column=column, sticky='nsew', padx=4)
            group.columnconfigure(0, weight=1)
            group.rowconfigure(2, weight=1)
            ttk.Button(group, text=button_text,
                       command=lambda which=key: self.open_result(which)).grid(
                           row=0, column=0, sticky='w')
            self.result_labels[key] = tk.StringVar(value='尚未选择结果图。')
            ttk.Label(group, textvariable=self.result_labels[key], wraplength=450,
                      padding=(0, 8)).grid(row=1, column=0, sticky='w')
            preview = ttk.Label(group, text='结果图预览', anchor='center')
            preview.grid(row=2, column=0, sticky='nsew')
            self.result_previews[key] = preview
            output = tk.Text(group, height=8, wrap='word', state='disabled')
            output.grid(row=3, column=0, sticky='ew', pady=(8, 0))
            self.result_labels[key + '_text'] = output

        ttk.Label(
            self.window,
            text='说明：JPEG 和剪裁由画图完成。本窗口读取处理后的 BMP，并用原载体记录的长度提取；乱码会显示替代字符和原始字节 HEX。',
            padding=(16, 0, 16, 12), wraplength=1000,
        ).pack(fill='x')

    def open_carrier(self):
        path = filedialog.askopenfilename(
            parent=self.window, title='选择主界面保存的嵌入载体',
            filetypes=[('BMP 图片', '*.bmp')])
        if not path:
            return
        try:
            bmp = BMP.open(path)
            length = read_length(path, bmp)
            if length is None or length <= 0:
                raise ValueError('这个 BMP 没有匹配的长度记录。请选主界面“③保存载体”生成的原始嵌入载体，并保留同名 .bmp.lsb.json 文件。')
            expected = bmp.extract(length)
        except (ValueError, OSError) as exc:
            messagebox.showerror('无法读取载体', str(exc), parent=self.window)
            return
        self.carrier, self.expected, self.length = bmp, expected, length
        self.source_info.set(f'{Path(path).name} ｜ {bmp.width}×{bmp.height} ｜ {length} 字节')
        for key in ('jpeg', 'crop'):
            self.result_labels[key].set('请选择画图处理后另存的 BMP。')
            self.result_previews[key].configure(image='', text='结果图预览')
            self.photos.pop(key, None)
            self._set_text(key, '')

    def open_result(self, key):
        if self.carrier is None:
            messagebox.showinfo('先选原始载体', '先选主界面保存的嵌入载体，界面才能自动读取消息长度。',
                                parent=self.window)
            return
        path = filedialog.askopenfilename(
            parent=self.window, title='选择画图处理后的 BMP',
            filetypes=[('BMP 图片', '*.bmp')])
        if not path:
            return
        try:
            bmp = BMP.open(path)
            extracted_length = min(self.length, bmp.capacity)
            payload = bmp.extract(extracted_length)
        except (ValueError, OSError) as exc:
            messagebox.showerror('无法读取结果图', str(exc), parent=self.window)
            return

        expected = self.expected[:len(payload)]
        errors = sum((got ^ want).bit_count()
                     for got, want in zip(payload, expected))
        total_bits = len(payload) * 8
        correct_bytes = sum(got == want for got, want in zip(payload, expected))
        ber = errors / total_bits if total_bits else 0.0
        text = payload.decode('utf-8', errors='replace')
        if '\ufffd' in text:
            content = ('提取内容（乱码按替代字符显示）：\n' + text +
                       '\n\n原始字节（HEX）：\n' + payload.hex(' '))
        else:
            content = '提取内容（UTF-8）：\n' + text
        if len(payload) < self.length:
            content += f'\n\n注意：当前载体容量只够提取 {len(payload)} / {self.length} 字节。'
        exact = payload == self.expected
        status = '完整一致' if exact else '与原文不一致'
        summary = (f'{Path(path).name} ｜ {bmp.width}×{bmp.height} ｜ {status}\n'
                   f'错误比特：{errors}/{total_bits} ｜ BER：{ber:.4f} ｜ '
                   f'相同字节：{correct_bytes}/{len(payload)} ｜ 提取 {len(payload)}/{self.length} 字节')
        self.result_labels[key].set(summary)
        self._set_text(key, content)
        try:
            photo = tk.PhotoImage(data=bmp.ppm(440, 300), format='PPM')
            self.photos[key] = photo
            self.result_previews[key].configure(image=photo, text='')
        except tk.TclError:
            self.result_previews[key].configure(image='', text='预览不可用')

    def _set_text(self, key, value):
        widget = self.result_labels[key + '_text']
        widget.configure(state='normal')
        widget.delete('1.0', 'end')
        widget.insert('1.0', value)
        widget.configure(state='disabled')


def run(parent):
    RobustnessWindow(parent)
