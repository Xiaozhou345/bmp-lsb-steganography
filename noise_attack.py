import random

from bmp_lsb import BMP, analyze
from carrier_metadata import metadata_path, write_length


def add_noise(carrier, probability, amplitude, seed):
    """按样本独立抽取，均匀叠加 [-k, k] 的整数噪声。"""
    if not 0 <= probability <= 1:
        raise ValueError("加噪概率须为 0～100%。")
    if type(amplitude) is not int or not 1 <= amplitude <= 255:
        raise ValueError("噪声幅度须为 1～255 的整数。")
    if type(seed) is not int or not 0 <= seed <= 4294967295:
        raise ValueError("随机种子须为 0～4294967295 的整数。")
    rng = random.Random(seed)
    result = bytearray(carrier.data)
    inverse_palette = {
        gray: index for index, gray in enumerate(carrier.palette)
    }

    selected = 0
    changed = 0

    # 对真实样本值加噪声，不修改文件头和调色板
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

    return BMP.parse(result), selected, changed


def save_image(folder, name, bmp, length):
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(10000):
        suffix = f"_{i}" if i else ""
        path = folder / f"{name}{suffix}.bmp"
        if metadata_path(path).exists():
            continue
        try:
            output = path.open("xb")
        except FileExistsError:
            continue
        with output:
            output.write(bmp.data)
        write_length(path, bmp, length)
        return path
    raise FileExistsError("同名实验结果过多，请更换输出目录。")


def experiment(carrier, length, probability, amplitude, seed, folder, name):
    if type(length) is not int or not 1 <= length <= carrier.capacity:
        raise ValueError(f"消息长度须为 1～{carrier.capacity} 字节。")
    original_message = carrier.extract(length)
    noisy, selected, changed = add_noise(carrier, probability, amplitude, seed)
    target = save_image(folder, name, noisy, length)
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
    return dict(quality, selected=selected, changed=changed, target=target,
                noisy=reopened, before=original_message, after=extracted,
                wrong_bytes=wrong_bytes, wrong_bits=wrong_bits,
                accuracy=1 - wrong_bytes / length, ber=wrong_bits / (length * 8))


if __name__ == "__main__":
    from noise_gui import run
    run()
