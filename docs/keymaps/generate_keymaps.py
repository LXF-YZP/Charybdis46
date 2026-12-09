"""Render the current ZMK keymap as four PNGs (requires Pillow)."""

from functools import lru_cache
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = ROOT / "config/chary.keymap"
FONT = "/System/Library/Fonts/PingFang.ttc"
SCALE = 2
WIDTH, HEIGHT = 1800, 1090
BG = "#F3F5F8"
INK = "#172C46"
MUTED = "#697B91"
THEMES = ["#2863BD", "#7053AE", "#008476", "#AF661D"]
TITLES = ["默认层", "数字层", "鼠标层", "系统快捷层"]
DESCRIPTIONS = [
    "数字行 + QWERTY；Tab / = 点按输入，按住进入鼠标层。",
    "按住左手最靠中间的拇指键进入；松开退出。",
    "转动任一轨迹球自动进入（超时 400 ms）；也可按住右手最靠中间的拇指键。",
    "鼠标层内按住左手最靠中间的拇指键进入；蓝牙配置编号为 0–4。",
]


@lru_cache(maxsize=None)
def font(size, bold=False):
    # PingFang SC: regular index 2, semibold index 8 on macOS.
    return ImageFont.truetype(FONT, size * SCALE, index=8 if bold else 2)


def box(draw, rect, fill, outline=None, radius=14, width=1):
    draw.rounded_rectangle(
        tuple(round(v * SCALE) for v in rect),
        radius=radius * SCALE,
        fill=fill,
        outline=outline,
        width=width * SCALE,
    )


def text(draw, xy, value, size=24, color=INK, bold=False, anchor="lt", max_width=None):
    while max_width and draw.textlength(value, font=font(size, bold)) > max_width * SCALE:
        size -= 1
        if size < 12:
            raise ValueError(f"Label does not fit: {value}")
    draw.text(
        (round(xy[0] * SCALE), round(xy[1] * SCALE)),
        value,
        font=font(size, bold),
        fill=color,
        anchor=anchor,
    )


def read_layers():
    source = SOURCE.read_text()
    matches = re.findall(
        r"(\w+_layer)\s*\{\s*label\s*=\s*\"([^\"]+)\";\s*bindings\s*=\s*<(.*?)>;",
        source,
        re.S,
    )
    layers = []
    for _, label, body in matches:
        bindings = [re.sub(r"\s+", " ", value.strip()) for value in re.findall(r"&[^&]+", body)]
        if len(bindings) != 54:
            raise ValueError(f"Expected 54 keys in {label}, found {len(bindings)}")
        layers.append((label, bindings))
    if [label for label, _ in layers] != ["DEFAULT", "NUMBER", "MOUSE", "HOTKEY"]:
        raise ValueError("Update layer captions for the new layer order")
    return layers


def key_label(binding):
    args = binding.split()
    behavior = args[0]
    if behavior == "&trans":
        return "↓", "透传", "transparent"
    if behavior == "&none":
        return "—", "无动作", "none"
    if behavior == "&mo":
        return f"层 {args[1]}", "按住进入", "layer"
    if behavior == "&lt":
        return {"TAB": "Tab", "EQUAL": "="}[args[2]], f"按住 → 层 {args[1]}", "layer"
    if behavior == "&mkp":
        return {"LCLK": "左键", "RCLK": "右键", "MCLK": "中键"}[args[1]], "鼠标", "mouse"
    if behavior == "&bt":
        if args[1] == "BT_CLR":
            return "清除配对", "当前蓝牙档位", "system"
        if args[1] == "BT_SEL":
            return f"蓝牙 {args[2]}", "选择配置", "system"
    if behavior == "&sys_reset":
        return "重启", "键盘系统", "system"
    if behavior == "&out":
        return {"OUT_USB": "USB", "OUT_BLE": "蓝牙"}[args[1]], "切换输出", "system"
    if behavior == "&kp":
        code = args[1]
        if re.fullmatch(r"N\d", code):
            return code[1:], "", "normal"
        if re.fullmatch(r"KP_N\d", code):
            return code[4:], "数字小键盘", "keypad"
        keypad = {"KP_SLASH": "/", "KP_ASTERISK": "*", "KP_SUBTRACT": "−"}
        if code in keypad:
            return keypad[code], "数字小键盘", "keypad"
        names = {
            "ESC": "Esc", "BACKSPACE": "退格", "CAPSLOCK": "Caps", "LSHFT": "L Shift",
            "RSHFT": "R Shift", "LCTRL": "L Ctrl", "ENTER": "Enter", "SPACE": "空格",
            "SEMI": ";", "SQT": "'", "COMMA": ",", "DOT": ".", "FSLH": "/",
            "EXCL": "!", "AT": "@", "POUND": "#", "DLLR": "$", "PRCNT": "%",
            "CARET": "^", "AMPS": "&", "STAR": "*", "LPAR": "(", "RPAR": ")",
            "UNDER": "_", "UP": "↑", "DOWN": "↓", "RIGHT": "→", "PG_DN": "PgDn",
        }
        if code in names:
            return names[code], "", "normal"
        if re.fullmatch(r"[A-Z]|F\d+", code):
            return code, "", "normal"
    raise ValueError(f"Unsupported binding: {binding}")


