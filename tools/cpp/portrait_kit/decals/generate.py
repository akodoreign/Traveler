"""Author named transparent layers in the same UV chart as Visage::uv."""
from pathlib import Path
from math import asin, sin, pi
from random import Random
from xml.sax.saxutils import escape

# eye centre, half opening, eye row, mouth row, half width, warmth, pigment, age
TRAVELERS = {
    "natsuko": (159,76,585,925,110,"#bc5947",75,0.25),
    "rensei": (143,76,592,901,110,"#ba6d5f",8,0.22),
    "gendo": (141,76,589,909,111,"#b66843",2,0.44),
    "shizue": (144,77,592,898,117,"#d95a72",0,0.12),
    "haruki": (144,78,586,903,108,"#ba6352",12,0.16),
    "mitsue": (152,90,607,905,132,"#b85857",0,0.13),
    "tamotsu": (141,72,587,899,119,"#9f4537",23,0.88),
    "sayo": (148,74,604,893,114,"#cb6750",98,0.18),
}

def uvx(x):
    return 1024 + 2048*.153*asin(x/378)

def generate(key, params):
    cx, hw, eye, lip, mw, tint, freckles, age = params
    rng = Random("Rokugan face 1/" + key)
    r = rng.uniform
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096" viewBox="0 0 2048 2048">',
             f'<title>{escape(key)} • skin detail</title>', '<defs>']
    add = lines.append
    for name, color in (('flush',tint),('umber','#552c23'),('pearl','#ffdab6'),('rose','#ac4846')):
        add(f'<radialGradient id="{name}"><stop stop-color="{color}"/><stop offset=".52" stop-color="{color}" stop-opacity=".48"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    add('</defs>')
    def spot(x,y,w,h,ink,amount):
        add(f'<ellipse cx="{uvx(x):.2f}" cy="{y:.2f}" rx="{w:.2f}" ry="{h:.2f}" fill="url(#{ink})" opacity="{amount:.3f}"/>')
    def line(points,width,ink,amount):
        data=" ".join(f"{op}{uvx(x):.2f} {y:.2f}" for op,(x,y) in zip("MC  ",points))
        add(f'<path d="{data}" stroke="{ink}" fill="none" stroke-linecap="round" opacity="{amount:.3f}" stroke-width="{width:.2f}"/>')
    for side in (-1,1):
        add(f'<g id="malar-{("right" if side<0 else "left")}">')
        spot(side*(cx+65),eye+122,98,69,'flush',.12 if key=='shizue' else .07)
        spot(side*(cx+53),eye+86,58,23,'pearl',.073)
        for _ in range(12):
            x,y=side*r(148,251),eye+r(90,145)
            spot(x,y,r(3,13),r(3,9),'rose',r(.02,.073))
        add('</g>')
        add(f'<g id="eye-{("right" if side<0 else "left")}">')
        # Only skin beyond the eyelid rim. The iris and tear film have their own islands.
        a=side*(cx+hw+8)
        for j in range(3):
            y=eye+4+j*7
            path=[(a,y),(a+side*14,y+2),(a+side*28,y+3*j),(a+side*r(30,50),y+j*9)]
            line(path,1.6+j*.45,'#653632',.033+age*.17)
            line([(x,y+2) for x,y in path],1.2,'#f7c59b',age*.09)
        line([(side*(cx-54),eye+41),(side*cx,eye+61),(side*(cx+53),eye+44),(side*(cx+67),eye+25)],2.7,'#853e38',.065+.065*age)
        if key=='mitsue':
            line([(a-side*18,eye-8),(a,eye-9),(a+side*12,eye-19),(a+side*24,eye-31)],3.3,'#702524',.49)
        add('</g>')
    add('<g id="sun-pigment">')
    for i in range(freckles):
        x=r(-230,230)
        y=eye+107+26*sin(x/64)+r(-38,35)
        w=r(1.3,4.4)
        spot(x,y,w,w*r(.68,1.24),'umber',r(.17,.44))
    add('</g><g id="lip-grain">')
    for i in range(25):
        x=mw*(i-12)/15+r(-2,2)
        y=lip+10+3*sin(i)
        length=r(6,19)*(1-.56*abs(x)/mw)
        line([(x,y),(x-1,y+4),(x+1,y+length*.7),(x+r(-3,3),y+length)],r(.75,1.5),'#66252a',r(.10,.26))
        if i%3==0:
            spot(x+2,y+5,1.7,4.2,'pearl',.21)
    add('</g><g id="expression">')
    if age>.35:
        for i in range(3):
            y=eye-134-24*i
            for j in (-1,1):
                line([(0,y),(j*45,y-9),(j*102,y+9),(j*145,y-6)],2,'#66352c',age*.115)
    for i in range(110):
        x=r(-250,250)
        y=r(eye-186,eye-124) if i%3==0 else r(eye+90,eye+218)
        spot(x,y,r(.75,1.75),r(.8,1.8),'umber' if i%4 else 'pearl',r(.07,.21))
    # Existing signature moles, scars and tattoos stay in the base bake.
    add('</g></svg>')
    return '\n'.join(lines)+'\n'

if __name__=="__main__":
    dest=Path(__file__).resolve().parent/'sheets'
    dest.mkdir(exist_ok=True)
    for name,params in TRAVELERS.items():
        (dest/f"trav_{name}.svg").write_text(generate(name,params),encoding="utf8",newline="\n")


    # Preserve the landmark calibration for every additional native face.
    import json
    for key,record in json.loads((dest.parent/'atlas.json').read_bytes()).items():
        if 'params' in record:
            (dest/(key+'.svg')).write_text(generate(key,record['params']),encoding='utf8',newline='\n')
