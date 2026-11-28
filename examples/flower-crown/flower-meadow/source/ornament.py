"""Small hand-drawn details for the Floralia illustration. Dimensions are in the plate's viewBox."""
import math
import random


def blossom(x, y, size, colour, angle=0, squash=1, count=5, outline=None, seed=0):
    rng = random.Random(seed + int(x * 11 + y))
    ink = outline or ('#827183' if colour in ('white', 'ivory') else '#76647e')
    core = {'white': '#cc8fa5', 'ivory': '#ceb788', 'lilac': '#a07ab4', 'orchid': '#b78ca6'}[colour]
    pieces = [f'<g transform="translate({x} {y}) rotate({angle}) scale({size/24:.4f} {size*squash/24:.4f})" stroke-linejoin="round" stroke-linecap="round">']
    for i in range(count):
        a = i * 360 / count + rng.uniform(-5.5, 5.5)
        w, h = rng.uniform(.87, 1.04), rng.uniform(.87, 1.07)
        middle = 'Q-3.8 -25.7 -.1 -23.8 Q5.2 -25.6 9.3 -19.7' if (i + seed) % 3 == 0 else 'C-5.2 -25.8 4.7 -26.1 9.1 -19.9'
        pieces.append(f'<g transform="rotate({a:.2f}) scale({w:.3f} {h:.3f})"><path d="M-1.6 1 C-4.7 -.6 -13.2 -8.1 -11.2 -16.5 Q-10.9 -20.1 -8 -22.3 {middle} C14.9 -12.2 8.2 -3.7 2.1 .2 Q.4 1.6 -1.6 1Z" fill="url(#crown-{colour})" stroke="{ink}" stroke-width="1.55"/>')
        pieces.append(f'<path d="M-1 -.2 Q-7.9 -7 -7.5 -15 Q-6 -8.9 -2 -6 Q-3.8 -12.6 -1.3 -16 Q-2 -8 .2 -4.3 Q4.8 -8.9 6.1 -12.8 Q6.3 -7.3 2.2 -1Z" fill="{core}" opacity=".44"/><path d="M-9.3 -15.7 Q-9.2 -21 -4.6 -22.6" fill="none" stroke="#fffdf7" opacity=".83" stroke-width="1.12"/></g>')
    pieces.append('<g fill="#ead19c" stroke="#cda977" stroke-width=".58">')
    for i in range(8):
        a = i * math.tau / 8 + .23
        r = rng.uniform(4, 6.1)
        px, py = r * math.sin(a), r * math.cos(a)
        pieces.append(f'<path d="M0 0 L{px:.2f} {py:.2f}" fill="none"/><ellipse cx="{px:.2f}" cy="{py:.2f}" rx=".86" ry="1.02"/>')
    pieces.append('</g><path d="M-3.8 -.8 Q-3.1 -4.5 -.1 -4.1 Q3.3 -4.7 4 -1.2 Q5.2 1.9 1.6 3.7 Q-1.4 5 -3.3 2.5 Q-4.5 1.4 -3.8 -.8Z" fill="url(#gold)" stroke="#a18a72" stroke-width=".8"/><ellipse cx="-1" cy="-1.6" rx="1.65" ry="1.1" fill="#fff8c9"/></g>')
    return ''.join(pieces)


def leaf(x, y, length, a, width=1, edge='#647e78'):
    return f'''<g transform="translate({x} {y}) rotate({a}) scale({width*length/26:.3f} {length/26:.3f})" stroke-linecap="round" stroke-linejoin="round"><path d="M0 1 C-9.4 -3.5 -9.3 -14.7 -5.6 -20.3 Q-2.2 -24.8 -1 -27 C.7 -21.6 9.2 -18.3 8 -11.2 C7.8 -5.5 5.2 -.9 0 1Z" fill="url(#crown-leaf)" stroke="{edge}" stroke-width="1.7"/><path d="M.5 -1 Q-1.5 -14 -1 -22.6 Q-3.6 -14 -2 -7 Q-4.8 -10.5 -6.3 -12.3 Q-5.8 -5.4 .5 -1Z" fill="#72aba5"/><path d="M.1 -1 Q.8 -12.8 -1.4 -22.2 M0 -9 Q3 -11 5.4 -15" fill="none" stroke="#e1ead1" stroke-width=".85"/></g>'''


