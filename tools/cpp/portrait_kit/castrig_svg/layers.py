"""Skin chart artwork and strand tints for the native hair materials."""
from random import Random
from palette import PALETTE


def skin_art(idx):
    ink, strength, rouge, blush, stain, count, _, _ = PALETTE[idx]
    rng = Random(idx*71)
    out = [f'''<defs>
<radialGradient id="cheek">
 <stop stop-color="#{rouge}"/><stop offset="1" stop-color="#{rouge}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="smoke">
 <stop stop-color="#{ink}"/><stop offset="1" stop-color="#{ink}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="spot">
 <stop stop-color="#612615"/><stop offset=".55" stop-color="#823d27" stop-opacity=".72"/>
 <stop offset="1" stop-color="#a74b28" stop-opacity="0"/>
</radialGradient>
<radialGradient id="light">
 <stop stop-color="#ffdbb6"/><stop offset="1" stop-color="#f9c098" stop-opacity="0"/>
</radialGradient>
</defs>''']
    if idx == 132:
        # Yosai's custom chart has a small clear corridor between his tattoos.
        out.append('''<g id="clear-skin">
<ellipse cx="439" cy="318" rx="20" ry="13" fill="url(#cheek)" opacity=".07"/>
<ellipse cx="522" cy="318" rx="20" ry="13" fill="url(#cheek)" opacity=".07"/>
<ellipse cx="480" cy="424" rx="37" ry="10" fill="url(#cheek)" opacity=".13"/>
</g>''')
        return out
    for side in (0,1):
        transform = "translate(960 0) scale(-1 1)" if side else "translate(0 0)"
        out.append(f'<g id="side{side}" transform="{transform}">')
        cheek = rng.randint(358,385)
        cy, ry = (444,25) if idx==100 else (rng.randint(421,436),39)
        out.append(f'<ellipse cx="{cheek}" cy="{cy}" rx="60" ry="{ry}" fill="url(#cheek)" opacity="{blush}"/>')
        out.append(f'<ellipse cx="408" cy="334" rx="39" ry="12" fill="url(#smoke)" opacity="{strength*.61:.3f}"/>')
        out.append(f'<ellipse cx="398" cy="380" rx="23" ry="7" fill="url(#smoke)" opacity="{.07+strength*.17:.3f}"/>')
        out.append(f'<ellipse cx="403" cy="378" rx="15" ry="3.3" fill="url(#light)" opacity="{strength*.34:.3f}"/>')
        wing = int(strength*19)
        out.append(f'<path d="M436 358 C429 332 397 327 385 353 Q381 351 {381-wing} {351-wing} Q381 348 388 343 C404 326 431 332 436 358" fill="#{ink}" opacity="{strength}"/>')
        if strength>.26:
            out.append(f'<path d="M382 356 Q385 367 398 372 Q386 370 382 356" fill="#{ink}" opacity="{strength*.71:.3f}"/>')
        if idx in (106,130,139):
            out.append('<path d="M373 359 Q355 357 344 372 Q358 359 373 359 M379 376 Q361 378 351 390 Q362 380 379 376" fill="#6b3724" opacity=".25"/>')
        out.append('</g>')
    out.extend(['<g id="lip-stain">',
        f'<ellipse cx="480" cy="504" rx="49" ry="12" fill="url(#cheek)" opacity="{stain}"/>',
        f'<ellipse cx="480" cy="515" rx="44" ry="10" fill="url(#cheek)" opacity="{stain}"/>',
        f'<path d="M434 509 Q460 507 480 509 Q502 507 526 509 C504 511 456 511 434 509" fill="#471a21" opacity="{.12+stain*.53:.3f}"/>',
        f'<ellipse cx="475" cy="516" rx="18" ry="3" fill="url(#light)" opacity="{stain*.65:.3f}"/>',
        '</g>'])
    if count:
        out.append('<g id="pigment" fill="url(#spot)">')
        for i in range(count):
            x = rng.gauss(386,22)
            if i%2:
                x=960-x
            y = rng.gauss(425 if idx != 100 else 434,10)
            if idx==100 and (y<419 or 437<x<523):
                y=425+rng.random()*13
            r = rng.uniform(.57,2.3)
            out.append(f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{r:.2f}" ry="{r*rng.uniform(.62,1.22):.2f}" opacity="{rng.uniform(.18,.42):.2f}"/>')
        out.append('</g>')
    return out


def hair_art(idx, bounds):
    rng = Random(idx*149)
    tint, amount = PALETTE[idx][-2:]
    xmin,ymin,xmax,ymax=bounds
    out = [f'''<defs>
<linearGradient id="silk" x2="0" y2="1">
 <stop stop-color="#{tint}" stop-opacity="0"/>
 <stop offset=".34" stop-color="#{tint}" stop-opacity=".65"/>
 <stop offset=".68" stop-color="#{tint}"/>
 <stop offset="1" stop-color="#{tint}" stop-opacity="0"/>
</linearGradient></defs>
<g id="glaze" fill="url(#silk)" opacity="{amount*.31:.3f}">
<rect x="{xmin}" y="{ymin}" width="{xmax-xmin}" height="{ymax-ymin}"/>
</g><g id="strands" fill="url(#silk)">''']
    for _ in range(180):
        u = rng.uniform(xmin+5,xmax-5)
        v = rng.uniform(ymin,ymin+.42*(ymax-ymin))
        length = rng.uniform(.35,.95)*(ymax-v)
        width = rng.uniform(.46,3.6)
        out.append(f'<ellipse cx="{u:.2f}" cy="{v+length/2:.2f}" rx="{width:.2f}" ry="{length/2:.1f}" opacity="{amount*rng.uniform(.36,1.15):.3f}"/>')
    out.append('</g>')
    return out

