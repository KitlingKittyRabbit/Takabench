"""Assemble the editable plates; all external designs are incorporated as native SVG nodes."""
from copy import deepcopy
from pathlib import Path
import argparse
import xml.etree.ElementTree as ET
from ornament import blossom, crown, embroidery, brooch, handflowers

HERE = Path(__file__).resolve().parent
NS = 'http://www.w3.org/2000/svg'
XLINK = 'http://www.w3.org/1999/xlink'
INK = 'http://www.inkscape.org/namespaces/inkscape'
ET.register_namespace('', NS)
ET.register_namespace('xlink', XLINK)
ET.register_namespace('inkscape', INK)
T = lambda local: f'{{{NS}}}{local}'


def nodes(fragment):
    root = ET.fromstring(f'<svg xmlns="{NS}" xmlns:xlink="{XLINK}">{fragment}</svg>')
    return list(root)


def add_plate(root, filename, name, label):
    plate = ET.parse(HERE / filename).getroot()
    layer = ET.SubElement(root, T('g'), {'id': name, f'{{{INK}}}groupmode': 'layer', f'{{{INK}}}label': label})
    for attr in ('fill', 'stroke', 'stroke-linecap', 'stroke-linejoin', 'opacity', 'style'):
        if attr in plate.attrib:
            layer.set(attr, plate.attrib[attr])
    for child in plate:
        if child.tag not in (T('desc'), T('title'), T('metadata')):
            layer.append(deepcopy(child))


def assemble(dest, draft=False):
    root = ET.Element(T('svg'), {'version': '1.1', 'width': '1080', 'height': '1280', 'viewBox': '0 0 1080 1280', 'role': 'img', 'aria-labelledby': 'plate-title plate-desc', 'lang': 'zh-CN'})
    ET.SubElement(root, T('title'), {'id': 'plate-title'}).text = '花间来信'
    ET.SubElement(root, T('desc'), {'id': 'plate-desc'}).text = '清晨的花海中，戴着紫白花冠的银发少女闭眼浅笑。她穿着绣花白裙，指间拈着一束小花，一只淡紫色蝴蝶停驻在另一只手上方。'
    root.extend(nodes((HERE/'figure-defs.part').read_text()))
    if draft and not (HERE/'meadow.svg').exists():
        ET.SubElement(root, T('rect'), {'width':'1080','height':'1280','fill':'#b6d3cc'})
    else:
        add_plate(root,'meadow.svg','landscape','远山与晨光花田')
        trees = root.find('.//*[@id="bg-ridge-trees"]')
        oak_parts = list(trees)[-3:]
        oak = ET.SubElement(trees, T('g'), {'id':'bg-hilltop-oak', 'transform':'translate(94 -15)'})
        for piece in oak_parts:
            trees.remove(piece)
            oak.append(piece)
    subject = ET.SubElement(root, T('g'), {'id':'figure', f'{{{INK}}}groupmode':'layer', f'{{{INK}}}label':'花冠少女', 'stroke-miterlimit':'3.5'})
    for part in ('hair-back','legs','arms','skirt','bodice','portrait'):
        subject.extend(nodes((HERE / (part+'.part')).read_text()))
    for ident, art in [('hem-embroidery', embroidery()), ('throat-flower', brooch()), ('flower-crown', crown())]:
        target = subject.find(f'.//*[@id="{ident}"]')
        target.extend(nodes(art))
    subject.extend(nodes(handflowers()))
    subject.extend(nodes((HERE/'contact.part').read_text()))
    # Ribbons wrap around the stockings and disappear at the far contour.
    stockings = [p for p in subject.iter(T('path')) if p.get('fill') == 'url(#stocking)']
    clip = ET.SubElement(root.find(T('defs')), T('clipPath'), {'id':'stocking-contours', 'clipPathUnits':'userSpaceOnUse'})
    for shape in stockings:
        ET.SubElement(clip, T('path'), {'d':shape.get('d')})
    subject.find('.//*[@id="crossed-satin-ribbons"]').set('clip-path','url(#stocking-contours)')
    root.extend(nodes((HERE/'breeze.part').read_text()))
    for ident, label in {
        'ground-contact': '足下投影', 'long-hair-in-the-wind': '被风托起的长发',
        'feet-and-stockings': '双腿与系带鞋', 'gesture': '手臂与肩颈',
        'skirt-and-petticoat': '花瓣裙与衬裙', 'bodice-ribbons-and-brooch': '上衣、腰带与胸饰',
        'face-framing-locks': '垂落的发束', 'portrait': '面容与花冠',
        'flowers-in-her-hand': '手中的花枝', 'ground-at-her-feet': '鞋边草叶',
        'the-visitor': '来访的蝴蝶与风中花瓣',
    }.items():
        group = root.find(f'.//*[@id="{ident}"]')
        group.set(f'{{{INK}}}groupmode','layer')
        group.set(f'{{{INK}}}label', label)
    if (HERE/'foreground.svg').exists() or not draft:
        add_plate(root,'foreground.svg','foreground-botanicals','近景花草')
    tree = ET.ElementTree(root)
    ET.indent(tree, space='  ')
    tree.write(dest, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--draft',action='store_true')
    options=parser.parse_args()
    assemble(options.output,options.draft)
