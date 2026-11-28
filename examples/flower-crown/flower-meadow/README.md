# 花间来信

一张 1080 × 1280 的纯 SVG 全身插画，取用花冠头像的角色特征，补绘站姿、迎蝶动作和花海。用支持 SVG 图层的编辑器可以分别打开人物、花田、花瓣和近景花草。[SVG 原图](flower-meadow.svg) · [2160 × 2560 PNG](flower-meadow.png)

[绘制源稿](source/)里包括人物的矢量分件、花冠与服饰细节、背景花田、前景植物及合成脚本。

## 重绘

在本目录用 Python 3.9 以上版本运行。背景与前景的 SVG 已随源稿收录，也可以用前两条命令重绘。

```sh
mkdir -p build
python source/meadow_gen.py
python source/fg_scene.py
python source/assemble.py build/flower-meadow.svg
```

PNG 渲染需要能导入 PyGObject、pycairo 和 Rsvg 2.0 的 Python 环境。

```sh
python source/render.py build/flower-meadow.svg build/flower-meadow.png --scale 2
```
