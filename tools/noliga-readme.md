# Fira Code 6.2 · 无连字版

基于 Fira Code 6.2 的非官方修改版：**6 个字重，每个都有正体和斜体**。安装后字体家族名仍是 **`Fira Code`**。

在 GitHub 点击 **Code → Download ZIP** 即可下载全部字体。解压后用浏览器打开 [preview.html](preview.html)，无需安装即可对照试字。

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

macOS 可用「字体册」安装。如果已安装同名的 Fira Code，请先停用旧版，再安装本版，以免编辑器继续选用带连字的字体。重启编辑器后选择 **`Fira Code`**；普通、加粗和斜体会按样式匹配。

例如 VS Code 只需设置 `"editor.fontFamily": "'Fira Code', monospace"`，无需更改编辑器的连字开关。

## 无连字的含义

- `->`、`=>`、`!=`、`===`、`<=`、`www`、`fi` 等序列分别绘制每个字符。连字替换、用占位符拼接的编程连字及其专用字形已从 TTF 中移除，强制启用 `calt`、`liga` 或 `ss10` 也不会恢复它们。
- 保留 Fira Code 原有的 Unicode 字符覆盖和等宽字宽。直接输入的 `→`、`≠`、`≥`、`æ` 等本来就是单独字符，仍可正常使用。重音定位、单字形变体及终端框线也保留。
- 斜体沿用 11° 右倾与单层 `a`、`g` 的设计；正体沿用原字形。

## 来源与构建

基于 [Fira Code 6.2 官方发行版](https://github.com/tonsky/FiraCode/releases/tag/6.2)，本修改版使用 [SIL Open Font License 1.1](OFL.txt)。如需重建，下载该发行版的 `Fira_Code_v6.2.zip`，在本包目录运行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools==4.69.1
.venv/bin/python tools/build_noliga.py /path/to/Fira_Code_v6.2.zip
```
