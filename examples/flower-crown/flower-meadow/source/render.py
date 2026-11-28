"""Render the SVG in its view box, either as a full plate or as a detail proof."""
import argparse
from pathlib import Path
import gi
import cairo
gi.require_version('Rsvg', '2.0')
from gi.repository import Rsvg

parser = argparse.ArgumentParser()
parser.add_argument('svg', type=Path)
parser.add_argument('png', type=Path)
parser.add_argument('--scale', type=float, default=1.0)
parser.add_argument('--crop', type=float, nargs=4, default=(0, 0, 1080, 1280), metavar=('X', 'Y', 'W', 'H'))
args = parser.parse_args()
x, y, w, h = args.crop
img = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(w * args.scale), round(h * args.scale))
ctx = cairo.Context(img)
ctx.scale(args.scale, args.scale)
ctx.translate(-x, -y)
handle = Rsvg.Handle.new_from_file(str(args.svg))
rect = Rsvg.Rectangle()
rect.x = rect.y = 0
rect.width, rect.height = 1080, 1280
handle.render_document(ctx, rect)
img.write_to_png(str(args.png))
img.finish()
print(args.png.name, round(w * args.scale), '×', round(h * args.scale))
