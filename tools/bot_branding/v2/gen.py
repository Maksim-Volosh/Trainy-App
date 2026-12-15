import math
A="#6cc4ff"; CH="#f6f1e8"
def wrap(body, defs="", bg="#0d0c0b", glow=A, glowpos=(512,512)):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024"><defs>
<radialGradient id="bg" cx="{glowpos[0]}" cy="{glowpos[1]}" r="620" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{glow}" stop-opacity=".30"/><stop offset=".6" stop-color="{glow}" stop-opacity=".05"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>
<filter id="gs" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>{defs}</defs>
<rect width="1024" height="1024" fill="{bg}"/><rect width="1024" height="1024" fill="url(#bg)"/>{body}</svg>'''

# 1. spiral of reps
def spiral():
    out=[]; N=44; c=24; d=64
    for i in range(1,N):
        th=math.sqrt(2*d*i/c); r=c*th; x=512+r*math.cos(th); y=512+r*math.sin(th); t=i/(N-1)
        rad=8+22*t**1.1
        if i==N-1:
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="70" fill="{A}" filter="url(#gl)"/><circle cx="{x:.0f}" cy="{y:.0f}" r="40" fill="{A}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="16" fill="#e8f6ff"/>')
        else:
            k=t**0.9
            col=f'rgb({int(70+(108-70)*k)},{int(62+(196-62)*k)},{int(56+(255-56)*k)})'
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad:.1f}" fill="{col}"/>')
    return wrap("".join(out))

# 2. split plate
def plate():
    p=f'''<g id="p"><circle cx="512" cy="512" r="372" fill="url(#pg)" stroke="#3a342e" stroke-width="6"/>
<circle cx="512" cy="512" r="300" fill="none" stroke="#2b2723" stroke-width="14"/><circle cx="512" cy="512" r="236" fill="none" stroke="#2b2723" stroke-width="6"/>
<circle cx="512" cy="512" r="72" fill="#0d0c0b" stroke="#3a342e" stroke-width="8"/></g>'''
    defs=f'''<linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34302b"/><stop offset="1" stop-color="#171513"/></linearGradient>
<clipPath id="ca"><polygon points="0,0 1024,0 0,1024"/></clipPath><clipPath id="cb"><polygon points="1024,0 1024,1024 0,1024"/></clipPath>{p}'''
    body=f'''<g transform="rotate(-45 512 512)"><rect x="-200" y="462" width="1424" height="100" fill="{A}" filter="url(#gl)"/><rect x="-200" y="494" width="1424" height="36" fill="{A}" filter="url(#gs)"/><rect x="-200" y="504" width="1424" height="16" fill="#e8f6ff"/></g>
<g transform="translate(-26,-26)"><g clip-path="url(#ca)"><use href="#p"/></g></g><g transform="translate(26,26)"><g clip-path="url(#cb)"><use href="#p"/></g></g>'''
    return wrap(body,defs)

# 3. kettlebell character
def kettle():
    defs='''<radialGradient id="kb" cx="38%" cy="30%" r="80%"><stop offset="0" stop-color="#4a443d"/><stop offset=".55" stop-color="#25221f"/><stop offset="1" stop-color="#141210"/></radialGradient>'''
    body=f'''<path d="M330 480 C270 260 340 130 512 130 C684 130 754 260 694 480" fill="none" stroke="#0d0c0b" stroke-width="118" stroke-linecap="round"/>