def pearl_spray(x, y, r, angle, colour='#fdefeb'):
    return f'''<g transform="translate({x} {y}) rotate({angle}) scale({r})" stroke-linecap="round"><path d="M0 1 Q2 -13 -1 -23 M1 -10 Q9 -16 10 -20 M.4 -15 Q-5 -19 -7 -22" fill="none" stroke="#8d9e86" stroke-width="1.2"/><g fill="{colour}" stroke="#998ca1" stroke-width="1"><ellipse cx="-1.5" cy="-24.3" rx="2.45" ry="4.1" transform="rotate(-13 -1.5 -24.3)"/><ellipse cx="10.4" cy="-20.4" rx="2.4" ry="3.3" transform="rotate(26 10.4 -20.4)"/><ellipse cx="-7.4" cy="-23" rx="2.15" ry="3.3" transform="rotate(-32 -7.4 -23)"/></g></g>'''


def crown():
    s = ['<path d="M399 229 C409 249 476 269 531 277 C586 291 651 276 671 242" fill="none" stroke="#b4b3cc" stroke-width="10" opacity=".65"/>']
    blooms = [(444,183,14.5,'ivory',-14,.76),(417,195,19,'orchid',29,.84),(397,217,18.7,'lilac',-9,.91),(388,234,11,'white',22,.92),(409,239,25.8,'white',-14,.96),(449,252,25.5,'lilac',24,.99),(488,257,21.9,'white',-5,.97),(521,269,21.8,'orchid',27,.95),(561,274,26.9,'ivory',8,1),(605,272,24.6,'lilac',-9,1),(643,262,19.9,'white',23,.98),(670,245,20.8,'orchid',-13,.92),(665,218,17,'lilac',24,.86),(645,202,12.9,'ivory',-8,.88)]
    # Loosely wound willow stems and leaves weave between the larger flowers.
    s += ['<path d="M444 181 Q405 182 390 224 C382 240 410 251 431 254 Q486 266 535 274 C590 291 637 271 664 254 C686 242 678 214 644 197" fill="none" stroke="#698b7f" stroke-width="4.6"/><path d="M390 229 C398 251 474 256 533 272 C589 286 644 269 667 250" fill="none" stroke="#e6daa7" stroke-width="1.4"/>']
    leaves = [(437,184,25,21,.66),(431,184,22,-46,.66),(421,197,26,-70,.78),(401,213,24,-67,.69),(394,231,26,-105,.82),(407,242,25,-129,.9),(425,247,21,25,.75),(427,248,26,-137,.92),(448,255,24,147,.81),(467,254,23,9,.9),(468,258,25,-142,.96),(489,257,19,-16,.7),(503,263,25,28,.78),(500,267,21,160,.99),(535,272,28,155,.79),(540,270,26,17,.92),(565,273,27,-155,.82),(580,276,29,141,.8),(584,270,25,28,.87),(606,269,23,-8,.72),(619,268,29,149,.84),(624,267,25,35,.74),(650,262,24,115,.8),(653,257,21,42,.83),(673,248,27,85,.83),(674,228,26,52,.74),(661,215,23,7,.78),(651,201,20,-18,.78),(640,200,23,-47,.67)]
    for item in leaves:
        s.append(leaf(*item))
    for pos in [(430,184,.9,18),(394,224,.82,-65),(468,254,.72,-7),(501,264,.77,153),(587,273,.72,-8),(651,262,.85,116),(670,235,.72,49),(641,201,.85,-21)]:
        s.append(pearl_spray(*pos))
    # The shadows shift down over the crown of white hair, towards the viewer.
    for x,y,r,c,a,q in blooms:
        s.append(f'<ellipse cx="{x+1.6}" cy="{y+4}" rx="{r*.93:.2f}" ry="{r*q*.89:.2f}" fill="#9793ac" opacity=".26"/>')
    for i,(x,y,r,c,a,q) in enumerate(blooms):
        s.append(blossom(x,y,r,c,a,q,seed=12+i))
    s.append('<path d="M678 251 C688 262 686 274 685 281 M682 264 Q692 269 693 275" fill="none" stroke="#a5a681" stroke-width="1.2"/><path d="M681 279 Q685 274 688 280 Q689 285 684 290 Q680 285 681 279Z M690 274 Q693 271 696 275 Q697 279 694 282 Q689 279 690 274Z" fill="url(#crown-ivory)" stroke="#a4969c" stroke-width="1"/>')
    return ''.join(s)


