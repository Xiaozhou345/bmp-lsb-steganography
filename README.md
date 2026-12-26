# BMP LSB 信息隐藏

在 BMP 图像最低有效位中嵌入文本，再从保存的载体中提取文本。支持 8 位 256 灰度 BMP 和 24 位真彩 BMP，提供图形界面、命令行、容量检查和图像失真分析。

BMP 文件解析、像素解码、预览抽样及 LSB 修改均由 Python 字节操作实现，不使用 Pillow、OpenCV 或其他图片处理库。Tkinter 仅负责窗口和像素显示。

## 在 IDE 中运行

需要 **Python 3.10 或更高版本，且带 Tkinter**。无第三方依赖，无须安装额外的 Python 包。

### PyCharm

1. 用“打开项目”选择本项目文件夹。
2. 为项目选择 Python 3.10+ 解释器，可使用现有解释器或新建虚拟环境。
3. 打开根目录的 `main.py`，右键选择“运行 main”。启动参数留空即可进入图形界面。

### VS Code

1. 使用“打开文件夹”打开项目根目录，安装 Python 和 Python Debugger 扩展。
2. 通过“Python: Select Interpreter”选择 Python 3.10+ 解释器。
3. 打开“运行和调试”，选择 **运行 LSB 图形界面**，按 F5。

已提供 `.vscode/launch.json` 和测试发现配置；VS Code 测试面板可运行 `tests/` 中的 unittest 测试。

### 其他 Python IDE 或终端

直接运行根目录的 `main.py`。它通过同目录模块导入运行，不要求把当前工作目录设置为某个固定位置。

```bash
python main.py
```

Windows 也可以双击 `run.bat`。如果提示缺少 `_tkinter`，请在 Python 安装程序中补装 Tcl/Tk；它不是需要通过 pip 安装的第三方依赖。

## 使用流程

1. **打开原图**：自动识别类型，显示宽高和最大容量。
2. 输入文本，查看 UTF-8 字节计数；超长内容会拒绝嵌入。
3. **嵌入信息**：弹出“嵌入成功”提示，点击确定后清空输入；保留图片用于对比，并提示保存。
4. **保存载体**：另存为 BMP，同时生成 `.bmp.lsb.json` 长度记录；保存完成后清空图片，开始下一步。
5. **打开载体**：自动读取配套长度记录，直接点击 **提取信息**。切换图片会清空旧输入与旧结果。

按钮按①至⑤分组排列，窗口始终提示下一步。未打开原图、输入为空或超长时，不能点击嵌入；嵌入后才能保存，打开载体后才能提取。

**消息长度约定：** 为满足 4×2 灰度图存储一个字符的要求，图内不额外存储长度头或终止符。GUI 保存时在 BMP 旁记录长度，记录文件不保存消息明文。重新打开时会核对图片摘要并自动填写长度。移动或发送载体时，请同时带上 `图片名.bmp.lsb.json`；旧载体、仅有 BMP 或长度记录损坏/不匹配时，才需手动填写原消息的 UTF-8 字节数。不能仅根据裸 LSB 准确推断消息长度。中文通常占多个字节，以嵌入时的界面计数为准。命令行操作仍使用显式长度参数。

## 附加① 随机噪声实验

点击主窗口的 **随机噪声实验**，或运行 `python noise_attack.py`。默认加载自带的灰度图，也可以选择 8 位灰度或 24 位真彩 BMP。

1. 选 **原图，先嵌入文本**，输入演示消息。若打开的是已有载体，程序会根据匹配的长度记录切换模式。缺少记录时，手动选 **已有载体** 并填入消息的 UTF-8 字节数。
2. 先用概率 0%、幅度 1、种子 42 运行对照组。再把概率改成 10%、100%，分别点 **运行实验并保存**。每轮从所选图片重新开始，前一轮噪声不会累积。
3. 对照两侧图片、提取内容和误码率。无法显示的字节以 HEX 呈现。加噪 BMP 和长度记录默认保存在 `outputs/A/`，重名时自动编号。原图片不会被修改。

