"""随机噪声实验窗口。"""
from pathlib import Path
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from bmp_lsb import BMP
from carrier_metadata import read_length
from noise_attack import experiment

BASE = Path(__file__).resolve().parent


def display_message(data):
    try:
        text = data.decode("utf-8")
        if text.isprintable():
            return text
    except UnicodeDecodeError:
        pass
    return "HEX  " + data.hex(" ")


class NoiseApp:
    def __init__(self, root):
        self.root = root
        root.title("LSB 随机噪声实验")
        self.folder = BASE / "outputs" / "A"
        self.source = None
        self.photos = {}
        panel = ttk.Frame(root, padding=14)
        panel.pack(fill="both", expand=True)
        bar = ttk.Frame(panel)
        bar.pack(fill="x")
        ttk.Button(bar, text="选择 BMP…", command=self.choose).pack(side="left")
        self.info = ttk.Label(bar)
        self.info.pack(side="left", padx=10)
        ttk.Button(bar, text="更改输出目录…", command=self.choose_folder).pack(side="right")

        row = ttk.Frame(panel, padding=(0, 10))
        row.pack(fill="x")
        self.mode = tk.StringVar(root)
        self.message = tk.StringVar(root, "LSB 随机噪声实验")
        self.length = tk.StringVar(root)
        for label, mode, var, width in [
                ("原图，先嵌入文本", "new", self.message, 30),
                ("已有载体，消息字节数", "existing", self.length, 8)]:
            ttk.Radiobutton(row, text=label, variable=self.mode, value=mode,
                            command=self.refresh).pack(side="left")
            entry = ttk.Entry(row, textvariable=var, width=width)
            entry.pack(side="left", padx=(4, 14))
            if mode == "new":
                self.message_entry = entry
            else:
                self.length_entry = entry

        params = ttk.Frame(panel)
        params.pack(fill="x")
        self.percent = tk.StringVar(root, "100")
        self.amplitude = tk.StringVar(root, "1")
        self.seed = tk.StringVar(root, "42")
        for label, var, width in [("概率 (%)", self.percent, 7),
                                  ("幅度 (1～255)", self.amplitude, 5),
                                  ("种子", self.seed, 12)]:
            ttk.Label(params, text=label).pack(side="left")
            ttk.Entry(params, textvariable=var, width=width).pack(side="left", padx=(4, 12))
        ttk.Button(params, text="换个种子", command=lambda: self.seed.set(
            str(random.getrandbits(32)))).pack(side="left")
        ttk.Button(params, text="运行实验并保存", command=self.execute).pack(side="right")

        views = ttk.Frame(panel, padding=(0, 10))
        views.pack(fill="both", expand=True)
        views.columnconfigure((0, 1), weight=1, uniform="image")
        views.rowconfigure(0, weight=1, minsize=355)
        self.images, self.messages = [], []
        for title in ("加噪前", "加噪后"):
            frame = ttk.LabelFrame(views, text=title, padding=6)
            frame.grid(row=0, column=len(self.images), sticky="nsew", padx=3)
            image = ttk.Label(frame, anchor="center")
            image.pack(fill="both", expand=True)
            box = tk.Text(frame, width=43, height=3, wrap="char", state="disabled")
            box.pack(fill="x", pady=(6, 0))
            self.images.append(image)
            self.messages.append(box)
        self.stats = ttk.Label(panel, wraplength=800)
        self.stats.pack(anchor="w")
        self.output = ttk.Label(panel, wraplength=800)
        self.output.pack(anchor="w", pady=(6, 0))
        self.load(BASE / "samples" / "gray256.bmp")

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.folder = Path(folder)
            self.output.configure(text=f"下次保存到 {self.folder}")

    def choose(self):
        path = filedialog.askopenfilename(parent=self.root, initialdir=BASE,
                                          filetypes=[("BMP 图片", "*.bmp")])
        if path:
            self.load(Path(path))

    def load(self, path):
        try:
            bmp = BMP.open(path)
            length = read_length(path, bmp)
        except (OSError, ValueError) as exc:
            messagebox.showerror("无法打开图片", str(exc), parent=self.root)
            return
        self.source, self.path = bmp, path
        self.length.set("" if length is None else str(length))
        self.mode.set("new" if length is None else "existing")
        self.info.configure(text=f"{path.name}   {bmp.width}×{bmp.height}   "
                                 f"{bmp.info()['type']}   容量 {bmp.capacity} 字节")
        self.refresh()

    def show(self, index, bmp, text):
        photo = tk.PhotoImage(master=self.root, data=bmp.ppm(360, 256), format="PPM") if bmp else ""
        self.photos[index] = photo
        self.images[index].configure(image=photo, text="" if bmp else "等待运行")
        box = self.messages[index]
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    def refresh(self):
        new = self.mode.get() == "new"
        self.message_entry.configure(state="normal" if new else "disabled")
        self.length_entry.configure(state="disabled" if new else "normal")
        self.show(0, self.source, "原图预览，运行时嵌入文本" if new else "运行时提取原消息")
        self.show(1, None, "")
        self.stats.configure(text="每次从所选图片开始。概率填 0～100，幅度为整数，种子填 0～4294967295。\n"
                             "没有长度记录的载体，请选“已有载体”并填写原消息的 UTF-8 字节数。")
        self.output.configure(text=f"保存到 {self.folder}")

    def execute(self):
        if self.source is None:
            return
        try:
            percent = float(self.percent.get())
            k, seed = int(self.amplitude.get()), int(self.seed.get())
            new = self.mode.get() == "new"
            if not new:
                length = int(self.length.get())
        except ValueError:
            messagebox.showerror("参数错误", "概率须为数字，幅度、种子及载体消息字节数须为整数。",
                                 parent=self.root)
            return
        try:
            carrier = self.source
            if new:
                payload = self.message.get().encode("utf-8")
                length = len(payload)
                carrier = carrier.embed(payload)
            name = f"{self.path.stem}_p{percent:g}_k{k}_s{seed}"
            result = experiment(carrier, length, percent / 100, k, seed, self.folder, name)
        except (OSError, ValueError) as exc:
            messagebox.showerror("实验未完成", str(exc), parent=self.root)
            return
        self.show(0, carrier, display_message(result["before"]))
        self.show(1, result["noisy"], display_message(result["after"]))
        psnr = result["psnr_db"]
        quality = "∞" if psnr is None else f"{psnr:.3f} dB"
        status = "完整恢复" if not result["wrong_bits"] else "消息受损"
        self.stats.configure(text=(
            f"上次实验  {percent:g}%   幅度 {k}   种子 {seed}   |   {status}   "
            f"误码率 {result['ber']:.2%}（{result['wrong_bits']}/{length * 8} 位）\n"
            f"错误字节 {result['wrong_bytes']}/{length}   字节正确率 {result['accuracy']:.2%}   "
            f"选中 {result['selected']}   实际修改 {result['changed']}/{result['sample_count']}\n"
            f"MSE {result['mse']:.6f}   PSNR {quality}   最大误差 {result['max_absolute_error']}"))
        self.output.configure(text=f"已保存并重新读取 {result['target']}")


def run(parent=None):
    root = tk.Toplevel(parent) if parent else tk.Tk()
    NoiseApp(root)
    if parent is None:
        root.mainloop()
