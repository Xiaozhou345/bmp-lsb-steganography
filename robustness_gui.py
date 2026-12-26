"""B 部分：JPEG 往返与剪裁的交互演示。图像处理使用项目自己的实现。"""
import json
from pathlib import Path
import queue
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from bmp_lsb import BMP, analyze
from robustness import compare_payload, crop, crop_layout
from tools.jpeg_roundtrip import jpeg_roundtrip

BASE = Path(__file__).resolve().parent
DEFAULT_MESSAGE = ('JPEG 往返与剪裁实验。图像看起来相近，不代表隐藏信息仍然完整。' * 6)


def message_preview(payload):
    text = payload[:600].decode('utf-8', errors='replace')
    return f'{text}\n\nHEX（前 48 字节）：{payload[:48].hex(" ")}'


def perform_experiment(source, payload, kind, quality=90, subsampling='420', rect=None):
    """不访问 Tk；每次从原图重新嵌入，避免多次处理累积。"""
    carrier = source.embed(payload)
    jpeg = None
    if kind == 'jpeg':
        jpeg, result = jpeg_roundtrip(carrier, quality, subsampling)
        visual = analyze(carrier, result)
        layout = None
        label = f'JPEG Q{quality} / {subsampling}'
    else:
        result = crop(carrier, *rect)
        layout = crop_layout(carrier, *rect)
        visual = None
        label = f'剪裁 {tuple(rect)}'
    actual = result.extract(min(len(payload), result.capacity))
    verdict = compare_payload(payload, actual)
    return dict(carrier=carrier, result=result, jpeg=jpeg, visual=visual,
                layout=layout, label=label, actual=actual, verdict=verdict,
                embedding=analyze(source, carrier))


