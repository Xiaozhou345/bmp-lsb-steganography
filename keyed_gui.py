"""带密钥随机间隔 LSB 实验窗口（附加④）。"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from bmp_lsb import BMP, BMPError, analyze
from keyed_lsb import (DEFAULT_GAP_RANGE, HEADER_BYTES, embed_keyed,
                       extract_keyed, keyed_capacity)

BASE = Path(__file__).resolve().parent


def display_message(data):
    try:
        text = data.decode("utf-8")
        if text.isprintable():
            return text
    except UnicodeDecodeError:
        pass
    return "HEX  " + data.hex(" ")


class KeyedApp:
    def __init__(self, root):
        self.root = root
        root.title("带密钥随机间隔 LSB 实验（附加④）")
        root.geometry("960x760")
        root.minsize(760, 620)
        self.folder = BASE / "outputs" / "C"
        self.source = None
        self.path = None
        self.photos = {}
        panel = ttk.Frame(root, padding=14)
        panel.pack(fill="both", expand=True)

        bar = ttk.Frame(panel)
        bar.pack(fill="x")
        ttk.Button(bar, text="选择 BMP…", command=self.choose).pack(side="left")
        self.info = ttk.Label(bar)
        self.info.pack(side="left", padx=10)
        ttk.Button(bar, text="更改输出目录…", command=self.choose_folder).pack(side="right")

        row = ttk.Frame(panel, padding=(0, 8))
        row.pack(fill="x")
        self.mode = tk.StringVar(root, "new")
        self.message = tk.StringVar(root, "信息安全实验·附加四·带密钥随机间隔LSB")
        ttk.Radiobutton(row, text="原图，输入文本并嵌入", variable=self.mode,
                        value="new", command=self.refresh).pack(side="left")
        self.message_entry = ttk.Entry(row, textvariable=self.message, width=36)
        self.message_entry.pack(side="left", padx=(12, 14))
        ttk.Radiobutton(row, text="已有载体，用密钥提取", variable=self.mode,
                        value="existing", command=self.refresh).pack(side="left")

        params = ttk.Frame(panel)
        params.pack(fill="x")
        self.key = tk.StringVar(root, "team-C-key-2026")
        self.gap_lo = tk.StringVar(root, str(DEFAULT_GAP_RANGE[0]))
        self.gap_hi = tk.StringVar(root, str(DEFAULT_GAP_RANGE[1]))
        ttk.Label(params, text="密钥").pack(side="left")
        ttk.Entry(params, textvariable=self.key, width=20).pack(side="left", padx=(4, 12))
        ttk.Label(params, text="间隔范围").pack(side="left")
        ttk.Entry(params, textvariable=self.gap_lo, width=4).pack(side="left", padx=(4, 2))
        ttk.Label(params, text="～").pack(side="left")
        ttk.Entry(params, textvariable=self.gap_hi, width=4).pack(side="left", padx=(2, 8))
        ttk.Button(params, text="确认", command=self.confirm).pack(side="left")
        ttk.Label(params, text="默认 1～4，嵌入与提取须一致").pack(side="left", padx=(10, 0))
        self.action = ttk.Button(params, text="嵌入并保存载体", command=self.execute)
        self.action.pack(side="right")

        views = ttk.Frame(panel, padding=(0, 10))
        views.pack(fill="both", expand=True)
        views.columnconfigure((0, 1), weight=1, uniform="image")
        views.rowconfigure(0, weight=1, minsize=300)
        self.images, self.messages = [], []
        for title in ("原图 / 嵌入载体", "载体 / 提取结果"):
            frame = ttk.LabelFrame(views, text=title, padding=6)
            frame.grid(row=0, column=len(self.images), sticky="nsew", padx=3)
            image = ttk.Label(frame, anchor="center")
            image.pack(fill="both", expand=True)
            box = tk.Text(frame, width=43, height=4, wrap="char", state="disabled")
            box.pack(fill="x", pady=(6, 0))
            self.images.append(image)
            self.messages.append(box)
        self.stats = ttk.Label(panel, wraplength=880)
        self.stats.pack(anchor="w")
        self.output = ttk.Label(panel, wraplength=880)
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
        except (OSError, ValueError) as exc:
            messagebox.showerror("无法打开图片", str(exc), parent=self.root)
            return
        self.source, self.path = bmp, path
        self.info.configure(text=f"{path.name}   {bmp.width}×{bmp.height}   "
                                 f"{bmp.info()['type']}   顺序容量 {bmp.capacity} 字节")
        self.refresh()

    def show(self, index, bmp, text, placeholder="等待运行"):
        photo = tk.PhotoImage(master=self.root, data=bmp.ppm(360, 256), format="PPM") if bmp else ""
        self.photos[index] = photo
        self.images[index].configure(image=photo, text="" if bmp else placeholder)
        box = self.messages[index]
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    def params(self):
        key = self.key.get()
        if not key:
            raise BMPError("密钥不能为空。")
        lo, hi = int(self.gap_lo.get()), int(self.gap_hi.get())
        return key, (lo, hi)

    def confirm(self):
        """校验密钥与间隔范围，并刷新下方容量提示。"""
        try:
            key, gap = self.params()
            cap = keyed_capacity(self.source, key, gap) if self.source else None
        except (OSError, ValueError) as exc:
            self.stats.configure(text=f"校验未通过：{exc}\n"
                                 "请填写非空密钥，并令间隔满足 1 ≤ 最小间隔 ≤ 最大间隔。")
            messagebox.showerror("参数校验失败", str(exc), parent=self.root)
            return
        if cap is not None and self.source is not None:
            cap_text = (f"已确认：密钥“{key}”，间隔 {gap[0]}～{gap[1]}；"
                        f"本密钥随机间隔容量 {cap} 字节（含 {HEADER_BYTES} 字节长度头，"
                        f"约为顺序容量的 {cap / self.source.capacity:.0%}）")
        else:
            cap_text = "已确认密钥与间隔；请先打开图片以计算容量。"
        self.stats.configure(text=cap_text + "\n"
                             "消息长度需 ≤ 随机间隔容量 − 4；密钥或间隔不一致将无法提取原消息。")

    def refresh(self):
        new = self.mode.get() == "new"
        self.message_entry.configure(state="normal" if new else "disabled")
        self.action.configure(text="嵌入并保存载体" if new else "用密钥提取")
        self.show(0, self.source, "原图预览，运行时按密钥随机间隔嵌入文本" if new
                  else "载体预览，运行时按密钥提取消息")
        self.show(1, None, "", "提取结果见下方" if not new else "等待运行")
        try:
            key, gap = self.params()
            cap = keyed_capacity(self.source, key, gap) if self.source else None
        except (OSError, ValueError):
            cap = None
        if cap is not None and self.source is not None:
            cap_text = (f"本密钥随机间隔容量 {cap} 字节（含 {HEADER_BYTES} 字节长度头，"
                        f"约为顺序容量的 {cap / self.source.capacity:.0%}）")
        else:
            cap_text = "请输入非空密钥与合法间隔（1 ≤ 最小间隔 ≤ 最大间隔）"
        self.stats.configure(text=cap_text + "\n"
                             "消息长度需 ≤ 随机间隔容量 − 4；密钥或间隔不一致将无法提取原消息。")
        self.output.configure(text=f"载体保存到 {self.folder}" if new
                              else "提取无需长度记录，4 字节长度头已藏于随机位置")

    def save_carrier(self, name, bmp):
        self.folder.mkdir(parents=True, exist_ok=True)
        for i in range(10000):
            suffix = f"_{i}" if i else ""
            path = self.folder / f"{name}{suffix}.bmp"
            try:
                output = path.open("xb")
            except FileExistsError:
                continue
            with output:
                output.write(bmp.data)
            return path
        raise FileExistsError("同名载体过多，请更换输出目录。")

    def execute(self):
        if self.source is None:
            return
        try:
            key, gap = self.params()
            new = self.mode.get() == "new"
            if new:
                payload = self.message.get().encode("utf-8")
                carrier = embed_keyed(self.source, payload, key, gap)
                name = f"{self.path.stem}_g{gap[0]}-{gap[1]}"
                target = self.save_carrier(name, carrier)
                reopened = BMP.open(target)
                back = extract_keyed(reopened, key, gap)
                quality = analyze(self.source, reopened)
                psnr = "∞" if quality["psnr_db"] is None else f"{quality['psnr_db']:.2f} dB"
                try:
                    wrong = extract_keyed(reopened, key + "-wrong", gap)
                    rejected = wrong != payload
                except BMPError:
                    rejected = True
                self.show(0, self.source, "原图预览")
                self.show(1, reopened, display_message(back))
                self.stats.configure(text=(
                    f"嵌入 {len(payload)} 字节（密钥“{key}”，间隔 {gap[0]}～{gap[1]}）  |  "
                    f"正确密钥提取一致：{back == payload}；错误密钥被拒绝：{rejected}\n"
                    f"修改样本 {quality['changed_samples']}/{quality['sample_count']}"
                    f"（{quality['change_ratio']:.2%}）  最大误差 {quality['max_absolute_error']}  "
                    f"MSE {quality['mse']:.6f}  PSNR {psnr}"))
                self.output.configure(text=f"已保存并重新读取 {target}")
            else:
                out = extract_keyed(self.source, key, gap)
                self.show(0, self.source, "载体预览")
                self.show(1, None, display_message(out), "提取结果见下方")
                self.stats.configure(text=(
                    f"用密钥“{key}”（间隔 {gap[0]}～{gap[1]}）提取成功：{len(out)} 字节。"
                    "若密钥或间隔错误，可能被拒绝或得到乱码。"))
                self.output.configure(text="消息长度由藏于随机位置的 4 字节长度头自动给出，无需 .lsb.json。")
        except (OSError, ValueError) as exc:
            messagebox.showerror("操作失败", str(exc), parent=self.root)


def run(parent=None):
    root = tk.Toplevel(parent) if parent else tk.Tk()
    KeyedApp(root)
    if parent is None:
        root.mainloop()