每个灰度值或 B、G、R 分量独立按概率选中，再等概率地加上 −k 到 +k 之间的整数并限制在 0～255。幅度 k 取 1～255。由于增量可能为 0，选中数可能大于实际修改数。相同输入与参数可重复得到相同结果。

## JPEG 压缩与剪裁（附加②③）

运行 `python main.py`，点击 **JPEG 压缩与剪裁（②③）**；也可运行 `python robustness_gui.py` 单独打开。

默认加载彩色演示图。输入消息后，先选“原图对照”并运行剪裁，再分别运行 JPEG 往返、顶部和底部剪裁。三列显示原图、载体和处理图，下方显示消息、十六进制、BER、正确字节数和完整恢复状态。点击历史记录可重新查看对应实验。JPEG 在后台执行，质量可选 1～100，采样支持 420/444。裁剪宽度须为 4 的倍数；很小的图片应直接填写合适的矩形参数。

每次从原图重新嵌入，处理不会累积。结果自动保存在 `outputs/B/ui/` 的独立目录，包括 `carrier.bmp`、`result.bmp`、`metrics.json`，JPEG 实验还保存 `roundtrip.jpg`。JPEG 模式仅支持 24 位彩色图，剪裁也支持 8 位灰度图。BER 只统计共有长度，是否完整恢复同时检查消息长度和内容。窗口使用项目自己的 JPEG 编解码器，课程要求的画图手工往返仍可另行演示。

## 项目结构

```text
bmp-lsb-steganography/
├── main.py                  # IDE 运行入口及命令行
├── gui.py                   # Tkinter 图形界面
├── noise_attack.py          # 随机噪声算法、保存与提取比较
├── noise_gui.py             # 随机噪声实验窗口
├── bmp_lsb.py               # BMP 解析与 LSB 算法
├── length_header.py         # 图内长度头（容量 ≥ 5 字节时启用）
├── carrier_metadata.py      # 配套长度记录的保存与校验
├── keyed_lsb.py             # 带密钥随机间隔 LSB（附加④）
├── robustness.py            # JPEG 往返 / 剪裁的鲁棒性度量（附加②③）
├── demo_keyed.py            # 附加④ 实验演示
├── demo_robustness.py       # 附加②③ 实验演示
├── make_samples.py          # 手工生成样例 BMP
├── verify_project.py        # GUI 流程与磁盘读写自检
├── run.bat                  # Windows 启动脚本
├── tools/
│   ├── bmp_probe.py         # 素材头部探测（只读 54 字节）
│   ├── jpeg_roundtrip.py    # 纯标准库基线 JPEG 编解码（复现画图另存步骤）
│   └── verify_fixtures.py   # 教师素材全量回归 + 第 27 页用例
├── tests/
│   ├── __init__.py
│   ├── test_lsb.py          # unittest 核心测试
│   ├── test_metadata.py     # 长度记录测试
│   ├── test_length_header.py     # 图内长度头测试
│   ├── test_keyed.py        # 带密钥随机间隔测试
│   ├── test_robustness.py   # JPEG 往返 / 剪裁测试
│   └── test_teacher_fixtures.py  # 教师素材回归（无素材时自动跳过）
├── samples/                 # 四幅可直接使用的原始示例 BMP
├── docs/
│   ├── 作业要求与算法说明.md
│   ├── 接口约定.md          # 底座冻结接口与放宽校验的理由
│   ├── 第6章_压缩与剪裁.md  # 附加②③ 的方法、结果与分析
│   └── figs/                # 第 6 章的插图（PNG/JPEG）
├── .vscode/                 # 可共享的运行与测试配置
├── .github/workflows/       # GitHub Actions 核心测试
├── .gitattributes
└── .gitignore
```

运行产生的载体默认由自检程序写入 `outputs/`，该目录被 Git 忽略。GUI 保存时可自行选择位置。BMP 文件及配套 `.lsb.json` 长度记录默认不提交，仅明确保留 `samples/` 中的四幅原始示例图；需要新增原始样例时，应在 `.gitignore` 中增加对应例外。原文档参考截图保存在本地 `.local/reference/` 中，由忽略规则排除；旧代码压缩包和自检产物可清理，不影响程序运行。教师素材可解压到项目根目录的 `可供选用的图片/`，该目录也不提交，`tools/bmp_probe.py` 会自动定位其中的素材。