<path d="M330 480 C270 260 340 130 512 130 C684 130 754 260 694 480" fill="none" stroke="#3a352f" stroke-width="92" stroke-linecap="round"/>
<path d="M330 480 C270 260 340 130 512 130" fill="none" stroke="{A}" stroke-opacity=".55" stroke-width="8" stroke-linecap="round" transform="translate(-14,-8)"/>
<circle cx="512" cy="650" r="262" fill="url(#kb)" stroke="#3a342e" stroke-width="6"/>
<path d="M308 540 A262 262 0 0 1 560 392" fill="none" stroke="{A}" stroke-opacity=".6" stroke-width="10" stroke-linecap="round"/>
<g filter="url(#gs)" fill="{A}"><ellipse cx="428" cy="640" rx="36" ry="54" transform="rotate(8 428 640)"/><ellipse cx="596" cy="640" rx="36" ry="54" transform="rotate(-8 596 640)"/></g>
<ellipse cx="428" cy="640" rx="36" ry="54" transform="rotate(8 428 640)" fill="{A}"/><ellipse cx="596" cy="640" rx="36" ry="54" transform="rotate(-8 596 640)" fill="{A}"/>
<ellipse cx="436" cy="622" rx="11" ry="16" fill="#e8f6ff"/><ellipse cx="588" cy="622" rx="11" ry="16" fill="#e8f6ff"/>
<path d="M372 560 L462 590" stroke="{CH}" stroke-width="22" stroke-linecap="round"/><path d="M652 560 L562 590" stroke="{CH}" stroke-width="22" stroke-linecap="round"/>
<path d="M466 780 Q512 806 558 780" fill="none" stroke="{CH}" stroke-opacity=".7" stroke-width="14" stroke-linecap="round"/>'''
    return wrap(body,defs,glowpos=(512,620))

# 4. comet ring
def comet():
    out=[]; N=100; a0=-200; sweep=290
    for i in range(N):
        t=i/(N-1); a=math.radians(a0+sweep*t); b=math.radians(a0+sweep*(i+1.6)/(N-1))
        w=6+52*t**1.6; r=330
        x1,y1=512+r*math.cos(a),512+r*math.sin(a); x2,y2=512+r*math.cos(b),512+r*math.sin(b)
        op=.12+.88*t
        out.append(f'<path d="M{x1:.1f} {y1:.1f} A{r} {r} 0 0 1 {x2:.1f} {y2:.1f}" stroke="{A}" stroke-opacity="{op:.2f}" stroke-width="{w:.1f}" fill="none"/>')
    he=math.radians(a0+sweep); hx,hy=512+330*math.cos(he),512+330*math.sin(he)
    out.append(f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="70" fill="{A}" filter="url(#gl)"/><circle cx="{hx:.0f}" cy="{hy:.0f}" r="34" fill="#e8f6ff"/>')
    out.append(f'<g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="46"><path d="M392 560 L512 440 L632 560" stroke="{A}"/><path d="M392 690 L512 570 L632 690" stroke="{CH}" stroke-opacity=".9"/></g>')
    return wrap("".join(out))

# 5. T barbell monogram
def tbell():
    body=f'''<rect x="150" y="318" width="724" height="44" rx="22" fill="#8d857a"/>
<rect x="472" y="362" width="80" height="470" rx="0" fill="{CH}"/><rect x="472" y="318" width="80" height="44" fill="{CH}"/>
<rect x="268" y="186" width="76" height="316" rx="24" fill="{A}"/><rect x="680" y="186" width="76" height="316" rx="24" fill="{A}"/>
<rect x="206" y="236" width="52" height="216" rx="18" fill="{A}" fill-opacity=".55"/><rect x="766" y="236" width="52" height="216" rx="18" fill="{A}" fill-opacity=".55"/>
<rect x="150" y="270" width="46" height="148" rx="16" fill="{A}" fill-opacity=".28"/><rect x="828" y="270" width="46" height="148" rx="16" fill="{A}" fill-opacity=".28"/>'''
    return wrap(body, glowpos=(512,420))

# 6. plate with flame cutout
def flame():
    O="#ff8a24"
    defs=f'''<linearGradient id="f1" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ff5a14"/><stop offset=".6" stop-color="#ff9a2e"/><stop offset="1" stop-color="#ffc766"/></linearGradient>
<mask id="m"><rect width="1024" height="1024" fill="#fff"/><g transform="translate(512 770) scale(.62) translate(-512 -884)"><path d="M512 120 C566 270 764 340 764 576 C764 752 652 884 512 884 C372 884 260 752 260 576 C260 462 330 386 386 330 C392 410 432 444 466 452 C438 336 468 214 512 120 Z" fill="#000"/></g></mask>'''
    FL="M512 120 C566 270 764 340 764 576 C764 752 652 884 512 884 C372 884 260 752 260 576 C260 462 330 386 386 330 C392 410 432 444 466 452 C438 336 468 214 512 120 Z"
    body=f'''<circle cx="512" cy="512" r="400" fill="{O}" filter="url(#gl)" opacity=".5"/>
<circle cx="512" cy="512" r="380" fill="url(#f1)"/><circle cx="512" cy="512" r="330" fill="none" stroke="#0d0c0b" stroke-opacity=".3" stroke-width="8"/>
<g transform="translate(512 770) scale(.66) translate(-512 -884)"><path d="{FL}" fill="#15110e"/><g transform="translate(512 884) scale(.5) translate(-512 -884)"><path d="{FL}" fill="url(#f1)"/></g></g>'''
    return wrap(body,defs,glow=O,glowpos=(512,700))

for n,f in [("1-spiral",spiral),("2-plate",plate),("3-kettle",kettle),("4-comet",comet),("5-tbell",tbell),("6-flame",flame)]:
    open(f"{n}.svg","w").write(f())