class RobustnessApp:
    def __init__(self, root):
        self.root = root
        self.source = None
        self.busy = False
        self.photos = {}
        self.records = {}
        self.events = queue.Queue()
        root.title('LSB 的 JPEG 压缩与剪裁实验（附加②③）')
        root.geometry('1180x900')
        root.minsize(1000, 800)
        panel = ttk.Frame(root, padding=12)
        panel.pack(fill='both', expand=True)
        bar = ttk.Frame(panel)
        bar.pack(fill='x')
        self.controls = []
        self.button(bar, '选择原始 BMP…', self.choose).pack(side='left')
        self.button(bar, '加载演示图', lambda: self.load(BASE / 'samples' / 'color256.bmp')).pack(side='left', padx=6)
        self.info = tk.StringVar(root)
        ttk.Label(bar, textvariable=self.info).pack(side='left', padx=8)
        ttk.Label(panel, text='每次从所选原图重新嵌入；JPEG 仅支持 24 位真彩图。剪裁坐标以图像左上角为原点。').pack(anchor='w', pady=(8, 4))
        self.message = tk.Text(panel, height=3, wrap='word')
        self.message.pack(fill='x')
        self.message.insert('1.0', DEFAULT_MESSAGE)

        settings = ttk.Frame(panel)
        settings.pack(fill='x', pady=8)
        jpg = ttk.LabelFrame(settings, text='附加② JPEG → BMP', padding=8)
        jpg.pack(fill='x', pady=(0, 4))
        self.quality = tk.StringVar(root, '90')
        self.subsampling = tk.StringVar(root, '420')
        ttk.Label(jpg, text='质量 1～100').pack(side='left')
        ttk.Entry(jpg, textvariable=self.quality, width=5).pack(side='left', padx=5)
        ttk.Combobox(jpg, textvariable=self.subsampling, values=('420', '444'),
                     state='readonly', width=5).pack(side='left', padx=5)
        self.button(jpg, '运行 JPEG 往返', lambda: self.execute('jpeg')).pack(side='right')

        cutting = ttk.LabelFrame(settings, text='附加③ 剪裁', padding=8)
        cutting.pack(fill='x')
        self.preset = tk.StringVar(root, '剪掉顶部 16 行')
        selector = ttk.Combobox(cutting, textvariable=self.preset, state='readonly', width=17,
                                values=('原图对照', '剪掉顶部 16 行', '剪掉底部 16 行',
                                        '剪掉底部 1 行', '剪掉左侧 4 列', '剪掉右侧 4 列',
                                        '中心裁剪', '只留底部 16 行', '自定义'))
        selector.pack(side='left')
        selector.bind('<<ComboboxSelected>>', lambda _: self.apply_preset())
        self.rect_vars = [tk.StringVar(root) for _ in range(4)]
        for name, var in zip(('左', '上', '宽', '高'), self.rect_vars):
            ttk.Label(cutting, text=name).pack(side='left', padx=(4, 0))
            ttk.Entry(cutting, textvariable=var, width=4).pack(side='left')
        self.button(cutting, '运行剪裁', lambda: self.execute('crop')).pack(side='right', padx=5)

        views = ttk.Frame(panel)
        views.pack(fill='both', expand=True)
        views.columnconfigure((0, 1, 2), weight=1, uniform='preview')
        views.rowconfigure(0, weight=1)
        self.images, self.texts = [], []
        for i, title in enumerate(('原图', '嵌入后的载体（处理前）', '处理后的图片')):
            frame = ttk.LabelFrame(views, text=title, padding=6)
            frame.grid(row=0, column=i, sticky='nsew', padx=3)
            image = ttk.Label(frame, anchor='center', text='等待运行')
            image.pack(fill='both', expand=True)
            box = tk.Text(frame, height=5, width=28, wrap='char', state='disabled')
            box.pack(fill='x', pady=(4, 0))
            self.images.append(image)
            self.texts.append(box)
        self.stats = tk.StringVar(root, '选择参数，然后运行实验。')
        ttk.Label(panel, textvariable=self.stats, wraplength=1100).pack(fill='x', pady=7)
        table_frame = ttk.Frame(panel)
        table_frame.pack(fill='x')
        columns = ('experiment', 'ber', 'correct', 'prefix', 'exact', 'psnr')
        self.table = ttk.Treeview(table_frame, columns=columns, show='headings', height=5)
        for col, title, width in zip(columns,
                ('实验（点击历史行查看该次图片和结果）', 'BER', '正确字节', '正确前缀', '完整恢复', '往返 PSNR'),
                (340, 90, 100, 100, 90, 100)):
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor='w' if col == 'experiment' else 'center')
        scroll = ttk.Scrollbar(table_frame, orient='vertical', command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side='left', fill='x', expand=True)
        scroll.pack(side='right', fill='y')
        self.table.bind('<<TreeviewSelect>>', self.select_record)
        self.output = tk.StringVar(root, '运行完成后，载体、处理图和统计数据自动保存在 outputs/B/ui/ 的独立目录。')
        ttk.Label(panel, textvariable=self.output, wraplength=1100).pack(fill='x', pady=(7, 0))
        self.load(BASE / 'samples' / 'color256.bmp')

    def button(self, parent, text, command):
        button = ttk.Button(parent, text=text, command=command)
        self.controls.append(button)
        return button

    def choose(self):
        path = filedialog.askopenfilename(parent=self.root, initialdir=BASE,
                                          filetypes=[('BMP 图片', '*.bmp')])
        if path:
            self.load(Path(path))

    def load(self, path):
        if self.busy:
            return
        try:
            source = BMP.open(path)
        except (OSError, ValueError) as exc:
            messagebox.showerror('无法打开图片', str(exc), parent=self.root)
            return
        self.source = source
        self.info.set(f'{Path(path).name}  |  {source.width}×{source.height}  |  {source.bpp} 位  |  容量 {source.capacity} 字节')
        self.table.delete(*self.table.get_children())
        self.records.clear()
        self.show(0, source, '原图；运行时使用输入文本重新嵌入。')
        self.show(1, None, '')
        self.show(2, None, '')
        self.apply_preset()
        self.stats.set('先运行“原图对照”，再比较 JPEG、顶部剪裁和底部剪裁。输入长度按 UTF-8 字节计算。')
        self.output.set('运行后自动保存到 outputs/B/ui/，每次生成独立目录。')

    def apply_preset(self):
        if self.source is None or self.preset.get() == '自定义':
            return
        w, h = self.source.width, self.source.height
        n = min(16, h - 1)
        center_w = max(4, (w // 2) // 4 * 4)
        presets = {
            '原图对照': (0, 0, w, h),
            '剪掉顶部 16 行': (0, n, w, h - n),
            '剪掉底部 16 行': (0, 0, w, h - n),
            '剪掉底部 1 行': (0, 0, w, max(1, h - 1)),
            '剪掉左侧 4 列': (4, 0, w - 4, h),
            '剪掉右侧 4 列': (0, 0, w - 4, h),
            '中心裁剪': ((w - center_w) // 2, h // 4, center_w, max(1, h // 2)),
            '只留底部 16 行': (0, h - min(16, h), w, min(16, h)),
        }
        for var, value in zip(self.rect_vars, presets[self.preset.get()]):
            var.set(str(value))

    def show(self, index, bmp, text):
        photo = tk.PhotoImage(master=self.root, data=bmp.ppm(330, 235), format='PPM') if bmp else ''
        self.photos[index] = photo
        self.images[index].configure(image=photo, text='' if bmp else '等待运行')
        box = self.texts[index]
        box.configure(state='normal')
        box.delete('1.0', 'end')
        box.insert('1.0', text)
        box.configure(state='disabled')

    def execute(self, kind):
        if self.busy or self.source is None:
            return
        try:
            payload = self.message.get('1.0', 'end-1c').encode('utf-8')
            if not payload:
                raise ValueError('请输入待嵌入信息。')
            if len(payload) > self.source.capacity:
                raise ValueError(f'消息 {len(payload)} 字节，超过容量 {self.source.capacity} 字节。')
            quality, sampling, rect = 90, self.subsampling.get(), None
            if kind == 'jpeg':
                quality = int(self.quality.get())
                if not 1 <= quality <= 100:
                    raise ValueError('JPEG 质量须为 1～100 的整数。')
                if self.source.bpp != 24:
                    raise ValueError('JPEG 实验请选择 24 位真彩 BMP；灰度图仍可进行剪裁实验。')
            else:
                rect = tuple(int(v.get()) for v in self.rect_vars)
                crop_layout(self.source, *rect)
        except ValueError as exc:
            messagebox.showerror('参数错误', str(exc), parent=self.root)
            return
        self.busy = True
        for button in self.controls:
            button.configure(state='disabled')
        self.stats.set('正在处理，请稍候；JPEG 编解码完成后会自动显示结果。')
        source = self.source

        def worker():
            try:
                record = perform_experiment(source, payload, kind, quality, sampling, rect)
                record['source'], record['payload'] = source, payload
                folder = BASE / 'outputs' / 'B' / 'ui'
                folder.mkdir(parents=True, exist_ok=True)
                target = Path(tempfile.mkdtemp(prefix=f'{kind}_', dir=folder))
                (target / 'carrier.bmp').write_bytes(record['carrier'].data)
                (target / 'result.bmp').write_bytes(record['result'].data)
                if record['jpeg'] is not None:
                    (target / 'roundtrip.jpg').write_bytes(record['jpeg'])
                metadata = {key: record[key] for key in ('label', 'verdict', 'visual', 'layout', 'embedding')}
                metadata['payload_bytes'] = len(payload)
                (target / 'metrics.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
                record['target'] = target
                self.events.put(('success', record))
            except Exception as exc:
                self.events.put(('error', str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(100, self.poll)

    def poll(self):
        try:
            status, value = self.events.get_nowait()
        except queue.Empty:
            self.root.after(100, self.poll)
            return
        self.busy = False
        for button in self.controls:
            button.configure(state='normal')
        if status == 'error':
            self.stats.set('本次实验未完成，请检查参数或输出目录。')
            messagebox.showerror('实验失败', value, parent=self.root)
            return
        v, visual = value['verdict'], value['visual']
        psnr = '—' if visual is None else ('∞' if visual['psnr_db'] is None else f'{visual["psnr_db"]:.2f} dB')
        key = self.table.insert('', 'end', values=(value['label'], f'{v["ber"]:.2%}',
                f'{v["correct_bytes"]}/{v["expected_bytes"]}', v['prefix_bytes'],
                '是' if v['exact'] else '否', psnr))
        self.records[key] = value
        self.table.selection_set(key)
        self.table.see(key)
        self.render_record(value)

    def select_record(self, event=None):
        selection = self.table.selection()
        if selection and selection[0] in self.records:
            self.render_record(self.records[selection[0]])

    def render_record(self, record):
        v = record['verdict']
        self.show(0, record['source'], f'原图容量 {record["source"].capacity} 字节；本次消息 {len(record["payload"])} 字节。')
        self.show(1, record['carrier'], message_preview(record['payload']))
        self.show(2, record['result'], message_preview(record['actual']))
        extra = ''
        layout = record['layout']
        if layout is not None:
            if record['source'].signed_height < 0:
                extra = '源图自上而下存储，输出统一为自下而上，行顺序变化也会影响提取。'
            elif layout['byte_aligned']:
                shift = layout['head_samples'] // 8
                count = min(max(len(record['payload']) - shift, 0), len(record['actual']))
                matched = sum(a == b for a, b in zip(record['actual'][:count], record['payload'][shift:shift + count]))
                extra = f'整行剪裁，流头删除 {shift} 字节；与原消息偏移后比较：{matched}/{count} 字节相同。'
            else:
                extra = '样本删除或重新拼接改变了提取位置；本模型不提供连续字节偏移恢复。'
        else:
            extra = 'JPEG 后图像仍可能清晰，但通道的最低位可能已改变。PSNR 比较载体与往返图。'
        embedding = record['embedding']['psnr_db']
        quality = '∞' if embedding is None else f'{embedding:.2f}'
        self.stats.set(f'{record["label"]} ｜ {"完整恢复" if v["exact"] else "未完整恢复"} ｜ '
                       f'BER {v["ber"]:.2%}（{v["bit_errors"]}/{v["bits_compared"]} 位） ｜ '
                       f'提取 {v["actual_bytes"]}/{v["expected_bytes"]} 字节 ｜ 嵌入 PSNR {quality} dB\n'
                       f'{extra} BER 只比较共有长度，完整恢复同时检查长度和内容。')
        self.output.set(f'本次文件：{record["target"]} （carrier.bmp、result.bmp、metrics.json；JPEG 实验另含 roundtrip.jpg）')


def run(parent=None):
    root = tk.Toplevel(parent) if parent else tk.Tk()
    RobustnessApp(root)
    if parent is None:
        root.mainloop()


if __name__ == '__main__':
    run()
