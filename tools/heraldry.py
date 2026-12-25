"""Bake field standards, roadside screens and tate faces using the game's SVG renderer.
Run tools/cpp/build.bat first. The three medallions share the shield UVs.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

HERE = Path(__file__).resolve().parent
TEX = HERE.parent / "_tools/rpgcobo-tool/project/resource/native_environment/tex"
PALETTE = {
    "crab": ("102c50", "95a6b5", "c34c38"),
    "crane": ("69aad3", "f9fcff", "d7e2ef"),
    "dragon": ("155538", "edc669", "86c398"),
    "lion": ("dcab32", "512d16", "fae1a0"),
    "phoenix": ("ce521d", "ffe095", "861c22"),
    "scorpion": ("be1e35", "110c14", "210e16"),
    "unicorn": ("5e3382", "faf6ed", "edc066"),
    "mantis": ("13504a", "e8d195", "7caf9a"),
    "imperial": ("324128", "f1d780", "bfab68"),
    "ronin": ("50433a", "ead9b2", "ad9566"),
    "togashi": ("313d31", "e5bf70", "95b071"),
}


def path(d, color):
    return f'<path d="{d}" fill="#{color}"/>'


def mirror(mark):
    return mark + f'<g transform="scale(-1 1)">{mark}</g>'


def wheel(mark, count):
    return "".join(f'<g transform="rotate({360*n/count})">{mark}</g>' for n in range(count))


def device(clan):
    bg, metal, trim = PALETTE[clan]
    def ink(d):
        return path(d, metal)
    def cut(d):
        return path(d, bg)
    if clan == "crab":
        # A shore crab seen from above. One broad carapace and hooked claws.
        shell = path("M-44 2 Q-34 -18 -9 -14 L0 -18 9 -14 Q34 -18 44 2 L38 4 41 10 "
                    "L33 12 Q25 35 0 36 Q-25 35 -33 12 L-41 10 -38 4 Z", trim)
        claws = ink("M38 -13 Q66 -26 59 -51 Q54 -72 18 -78 Q32 -69 35 -55 L40 -48 "
                    "Q23 -48 9 -65 Q9 -40 33 -34 Q43 -31 52 -36 Q51 -27 32 -21 Z "
                    "M48 -7 Q67 -17 66 -43 Q83 -17 69 -5 L50 2 Z")
        limbs = ink("M46 8 Q79 -9 82 0 L73 32 69 10 44 17 Z "
                    "M38 23 Q58 11 64 22 L56 54 51 29 31 33 Z "
                    "M24 38 Q46 30 44 46 L31 69 33 47 12 43 Z")
        return shell + mirror(claws + limbs + cut("M2 26 Q21 24 31 7 Q26 26 2 30 Z"))
    if clan == "crane":
        # Folded pinions and a long neck returning over the wing.
        return (ink("M-65 -35 Q-12 -26 18 27 Q-14 19 -49 -61 Q3 -45 27 12 "
                    "C31 -14 3 -53 30 -60 Q40 -64 48 -52 L72 -34 41 -43 "
                    "C18 -46 66 16 27 40 Q9 51 -9 48 L-45 63 -31 42 Q-63 26 -76 -9 Q-46 9 -15 11 Q-43 -1 -65 -35 Z")
                + cut("M-49 15 Q-16 26 10 22 L14 29 Q-23 33 -49 15 Z M31 -54 L39 -52 33 -49 Z"))
    if clan in ("dragon", "togashi"):
        cloud = ink("M-23 66 Q-69 31 -38 -2 C-21 -22 16 -17 18 -39 L5 -34 11 -48 -17 -52 "
                    "L-2 -60 -10 -77 15 -65 41 -71 32 -55 59 -48 39 -38 48 -19 29 -26 "
                    "C23 8 -37 -3 -23 43 Q-10 73 35 47 C1 85 -38 72 -28 12 Q-47 36 -23 66 Z "
                    "M-70 31 Q-80 -28 -34 -54 L-46 -31 -29 -32 -53 -9 -40 -11 Q-66 7 -70 31 Z")
        if clan == "togashi":
            return cloud + ink("M-2 34 L16 5 29 23 49 0 61 30 29 38 Z")
        return cloud + cut("M10 -58 L23 -57 18 -52 Z") + ink("M2 36 Q27 32 34 9 L41 18 63 -12 Q64 30 32 37 L36 27 Z")
    if clan == "lion":
        # Paired, flamelike locks surround the brow of a guardian.
        return mirror(ink("M3 -41 Q33 -48 48 -26 L34 -10 42 7 23 34 7 20 19 4 22 -14 5 -6 Z "
                          "M4 -49 Q24 -61 37 -54 L22 -73 Q63 -62 62 -22 Q44 -50 4 -49 Z "
                          "M51 -16 L73 -30 Q83 6 52 32 Q60 8 44 -5 Z "
                          "M49 15 Q45 46 17 52 L33 63 6 76 4 38 20 43 Z")
                + cut("M7 -29 L32 -25 21 -18 Z") + ink("M-12 0 L12 0 0 13 Z M-12 -56 L0 -79 12 -56 0 -48 Z"))
    if clan == "phoenix":
        return (mirror(ink("M9 24 Q13 -25 49 -60 L41 -31 74 -31 Q53 5 24 14 Q49 -10 54 -18 Q26 -5 18 32 Z "
                            "M22 25 Q48 12 75 -6 Q66 24 39 34 L54 15 Z M15 37 Q32 42 51 34 Q37 62 10 60 Z"))
                + ink("M0 78 Q-12 33 -6 -7 Q-1 -25 -20 -36 L-6 -39 -17 -65 1 -52 15 -76 "
                      "Q12 -51 6 -38 L23 -34 6 -28 Q1 -20 6 4 Z"))
    if clan == "scorpion":
        return (ink("M-18 -8 C-27 18 -6 45 26 33 C69 17 71 -44 22 -62 L26 -73 "
                    "C92 -57 96 31 36 58 Q-24 79 -46 19 Z M19 -66 L-5 -38 15 -40 9 -21 29 -43 Z "
                    "M-41 -2 Q-79 -13 -66 -44 L-50 -32 -42 -56 Q-28 -27 -41 -2 Z "
                    "M-24 -14 L-32 -45 Q-40 -65 -12 -74 L-16 -54 -5 -55 Z "
                    "M-51 9 L-72 4 -62 30 -59 18 -48 21 Z M-38 38 L-60 33 -44 55 Z M-14 5 L9 8 2 21 Z")
                + cut("M-12 42 L-26 58 -21 60 -6 45 Z M10 43 L8 65 14 65 16 41 Z M34 36 L47 52 52 48 39 32 Z "
                      "M50 17 L71 22 73 16 52 12 Z M52 -8 L75 -16 71 -21 51 -13 Z"))
    if clan == "unicorn":
        return (ink("M-57 25 L-26 -19 -24 -46 -13 -36 5 -78 2 -40 26 -56 22 -35 "
                    "Q60 -26 68 24 L47 5 53 40 Q28 21 25 -3 Q23 23 36 59 Q6 74 -30 49 "
                    "Q3 46 -2 6 L-40 39 -52 37 Z M-34 -24 L-62 -52 -22 -31 Z")
                + cut("M-28 3 L-10 -10 -13 0 Z M2 -25 Q27 -30 43 -6 Q24 -21 2 -18 Z"))
    if clan == "mantis":
        return mirror(ink("M4 61 L9 4 22 -24 16 -5 34 53 Z M10 -11 L39 -51 64 -23 56 14 49 -18 39 -7 43 -29 31 -22 Z "
                          "M4 -21 L3 -43 19 -49 26 -73 26 -41 Z M21 8 L47 5 62 36 41 19 32 25 Z"))
    if clan == "imperial":
        return wheel(ink("M0 -18 Q-14 -45 0 -80 Q14 -45 0 -18"), 16) + '<circle r="13" fill="#f1d780"/>'
    return (ink("M-68 35 L-10 -57 6 -29 20 -46 71 34 22 -14 8 7 -14 -18 Z "
                "M-51 42 Q-22 20 3 32 Q27 47 55 36 Q27 60 0 47 Q-28 32 -51 42 Z")
            + '<circle cx="-38" cy="-34" r="12" fill="#ead9b2"/>')


def seal(clan, x, y, radius):
    bg, ink, trim = PALETTE[clan]
    return (f'<g transform="translate({x} {y}) scale({radius/100})">'
            f'<circle r="98" fill="#{bg}" stroke="#{ink}" stroke-width="4"/>'
            f'<circle r="88" fill="none" stroke="#{trim}" stroke-width="2"/>'
            + device(clan) + '</g>')


def cloth(clan, kind):
    bg, ink, trim = PALETTE[clan]
    if clan == "crab":
        trim = ink
    w,h = {"maku":(768,256), "flag":(128,512), "banner":(512,1024)}[kind]
    def rect(x,y,width,height,color,op=1):
        return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" opacity="{op}" fill="#{color}"/>'
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    s += rect(0,0,w,h,bg)
    if kind == "maku":
        for x in (128,384,640):
            s += seal(clan,x,136,68)
        for y in (13,226):
            s += rect(0,y,w,3,trim) + rect(0,y+12,w,2,trim)
            s += ''.join(path(f"M{x} {y+8} l6 -4 6 4 -6 4 Z",trim) for x in range(2,w,16))
    else:
        for x in (w*.03125,w*.95):
            s += rect(x,0,w*.018,h,trim)
        if kind == "flag":
            s += seal(clan,64,92,50) + seal(clan,64,440,32)
            s += path("M64 165 L72 270 64 385 56 270 Z",trim)
        else:
            s += seal(clan,256,389,207)
            for y in (30,704,773,978):
                s += rect(0,y,w,8,trim) + rect(0,y+16,w,3,trim)
            for x in range(37,476,44):
                s += path(f"M{x} 853 l20 -30 20 30 -20 30 Z", trim)
                s += path(f"M{x+9} 853 l11 -16 11 16 -11 16 Z", bg)
    # Warp threads catch light along the folds. The shader supplies the relief.
    for x in range(0,w,4):
        s += rect(x,0,1,h,"100b08",.09) + rect(x+2,0,1,h,"fff2cc",.045)
    for y in range(0,h,5):
        s += rect(0,y,w,1,"21140f",.07)
    return s+"</svg>",w,h


def bake(target, road_only=False, clans=PALETTE):
    target.mkdir(parents=True, exist_ok=True)
    exe = HERE/"cpp/bin/svg_forge.exe"
    with TemporaryDirectory() as temp:
        todo = []
        surfaces = []
        for clan in clans:
            kinds = []
            if clan not in ("togashi","ronin"):
                kinds.append("maku")
                if road_only or clan == "lion":
                    kinds.append("flag")
            if not road_only and clan != "imperial":
                kinds.append("banner")
            for kind in kinds:
                if not road_only and kind == "maku" and clan == "mantis":
                    continue
                stem = ("mini_banner_" if kind == "banner" else "rb_"+kind+"_") + clan
                source = Path(temp)/(stem+".svg")
                svg,w,h = cloth(clan,kind)
                source.write_text(svg, encoding="utf8")
                todo.append(f"png|{source.as_posix()}|{(target/(stem+'.png')).as_posix()}|{w}|{h}")
                normal, gloss = [target/(stem+suffix+".png") for suffix in ("_sfn", "_sfs")]
                if normal.exists() and gloss.exists():
                    surfaces.append(f"relief\t{target/(stem+'.png')}\t{normal}\t{gloss}\t0.55\t.86\t0\t1")
        jobs = Path(temp)/"jobs.txt"
        jobs.write_text("\n".join(todo)+"\n", encoding="utf8")
        subprocess.run([exe,"jobs",jobs],check=True)
        if surfaces:
            jobs.write_text("\n".join(surfaces)+"\n", encoding="utf8")
            subprocess.run([exe.with_name("surface_forge.exe"),jobs,"2"],check=True)


if __name__ == "__main__":
    bake(TEX)