def brooch():
    return blossom(532,486,19,'ivory',-16,.91,7,outline='#897b92',seed=4) + '''<g transform="rotate(11 532 486)"><ellipse cx="532" cy="486" rx="10.3" ry="12.6" fill="url(#gold)" stroke="#79687e" stroke-width="1.55"/><ellipse cx="532" cy="486" rx="8.05" ry="10.25" fill="url(#opal)" stroke="#6b8d9c" stroke-width="1.2"/><path d="M525 484 L530 477 L535 478 L537 485 L531.2 491Z" fill="#c0efea" opacity=".57"/><path d="M530.4 491 L536.9 485 L536.5 491 L532.2 494.5Z" fill="#a4c0de"/><path d="M525.3 483.2 Q525.6 477.9 530.8 477.7 Q529.1 481.6 525.3 483.2Z" fill="#fffff4"/><circle cx="535.5" cy="489.3" r="1.25" fill="#f7ffff"/></g><path d="M529.5 498 Q527.4 505 529.4 510" fill="none" stroke="#bb9b7f" stroke-width="1.25"/><path d="M529.4 508.4 Q523.7 514.7 529.1 517.2 Q534.3 516.6 529.4 508.4Z" fill="url(#opal)" stroke="#8e8e9c" stroke-width=".8"/>'''


def embroidery():
    # Each motif lies along the fall of its own gore rather than on a horizontal row.
    motif = '''<g stroke-linecap="round" stroke-linejoin="round"><path d="M0 0 C9 -9 3 -17 4 -27 M4 -13 Q-2 -17 -6 -24 M4 -9 Q12 -13 16 -21" fill="none" stroke="#b89b80" stroke-width="1.25"/><path d="M3 -13 Q-5 -13 -8 -22 Q-.2 -20 3 -13Z M7 -12 Q9 -20 16 -21 Q14 -14 7 -12Z M4 -23 Q-.4 -28 2.7 -34 Q6.6 -30 4 -23Z" fill="#b5c9bc" stroke="#94ada5" stroke-width=".68"/><path d="M5 -11 Q4 -17 8 -21 Q11 -18 9 -15 Q12 -17 14 -15 Q12 -10 5 -11Z M1 -19 Q-4 -18 -6.5 -22.4 Q-3.4 -24.3 -.4 -21.3 Q-1 -25.4 1 -26.5 Q4.2 -22 1 -19Z" fill="#dfcee2" stroke="#b3a3b9" stroke-width=".65"/><circle cy="1.2" r="1.6" fill="#dfc48f"/><circle cx="-.8" cy="-36" r="1.2" fill="#e1d5b9"/><path d="M-6.8 -25.5 l-1 -2.7 M16.5 -24 l1.9 -2.3" stroke="#c7ad8f" stroke-width=".8"/></g>'''
    out=[]
    for x,y,s,a in [(352,803,.43,42),(384,824,.63,31),(433,848,.83,25),(471,863,.65,17),(523,873,.9,1),(546,876,.46,-7),(600,880,.83,-11),(648,858,.65,-20),(696,849,.91,-30),(743,824,.67,-35),(787,804,.48,-45)]:
        out.append(f'<g transform="translate({x} {y}) rotate({a}) scale({s})">{motif}</g>')
    return ''.join(out)


def handflowers():
    s=['<g id="flowers-in-her-hand" stroke-linejoin="round" stroke-linecap="round"><g fill="none" stroke="#668c7d" stroke-width="1.75"><path d="M714 700 Q731 662 751 607 M717 701 C727 674 737 648 772 628 M710 698 Q733 649 738 615 M715 698 Q725 664 722 634"/></g><path d="M718 685 Q732 647 749 611" fill="none" stroke="#d1dab5" stroke-width=".85"/>']
    for pos in [(736,643,15,29,.61),(734,649,12,-48,.69),(747,633,14,68,.62),(725,662,15,-59,.66),(727,653,12,-31,.6),(745,621,10,-39,.65),(738,631,11,34,.62)]:
        s.append(leaf(*pos))
    s.extend((pearl_spray(738,624,.65,12,'#e7d4f0'),pearl_spray(725,637,.59,-26,'#e6cbed'),blossom(752,607,13.3,'ivory',13,.79,6,seed=62),blossom(771,627,9.9,'orchid',-25,.71,seed=14),blossom(729,626,8.5,'lilac',-18,.76,seed=38)))
    s.append('''<path class="cskin" stroke-width="1.45" d="M718 655 Q722 652 727 655 C731 657 736 664 738 669 C739 671 737 673 735 672 L726 665 Q728 671 732 676 Q734 680 731 681 Q729 682 725 676 L720 672 Q722 676 724 678 Q726 682 723 682 C719 681 718 676 715 675 Q712 671 711 667"/><path class="cskinline" d="M721 658 Q725 658 727 661 M716 668 Q718 669 720 672 M737 676 Q740 682 739 683"/><path d="M733 667.5 Q736 668.8 737.1 670.8" stroke="#fff5e7" fill="none" stroke-width="1.1"/></g>''')
    return ''.join(s)