## 命令行与测试

以下命令从项目根目录执行。嵌入命令的目标文件应尚不存在，避免覆盖已有文件。

```bash
python main.py info samples/4X2.bmp
python main.py embed samples/4X2.bmp demo_question.bmp "?"
python main.py extract demo_question.bmp 1
python main.py embed samples/4X4.bmp demo_two_chars.bmp "?S"
python main.py extract demo_two_chars.bmp 2
python main.py analyze samples/4X4.bmp demo_two_chars.bmp
python -m unittest discover -s tests -v
```

`python make_samples.py` 可重新生成四幅原始示例图。`python verify_project.py` 会启动自动关闭的测试窗口，验证界面流程、保存后重新读取提取，并重新生成 `docs/实验结果.md`（该文件由脚本产生，仓库里不保留）。

附加实验相关（第 5～7 章，产物写入被 Git 忽略的 `outputs/`）：

```bash
python -X utf8 demo_robustness.py        # 附加②③：JPEG 质量/比特平面/剪裁矩阵 + 插图
python -X utf8 demo_keyed.py             # 附加④：密钥随机间隔 LSB + 插图
python -X utf8 tools/jpeg_roundtrip.py --input outputs/B/carrier_hidden.bmp \
    --jpeg outputs/B/round.jpg --bmp outputs/B/round.bmp --quality 90
```

`tools/jpeg_roundtrip.py` 用标准库实现基线 JPEG 编解码，只为复现"画图另存 JPEG"这一步；隐写与提取仍走 `bmp_lsb.py`，不引入任何图像库。

教师素材相关（需要本机有“可供选用的图片”目录，否则相关测试自动跳过）：

```bash
python tools/bmp_probe.py --fail-only    # 只看解析器会拒收/需特殊处理的图
python tools/verify_fixtures.py          # 34 张全量解析 + 第 27 页三用例 + 尾随字节，重新生成 docs/素材核查.md
```

测试覆盖小图指定用例、超长拒绝、UTF-8、两种位深、两种扫描方向、灰度调色板映射、满容量、文件头和异常输入、图内长度头、带密钥随机间隔、JPEG 往返与剪裁（含纯标准库 JPEG 编解码器回归），以及教师素材回归（4X2/4X4 真实图用例、`biSizeImage` 误写、尾随字节保留）。GitHub Actions 在推送或创建拉取请求后运行核心测试；GUI 自检在带 Tkinter 的桌面环境中手动运行。

底座接口与两处放宽校验的理由见 [接口约定](docs/接口约定.md)：`bmp_lsb.py` 已冻结，新增实验能力一律新建模块。

## 上传 GitHub

上传的是这套源码目录中的文件，**不需要压缩，也不需要解压步骤**。保留 `.github`、`.vscode`、`.gitignore` 和 `.gitattributes` 等以点开头的项目配置。

使用 GitHub Desktop 或 Git 从项目根目录创建仓库时，忽略规则会排除 `.local/`、`outputs/`、`可供选用的图片/`、Python 缓存、虚拟环境、压缩包和 IDE 私有配置。若用网页手动上传，请按上述项目结构选择文件；网页上传不会自动应用本地 `.gitignore`，不要选择 `.local/`、`outputs/`、`可供选用的图片/`、`__pycache__/` 或虚拟环境。

本项目不含账号、访问令牌或个人机器的绝对路径配置。上传和仓库可见性由使用者自行设置。

## 要求与分析

见 [作业要求与算法说明](docs/作业要求与算法说明.md)、[接口约定](docs/接口约定.md) 与 [第 6 章 压缩与剪裁](docs/第6章_压缩与剪裁.md)。`docs/实验结果.md` 与 `docs/素材核查.md` 由脚本重新生成。
