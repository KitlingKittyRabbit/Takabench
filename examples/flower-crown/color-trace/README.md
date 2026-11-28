# 花冠头像 · 彩色描图

[960 × 960 SVG](flower-crown.svg) · [PNG](flower-crown.png) · [参考图](../function-trace/reference.jpg)

彩色描图沿用原头像的取景。底色使用分层矢量色块和渐变，墨线单独成层，表情层补绘腮红、眼部高光与微笑。

## 渲染与复现

从本目录运行。渲染需要能导入 PyGObject、pycairo 和 Rsvg 2.0 的 Python 环境。

```sh
mkdir -p build
python source/paint/render.py flower-crown.svg build/flower-crown.png
```

[合成源稿](source/paint/composed-face.svg)保存了最终修饰前的底色、墨线和表情几何。安装 `lxml` 后运行下列命令可以重现最终画面。归档成图中的部分中文说明文字是在导出后补订的。

```sh
python -m pip install lxml
mkdir -p build
python source/paint/polish.py build/flower-crown.svg
```

[底色提取](source/paint/)、[墨线提取](source/ink/)和[面部绘制](source/face/)目录保留了构建过程中的脚本与分层草稿。
