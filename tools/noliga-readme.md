# Fira Code 6.2 · 紧凑无连字版

基于 Fira Code 6.2 的非官方修改版：**字格收窄 3%**，6 个字重各有正体和斜体。安装后字体名仍是 **`Fira Code`**。

**[下载紧凑版 ZIP](https://github.com/AgentXK/fira-code-no-ligatures/archive/refs/heads/compact.zip)**。解压后用浏览器打开 [preview.html](preview.html)，无需安装即可在 16px 下对照原字距与紧凑字距。

## 安装与使用

安装以下任意一套：

- **[静态版](static/)**：12 个 TTF，适合编辑器和终端。全选安装即可。
- **[可变版](variable/)**：安装 [正体](variable/FiraCode-VF.ttf) 和 [斜体](variable/FiraCode-Italic-VF.ttf) 两个 TTF。两款都支持 300–700 连续字重，默认 400。

| 字重 | 正体 | 斜体 |
| ---: | --- | --- |
| 300 | [Light](static/FiraCode-Light.ttf) | [Light Italic](static/FiraCode-LightItalic.ttf) |
| 400 | [Regular](static/FiraCode-Regular.ttf) | [Italic](static/FiraCode-Italic.ttf) |
| 450 | [Retina](static/FiraCode-Retina.ttf) | [Retina Italic](static/FiraCode-RetinaItalic.ttf) |
| 500 | [Medium](static/FiraCode-Medium.ttf) | [Medium Italic](static/FiraCode-MediumItalic.ttf) |
| 600 | [SemiBold](static/FiraCode-SemiBold.ttf) | [SemiBold Italic](static/FiraCode-SemiBoldItalic.ttf) |
| 700 | [Bold](static/FiraCode-Bold.ttf) | [Bold Italic](static/FiraCode-BoldItalic.ttf) |

macOS 可用「字体册」安装。若已安装同名版本，请先停用或替换旧版，再重启编辑器并选择 **`Fira Code`**。紧凑版的字体版本号为 `6.003`。

字距已写入字体。VS Code 选择 `"editor.fontFamily": "'Fira Code', monospace"` 即可；如果之前调过 `editor.letterSpacing`，设回 `0` 可看到字体本身的间距。

## 字距变化

- 单元格从 **1200 → 1164** 个设计单位（每 em 为 1950 单位）。在 16px 字号下，每列从 **9.85px → 9.55px**，行高不变。
- `n`、`i`、`=` 等字形只收两侧留白；`W` 等贴近格边的宽字和终端拼接符号按新格宽适配。组合重音仍为零进宽。

## 无连字的含义

- `->`、`=>`、`!=`、`===`、`<=`、`www`、`fi` 等序列分别绘制每个字符。连字替换、用占位符拼接的编程连字及其专用字形已从 TTF 中移除，强制启用 `calt`、`liga` 或 `ss10` 也不会恢复它们。
- 保留 Fira Code 的 Unicode 字符覆盖。直接输入的 `→`、`≠`、`≥`、`æ` 等本来就是单独字符，仍可正常使用。重音定位、单字形变体及终端框线也保留。
- 斜体沿用 11° 右倾与单层 `a`、`g` 的设计。

## 来源与构建

基于 [Fira Code 6.2 官方发行版](https://github.com/tonsky/FiraCode/releases/tag/6.2)，本修改版使用 [SIL Open Font License 1.1](OFL.txt)。如需重建，下载该发行版的 `Fira_Code_v6.2.zip`，在本包目录运行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools==4.69.1
.venv/bin/python tools/build_noliga.py /path/to/Fira_Code_v6.2.zip
```