def key(draw, x, y, binding):
    primary, secondary, kind = key_label(binding)
    palette = {
        "normal": ("#FFFFFF", "#D8E0EA", INK),
        "transparent": ("#EDF1F6", "#D8E0EA", "#8492A6"),
        "none": ("#E8ECF1", "#DCE2EA", "#8A96A5"),
        "layer": ("#EDE7FA", "#D1C2EA", "#624299"),
        "mouse": ("#DDF3EC", "#99D3C1", "#006B59"),
        "keypad": ("#E7F0FC", "#C7D9EF", "#275A98"),
        "system": ("#FFF1DD", "#E8CAA4", "#8C5015"),
    }
    fill, border, color = palette[kind]
    box(draw, (x, y + 4, x + 112, y + 104), "#DEE5EE")
    box(draw, (x, y, x + 112, y + 100), fill, border)
    text(draw, (x + 56, y + (37 if secondary else 49)), primary, 33, color, True,
         anchor="mm", max_width=100)
    if secondary:
        text(draw, (x + 56, y + 75), secondary, 17, color, anchor="mm", max_width=101)


def render(index, label, bindings):
    image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), BG)
    draw = ImageDraw.Draw(image)
    accent = THEMES[index]
    box(draw, (64, 42, 156, 124), accent, radius=20)
    text(draw, (110, 83), f"{index:02d}", 43, "#FFFFFF", True, anchor="mm")
    text(draw, (184, 48), f"{label}  /  {TITLES[index]}", 40, bold=True)
    text(draw, (185, 104), DESCRIPTIONS[index], 23, MUTED, max_width=1540)
    text(draw, (64, 153), "CHARYBDIS  ·  54 KEYS  ·  charybdis36-studio", 18, MUTED)
    text(draw, (428, 207), "左手  /  LEFT", 22, MUTED, True, anchor="mm")
    text(draw, (1368, 207), "右手  /  RIGHT", 22, MUTED, True, anchor="mm")
    left_x, right_x = 64, 1004
    for row in range(4):
        for col in range(12):
            x = (left_x if col < 6 else right_x) + (col % 6) * 124
            key(draw, x, 245 + row * 114, bindings[row * 12 + col])
    for offset in range(6):
        x = (left_x + 3 * 124 if offset < 3 else right_x) + (offset % 3) * 124
        key(draw, x, 796, bindings[48 + offset])
    for x, caption, detail in (
        (left_x, "左球 · 鼠标滚轮", "上下 / 横向滚动"),
        (right_x, "右球 · 光标移动", "转动自动进入 MOUSE 层"),
    ):
        box(draw, (x, 716, x + 732, 774), "#E4EBF3", radius=12)
        text(draw, (x + 22, 746), caption, 22, INK, True, anchor="lm")
        text(draw, (x + 710, 746), detail, 19, MUTED, anchor="rm")
    draw.line((64 * SCALE, 944 * SCALE, 1736 * SCALE, 944 * SCALE), fill="#D3DCE7", width=2 * SCALE)
    legends = [(64, "#EDF1F6", "↓ 透传下层"), (355, "#E8ECF1", "— 无动作"),
               (629, "#EDE7FA", "按住切层"), (900, "#DDF3EC", "鼠标按键"),
               (1176, "#E7F0FC", "数字小键盘"), (1480, "#FFF1DD", "系统功能")]
    for x, fill, caption in legends:
        box(draw, (x, 970, x + 24, 994), fill, "#BCCADC", radius=5)
        text(draw, (x + 36, 982), caption, 21, MUTED, anchor="lm")
    text(draw, (64, 1024), "透传键沿当前激活的下层查找绑定；图片展示每键绑定，不含组合键。", 19, MUTED)
    text(draw, (1736, 1024), "SOURCE: config/chary.keymap", 18, MUTED, anchor="rt")
    target = OUT / f"layer-{index}-{label.lower()}.png"
    image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).save(target, optimize=True)
    print(target)


if __name__ == "__main__":
    for index, (label, bindings) in enumerate(read_layers()):
        render(index, label, bindings)
