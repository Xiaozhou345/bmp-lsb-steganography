from pathlib import Path
import random

from bmp_lsb import BMP, analyze
from carrier_metadata import read_length, write_length


def main():
    root = Path(__file__).resolve().parent
    source = root / "outputs" / "A" / "lake_carrier.bmp"
    target = root / "outputs" / "A" / "lake_p100_k1_s42.bmp"

    # 第一组实验参数
    probability = 1.00
    amplitude = 1
    seed = 42

    # 1. 读取载体和原消息
    carrier = BMP.open(source)
    length = read_length(source, carrier)
    if length is None:
        raise SystemExit("没有找到匹配的长度记录，请检查载体旁的 JSON 文件。")

    original_message = carrier.extract(length)

    # 2. 准备随机数和灰度值到调色板索引的映射
    rng = random.Random(seed)
    result = bytearray(carrier.data)
    inverse_palette = {
        gray: index for index, gray in enumerate(carrier.palette)
    }

    selected = 0
    changed = 0

    # 3. 对真实样本值加噪声，不修改文件头和调色板
    for position in carrier.positions():
        if rng.random() < probability:
            selected += 1
            old_value = carrier.value(position)
            delta = rng.randint(-amplitude, amplitude)
            new_value = max(0, min(255, old_value + delta))

            if new_value != old_value:
                changed += 1

            result[position] = (
                inverse_palette[new_value]
                if carrier.bpp == 8
                else new_value
            )

    # 4. 保存加噪图片，并记录同样的消息长度
    noisy = BMP.parse(result)
    if target.exists() or Path(str(target) + ".lsb.json").exists():
        raise SystemExit("输出文件已存在，请更换 target 文件名后再运行。")

    with target.open("xb") as output:
        output.write(noisy.data)
    write_length(target, noisy, length)

    # 5. 从磁盘重新读取，再提取消息
    reopened = BMP.open(target)
    extracted = reopened.extract(length)

    wrong_bytes = sum(
        before != after
        for before, after in zip(original_message, extracted)
    )
    wrong_bits = sum(
        (before ^ after).bit_count()
        for before, after in zip(original_message, extracted)
    )
    quality = analyze(carrier, reopened)
    psnr = quality["psnr_db"]

    print(f"参数：p={probability}，k={amplitude}，seed={seed}")
    print(f"消息长度：{length} 字节")
    print(f"选中样本：{selected}，实际修改：{changed}")
    print(f"错误字节：{wrong_bytes}/{length}")
    print(f"字节正确率：{1 - wrong_bytes / length:.2%}")
    print(f"比特错误率：{wrong_bits / (length * 8):.2%}")
    print(f"是否完整恢复：{extracted == original_message}")
    print(f"MSE：{quality['mse']:.6f}")
    print("PSNR：" + ("∞" if psnr is None else f"{psnr:.4f} dB"))
    print(f"加噪图片：{target}")

    try:
        print("提取文本：" + extracted.decode("utf-8"))
    except UnicodeDecodeError:
        print("提取结果已不是有效 UTF-8，原始字节：" + extracted.hex(" "))


if __name__ == "__main__":
    main()