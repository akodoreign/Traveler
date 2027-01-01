"""Mitsue's separate garnet eye and fine liner proof."""
from pathlib import Path
from types import SimpleNamespace
import random
import json
import studio as s
import daylight
from palette import PALETTE


def art(pid,eye,pupil,tint,gleam):
    rng=random.Random(9230+eye)
    elements=['''<defs>
<radialGradient id="stone">
<stop offset=".38" stop-color="#09060c"/><stop offset=".49" stop-color="#220914"/>
<stop offset=".72" stop-color="#6f0b19"/><stop offset=".84" stop-color="#46101f"/>
<stop offset=".9" stop-color="#160e13"/><stop offset=".96" stop-color="#221116" stop-opacity=".74"/>
<stop offset="1" stop-color="#34151f" stop-opacity="0"/>
</radialGradient>
<radialGradient id="fire">
<stop stop-color="#f3181b"/><stop offset=".42" stop-color="#c00513"/>
<stop offset=".83" stop-color="#a1000b" stop-opacity=".36"/><stop offset="1" stop-color="#6a0011" stop-opacity="0"/>
</radialGradient>
<linearGradient id="overhang" x2="0" y2="1">
<stop stop-color="#06040a"/><stop offset=".51" stop-color="#0c050b" stop-opacity=".91"/>
<stop offset=".69" stop-color="#150717" stop-opacity=".52"/><stop offset=".9" stop-color="#1d070a" stop-opacity="0"/>
</linearGradient>
<radialGradient id="light">
<stop stop-color="#fffbee"/><stop offset=".46" stop-color="#fff6e6" stop-opacity=".91"/>
<stop offset="1" stop-color="#fff5ff" stop-opacity="0"/>
</radialGradient>
<clipPath id="inner"><circle r="87"/></clipPath>
</defs>
<g transform="translate(128,128)">
<circle r="108" fill="url(#stone)"/>
<g clip-path="url(#inner)">
<ellipse cx="-9" cy="63" rx="93" ry="46" fill="url(#fire)"/>
<path d="M-75 26 Q-11 90 76 20 C60 69 22 81 -7 81 Q-60 72 -75 26" fill="#bd0014" opacity=".36"/>
<g id="fibers">''']
    for _ in range(510):
        a=rng.uniform(-95,95)
        b=rng.uniform(38,76)
        end=rng.uniform(b+3,94)
        w=rng.uniform(.4,2.75)
        k=rng.uniform(-6,6)
        c=rng.choice(['ff5a44','f1262b','100814','21000a','33000f'])
        elements.append(f'<path d="M0 {b:.2f} Q{k-w:.2f} 63 0 {end:.2f}Q{k+w:.2f} 63 0 {b:.2f}" transform="rotate({a:.2f})" fill="#{c}" opacity="{rng.uniform(.05,.43):.2f}"/>')
    elements.append('''</g></g>
<circle r="100" fill="url(#overhang)"/>
<circle r="44" fill="#08060a"/>
<path d="M-63 -23 Q-9 -50 65 -26 L61 -18 Q-8 -35 -63 -18Z" fill="#efd9cf" opacity=".18"/>
<g id="reflected-lashes" fill="url(#light)">''')
    for x,y,rx,ry in [(-52,-25,4,3),(-32,-31,3,4),(-13,-33,6,5),(-1,-32,5,3),(9,-33,4,4),
                       (24,-30,8,6),(37,-28,5,4),(54,-24,4,8),(58,-14,3,6),(49,52,2,3),(-16,71,3,2)]:
        elements.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>')
    elements.append('''</g><path d="M-27 75 Q0 84 20 76 Q-7 87 -27 75" fill="#ff7661" opacity=".34"/></g>''')
    return s.svg('Shosuro Mitsue • garnet '+str(eye),(256,256),elements)


if __name__=='__main__':
    args=SimpleNamespace(out=s.REVIEW/'garnet',native=s.REVIEW.parent/'heads',
        rig=Path('E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastRig'),author=True,pupil=44)
    daylight.iris=art
    daylight.render(args,'P105',s.REVIEW)
    d,raw,get,*_=s.load_rig(args.rig,'P105')
    PALETTE[105]=("270f1c",.46,"951d3c",.17,.43,0,"7387ac",.24)
    base,design,notes=s.skin(d,raw,get,105)
    path=args.out/'sheets/P105_skin.svg'
    path.write_bytes(design.encode())
    output,box=s.paint(base,design)
    filename='trav_mitsue_modelled_portrait_face_skin_srgb.png'
    target=args.out/'resource/native_human/tex'/filename
    output.save(target,compress_level=3)
    record=args.out/'P105.json'
    meta=json.loads(record.read_bytes())
    meta['skin']=dict(filename=filename,source=s.sha(base.tobytes()),svg=s.sha(path.read_bytes()),result=s.sha(target.read_bytes()))
    record.write_text(json.dumps(meta,indent=2))
