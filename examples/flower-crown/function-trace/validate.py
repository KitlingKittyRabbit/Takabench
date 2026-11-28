#!/usr/bin/env python3
"""Numerical and artifact checks; not an image-similarity certificate."""
import json
from pathlib import Path
from collections import defaultdict
import numpy as np
from trace_portrait import lagrange_eval, sample_segment, ROOT


def main():
    data=json.loads((ROOT/'curves.json').read_text(encoding='utf-8'))
    segs=data['segments'];conics=data['conics']
    max_node_error=max_coefficient_error=max_gap=0.0
    groups=defaultdict(list)
    for s in segs:
        t=np.array(s['nodes']);v=np.array(s['values'])
        assert 1<=s['degree']<=3 and len(t)==s['degree']+1
        assert np.all(np.diff(t)>0),s['id']
        assert s['domain']==[t[0],t[-1]],s['id']
        node_error=float(np.max(np.abs(lagrange_eval(t,v,t)-v)))
        max_node_error=max(max_node_error,node_error)
        q=np.linspace(t[0],t[-1],257)
        a=lagrange_eval(t,v,q)
        b=np.polynomial.polynomial.polyval(q-s['center'],s['coefficients'])
        assert np.all(np.isfinite(a))
        coeff_error=float(np.max(np.abs(a-b)))
        max_coefficient_error=max(max_coefficient_error,coeff_error)
        assert node_error<1e-10 and coeff_error<1e-9,s['id']
        if not s.get('manual'):
            assert s['fit_error_px']<=data['tolerance_px']+1e-8,s['id']
            groups[s['path']].append(s)
        assert np.max(np.abs(sample_segment(s,257)))<5.0,s['id']
    for path,ss in groups.items():
        for a,b in zip(ss,ss[1:]):
            p=sample_segment(a,2);q=sample_segment(b,2)
            gap=float(np.min(np.linalg.norm(p[:,None,:]-q[None,:,:],axis=-1)))
            max_gap=max(max_gap,gap)
            # <0.04 pixels: path fragments below that size may be discarded.
            assert gap<.00041,(path,a['id'],b['id'],gap)
    for c in conics:
        x=np.linspace(c['h']-c['r'],c['h']+c['r'],251)
        y=c['k']+np.sqrt(np.maximum(0,c['r']**2-(x-c['h'])**2))
        residual=np.max(np.abs((x-c['h'])**2+(y-c['k'])**2-c['r']**2))
        assert residual<1e-12
    svg=(ROOT/'function_portrait.svg').read_text(encoding='utf-8')
    assert '<image' not in svg and '<path' in svg,'SVG must contain curves, not a raster image.'
    html=ROOT/'函数描图.html'
    if html.exists():
        text=html.read_text(encoding='utf-8')
        assert '%%DATA%%' not in text
        assert '<img' not in text and '<script src' not in text
        assert 'data:image' not in text
        eqs=(ROOT/'equations.txt').read_text(encoding='utf-8').splitlines()
        assert len(eqs)==len(segs)+len(conics)
    report=dict(passed=True,polynomial_count=len(segs),circle_count=len(conics),
        max_interpolation_node_error_math_units=max_node_error,
        max_shifted_polynomial_equivalence_error_math_units=max_coefficient_error,
        max_adjacent_auto_piece_endpoint_gap_px=max_gap*100,
        max_smoothed_sample_residual_px=max(s['fit_error_px'] for s in segs if s['fit_error_px'] is not None),
        svg_contains_no_raster=True,
        scope='Numerical consistency and local sampled fit checks only; not original-image similarity or a continuous error bound.')
    (ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
