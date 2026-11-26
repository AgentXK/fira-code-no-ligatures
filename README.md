# Fira Code 6.2 · 无连字版

**[下载标准版和紧凑版（同一个 ZIP）](https://github.com/AgentXK/fira-code-no-ligatures/archive/refs/heads/main.zip)**。解压后，用浏览器打开 [preview.html](preview.html)，不用安装就能并排对比两种字距的正体和斜体。

| 选择字距 | 16px 字号下每列宽度 | 静态字体 | 可变字体 |
| --- | ---: | --- | --- |
| [标准版 `standard/`](standard/)：保留原字距 | 9.85px | [12 个 TTF](standard/static/) | [正体](standard/variable/FiraCode-VF.ttf) · [斜体](standard/variable/FiraCode-Italic-VF.ttf) |
| [紧凑版 `compact/`](compact/)：字格窄 3% | 9.55px | [12 个 TTF](compact/static/) | [正体](compact/variable/FiraCode-VF.ttf) · [斜体](compact/variable/FiraCode-Italic-VF.ttf) |

两套都包含 **Light 300、Regular 400、Retina 450、Medium 500、SemiBold 600、Bold 700**，每个字重各有正体和斜体。紧凑版减小字形两侧的留白，并相应调整宽字和终端拼接符号；行高与标准版相同。

## 安装

1. **只选一种字距**。两套的字体家族名和文件名都保留为 `Fira Code` 系列，同时安装会发生同名冲突。如果已安装同名旧版，请先停用或替换。
2. 在所选目录里，安装 `static/` 的 12 个 TTF，或安装 `variable/` 的 2 个 TTF，二选一。可变版支持 300–700 连续字重，默认 400。
3. macOS 可用「字体册」安装。重启编辑器，字体家族选择 **`Fira Code`** 即可。VS Code 的 `editor.letterSpacing` 设为 `0`，即为字体自带的字距。

## 无连字的含义

- `->`、`=>`、`!=`、`===`、`<=`、`www`、`fi` 等序列分别绘制每个字符。连字替换、用占位符拼接的编程连字及其专用字形已从 TTF 中移除，强制启用 `calt`、`liga` 或 `ss10` 也不会恢复它们。
- 保留 Fira Code 的 Unicode 字符覆盖。直接输入的 `→`、`≠`、`≥`、`æ` 等本来就是单独字符，仍可正常使用。重音定位、单字形变体及终端框线也保留。
- 斜体沿用 11° 右倾与单层 `a`、`g` 的设计。

## 来源与构建

这是基于 [Fira Code 6.2 官方发行版](https://github.com/tonsky/FiraCode/releases/tag/6.2) 的非官方修改版，沿用 [SIL Open Font License 1.1](OFL.txt)。如需重建两个版本，下载该发行版的 `Fira_Code_v6.2.zip`，在本包目录运行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools==4.69.1
.venv/bin/python tools/build_noliga.py /path/to/Fira_Code_v6.2.zip
```

输出在 `NoLiga/standard/` 和 `NoLiga/compact/`，同时生成合集 `FiraCode-NoLiga-6.2.zip`。
