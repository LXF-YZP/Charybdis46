Bluetooth split keyboard

## 键位布局与矩阵接线

左右手各为 4 行 × 6 列，加底部 3 个拇指键，每侧 27 键，共 54 键。
默认层最上方新增数字行：左侧为 Esc、1–5，右侧为 6–0、Backspace；
原有三行字母区和拇指键依次下移，组合键仍对应原来的按键。
其余层的新增数字行使用透明绑定。

两侧行引脚从上到下依次为：

| 行 | 内容 | Pro Micro 编号 |
| --- | --- | --- |
| 第 1 行（row 0） | 数字行 | D10 |
| 第 2 行（row 1） | QWERTY 行 | D21 |
| 第 3 行（row 2） | ASDF 行 | D20 |
| 第 4 行（row 3） | ZXCV 行 | D19 |
| 第 5 行（row 4） | 3 个拇指键 | D18 |

列引脚仍为 D4–D9（col 0–5）。从正面看，左右手前四行六列均按 col 0–5
排列；左手拇指键按 col 3–5、右手按 col 0–2 排列。

## 双轨迹球（charybdis36-studio）

主控为 nice!nano v2，右手连接电脑，左手通过 BLE 向右手转发按键和轨迹球事件。
两侧 PMW3610 接线相同：

| 信号 | Pro Micro 编号 | nRF52840 GPIO |
| --- | --- | --- |
| SCK | D0 | P0.08 |
| SDIO（MOSI/MISO 共线） | D2 | P0.17 |
| CS | D3 | P0.20 |
| MOTION | D1 | P0.06 |

矩阵使用 D10/D21/D20/D19/D18 和 D4–D9，与上述引脚不重叠。
传感器定义集中在 `config/boards/shields/chary/chary_pointing.dtsi`，
两侧驱动开关放在 `config/chary.conf`。不要再添加覆盖这些引脚的
`config/chary_right.overlay`。

PMW3610 驱动放在 `config/modules/pmw3610`，兼容当前 Zephyr 3.5 和分体从机。
驱动只上报原始位移，左手用 `zmk,input-split` 发送到右手，右手的两个
listener 分别处理两侧输入：左球始终作为鼠标滚轮（上下滚动、左右横向滚动），
右球始终移动鼠标光标，切换键位层不会交换这两个功能。
左球滚动缩放为 1/32，右球移动缩放为 1/4，均保留余数，避免小位移被整除丢弃。
转动任一轨迹球时自动临时开启鼠标层，停止输入后超时 400 ms 退出。
上电初始化额外等待 1000 ms，让 nice!nano 的 VCC 稳定。

### 鼠标层

鼠标层名为 `MOUSE`，层索引为 **2**（从 0 开始编号，是第三层）：
`0 DEFAULT`、`1 NUMBER`、`2 MOUSE`、`3 HOTKEY`。
它保留原 `SYMBOL` 层的数字小键盘、方向键和鼠标按键。
除了轨迹球自动触发，也可按住右手最靠中间的拇指键（`&mo 2`）手动进入；
按住 Tab 或等号键（`&lt 2 TAB` / `&lt 2 EQUAL`）也可进入。
在该层，默认层的 U/J/M 位置为鼠标左键，O/L 位置为鼠标右键，H 位置为鼠标中键。

## 构建、刷入与验证

GitHub Actions 按 `build.yaml` 分别生成左右手 UF2。本地 west 工作区执行：

```sh
west update
west build -p -s zmk/app -d build/left -b nice_nano_v2 -S zmk-usb-logging -- -DSHIELD=chary_left -DZMK_CONFIG=/绝对路径/Charybdis46/config
west build -p -s zmk/app -d build/right -b nice_nano_v2 -S 'studio-rpc-usb-uart zmk-usb-logging' -- -DSHIELD=chary_right -DZMK_CONFIG=/绝对路径/Charybdis46/config -DCONFIG_ZMK_STUDIO=y
```

左右手必须刷入同一次构建的对应固件。先通过右手 USB 测试右球移动光标，再让
左手通过 BLE 连接右手测试左球滚轮。在默认层、数字层、鼠标层分别检查两球
功能保持一致，再测试自动进入层 2、停止输入后退出，以及手动进入层 2 和鼠标按键。

普通固件保留右手 Studio RPC。诊断固件通过 USB 日志串口记录矩阵扫描。
启动 PMW3610 后应出现 `PMW3610 initialized`。若出现 `Failed self-test`、
`Incorrect product id` 或 `PMW3610 initialization failed`，检查对应侧
VCC/GND、SPI 接线和焊接。若右球正常、左侧按键正常但左球无事件，先确认
两侧都已刷入新固件；仍失败时再检查分体 BLE 的输入服务发现和日志。

