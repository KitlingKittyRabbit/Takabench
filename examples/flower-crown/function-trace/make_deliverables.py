#!/usr/bin/env python3
"""Export an offline function viewer, complete equations, and explanation."""
from pathlib import Path
import csv
import json
import zipfile
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent


def fmt(x):
    return '0' if abs(x)<1e-14 else f'{x:.12g}'


def expression(s):
    if 'r' in s:
        return f"(x-({fmt(s['h'])}))^2={fmt(s['r']**2)}-(y-({fmt(s['k'])}))^2"
    terms=[]
    for i,c in enumerate(s['coefficients']):
        term=fmt(abs(c))
        if i:
            term+=f"*({s['axis']}-({fmt(s['center'])}))"
            if i>1: term+=f'^{i}'
        terms.append((' - ' if c<0 else (' + ' if i else ''))+term)
    dep='y' if s['axis']=='x' else 'x'
    a,b=s['domain'];t=s['axis']
    return f"{dep}={''.join(terms)} {{{fmt(a)}<={t}<={fmt(b)}}}"


def main():
    data=json.loads((ROOT/'curves.json').read_text(encoding='utf-8'))
    curves=data['segments']+data['conics']
    n=len(data['segments']);k=len(data['conics'])
    template=(ROOT/'viewer_template.html').read_text(encoding='utf-8')
    (ROOT/'函数描图.html').write_text(template.replace('%%DATA%%',json.dumps(data,ensure_ascii=False,separators=(',',':'))),encoding='utf-8')
    (ROOT/'equations.txt').write_text('\n'.join(expression(s) for s in curves)+'\n',encoding='utf-8')
    with (ROOT/'equation_index.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['id','category','label','degree','equation'])
        for s in curves:w.writerow([s['id'],s['category'],s.get('label',''),s.get('degree','conic'),expression(s)])
    with (ROOT/'interpolation_nodes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['id','axis','node_index','independent_value','dependent_value','domain_min','domain_max'])
        for s in data['segments']:
            for i,(t,z) in enumerate(zip(s['nodes'],s['values'])):
                w.writerow([s['id'],s['axis'],i,fmt(t),fmt(z),*map(fmt,s['domain'])])
    samples={s.get('label'):s for s in data['segments'] if s.get('manual')}
    left=samples['嘴部左弧'];right=samples['嘴部右弧'];eye=samples['左眼']
    degree_counts=Counter(s['degree'] for s in data['segments'])
    text=f'''# 花冠头像：分段函数描图

## 交付内容

- [描图效果](<function_portrait_color.png>)：纯曲线图，未叠加原图像素。
- [黑白版本](<function_portrait.png>) / [矢量版本](<function_portrait.svg>) / [坐标版](<coordinate_plot.png>)。
- [交互查看器](<函数描图.html>)：双击即可离线打开。点击线条查看方程、定义区间和插值节点；可切换等线宽、网格、单段视图。没有外部脚本或原图底图。
- [完整方程](<equations.txt>)：每行一个关系，共 {n+k} 行。花心之外的每行均有自变量区间。按行复制到支持该限制语法的绘图软件；不同软件的区间语法可能需要调整。
- [方程索引](<equation_index.csv>) / [插值节点](<interpolation_nodes.csv>) / [完整数据](<curves.json>)。
- [原图与描图对照](<comparison.png>)：左侧是原图，右侧是函数描图，避免把参考图误认作结果。

## 1. 坐标与总体表达

原图宽高均为 960 像素。设原图像素坐标为 `(u,v)`（从左上起，v 向下），数学坐标取

```text
x = (u - 480) / 100
y = (480 - v) / 100
-4.8 <= x,y <= 4.8
```

采用 **{n} 段多项式 + {k} 个圆方程**：{degree_counts[1]} 段一次、{degree_counts[2]} 段二次、{degree_counts[3]} 段三次。
主要保留头发、花冠、脸部、五官和衣领轮廓；不复刻渐变、肤色和阴影。线宽和线色是绘图样式，不是额外的函数值。眼睛是加粗的函数曲线，高光是白色线段；交互查看器可切换到等细线宽模式。

**这里是多条局部关系的并集，不是一对全局 f、g。**

对于横向段：`f_j(x)=P_j(x), g_j(y)=y`，绘制 `y=P_j(x), a_j<=x<=b_j`。
对于竖向段：`f_j(x)=x, g_j(y)=Q_j(y)`，绘制 `x=Q_j(y), c_j<=y<=d_j`。

因此每段都严格属于 `f_j(x)=g_j(y)` 的形式。圆则使用 `(x-h)^2=r^2-(y-k)^2`。

为什么不直接找一对全局 f、g？单一关系 `f(x)=g(y)` 有“矩形闭合”性质：若它包含 `(x1,y1),(x1,y2),(x2,y1)`，它必然也包含 `(x2,y2)`。任意轮廓不一定满足这个性质。例如三角形 `(0,0),(1,0),(0,1)` 的边界不包含 `(1,1)`，故不能恰好写成一个这样的等式。使用各自带区间限制的局部关系是必要的建模取舍，不应偷换为“一个全局函数”。

## 2. 拉格朗日插值

每段采用 2～4 个节点。以横向段为例：

```text
P_j(x) = sum(i=0..m) [ y_i * product(k!=i) ((x-x_k)/(x_i-x_k)) ]
1 <= m <= 3,  a_j <= x <= b_j
```

竖向段交换 x、y。所选自变量的节点互不相同，且每段在该自变量上单值；投影回折、分支或误差超限时拆段。

曲线提取使用暗色墨线骨架及局部高斯平滑，之后自适应分段插值。浅色五官以原图人工节点补充，六个花心用解析圆补充。这不是简单边缘图片：最终位图和矢量图都是通过数学曲线重新计算得到的。

### 示例 A：嘴部左弧（{left['id']}）

节点为 `(0.25,-1.87), (0.33,-1.91), (0.42,-1.92), (0.52,-1.89)`。插值展开为：

```text
{expression(left)}
```

右弧为：

```text
{expression(right)}
```

两段共享 `(0.52,-1.89)`，连成嘴部轮廓，但不强制共享导数。

### 示例 B：左眼（{eye['id']}）

```text
{expression(eye)}
```

曲线设置 21 原图像素的线宽，呈现原图的闭眼形状；开关“统一细线宽”可查看数学中心线。

### 示例 C：中间偏左花心

圆心 `(h,k)=(-0.18,2.75)`，半径 `r=0.11`：

```text
(x+0.18)^2 = 0.0121 - (y-2.75)^2
```

这条是精确的分离变量等式，不是插值近似。

## 3. 数值精度与限制

- 低阶短段插值避免全局高次插值常见的振荡；**并不宣称普通拉格朗日插值天然无过冲**。
- 自动段对平滑后的轮廓采样点，最大从属坐标残差控制为 {data['tolerance_px']} 原图像素；这只是离散样本检查，**不是原图整体误差或连续误差的严格上界**。人工节点段不作该误差保证。
- 轮廓提取与平滑本身会改变局部位置；墨线过浅处可能缺失，局部交叉与遮挡保留提取到的拓扑。色块和线条样式不属于轮廓几何误差。
- 相邻自动分段共享端点，保证位置连续；不自动保证一阶导数连续。提取时已经断开的笔画不会被强行接起来。
- 若真实局部曲线 `h` 具有 `m+1` 阶连续导数，则理论余项为 `h(x)-P_m(x)=h^(m+1)(ξ)/(m+1)! * product(x-x_i)`。原图没有已知导数界，故不把它误当作实际图像误差证明。
- 方程以局部平移基底展开，避免大坐标下的数值抵消。方程文本保留 12 位有效数字，原始节点由完整数据保存；绘图直接求拉格朗日基函数。

## 4. 重现

需要 Python 3.10+。先安装 [依赖清单](<requirements.txt>) 中的库：

```sh
python -m pip install -r requirements.txt
python trace_portrait.py
python make_deliverables.py
python validate.py
```

前三个命令分别安装依赖、从参考图重新提取并绘制、生成方程及交互查看器；最后验证节点插值、系数一致性、定义域与分段接合等条件。

已经有 [完整曲线数据](<curves.json>) 时，不需要读取参考图也能重画：

```sh
python trace_portrait.py --render-only
```

[描图程序](<trace_portrait.py>)、[导出程序](<make_deliverables.py>) 与 [验证程序](<validate.py>) 均在本目录。查看器直接用同一份节点求值，不读取或显示参考图。
'''
    (ROOT/'说明.md').write_text(text,encoding='utf-8')
    # Labeled comparison; this is the only deliverable compositing the source.
    out=Image.new('RGB',(1980,1070),'#f7f5f9')
    draw=ImageDraw.Draw(out)
    font_path=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    title=ImageFont.truetype(str(font_path),22)
    small=ImageFont.truetype(str(font_path),15)
    out.paste(Image.open(ROOT/'reference.jpg').convert('RGB'),(20,65))
    out.paste(Image.open(ROOT/'function_portrait_color.png').convert('RGB').resize((960,960),Image.Resampling.LANCZOS),(1000,65))
    draw.text((20,18),'REFERENCE',font=title,fill='#51445f')
    draw.text((1000,18),'PIECEWISE LAGRANGE CURVES',font=title,fill='#51445f')
    draw.text((20,1040),'960 x 960 source image',font=small,fill='#81768c')
    draw.text((1000,1040),f'{n} polynomial segments + {k} circles | no source-image pixels',font=small,fill='#81768c')
    out.save(ROOT/'comparison.png')
    print('Exported:',len(curves),'relations; standalone viewer and complete documentation.')
    print('Mouth example:',expression(left))
    archive=ROOT/'花冠函数描图-完整资料.zip'
    files=['函数描图.html','function_portrait.png','function_portrait_color.png','function_portrait.svg','coordinate_plot.png','comparison.png','equations.txt','equation_index.csv','interpolation_nodes.csv','curves.json','说明.md','requirements.txt','trace_portrait.py','make_deliverables.py','viewer_template.html','validate.py','validation.json','reference.jpg']
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name in files:
            p=ROOT/name
            if p.is_file():z.write(p,arcname='花冠函数描图/'+name)
    print('Archive:',archive.name)

if __name__=='__main__':main()
