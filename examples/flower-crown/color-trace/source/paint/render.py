#!/usr/bin/python3
"""Render the stand-alone SVG through librsvg (not the source portrait)."""
import sys
from pathlib import Path
import gi
import cairo
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
src,out=map(Path,sys.argv[1:3]);dim=int(sys.argv[3]) if len(sys.argv)>3 else 960
im=cairo.ImageSurface(cairo.FORMAT_ARGB32,dim,dim)
ctx=cairo.Context(im);h=Rsvg.Handle.new_from_file(str(src))
vp=Rsvg.Rectangle();vp.x=vp.y=0;vp.width=vp.height=dim
h.render_document(ctx,vp);im.write_to_png(str(out));print(f'{out} — {dim} × {dim}')
