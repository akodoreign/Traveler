"""Battle chatter and celebration lines: spoken only, never shown (user 2026-12-21: "no speach bubble, just have it in the
chatter that you will be adding with naration"; "you can add chatter during combat as well. so long as its just
occasionally, like remarks of encouragment or even desperation (shiba's person hes gaurding falls to damage)").

LINES[speaker] = [(when, emotion, line)]. when: start, low (badly hurt), foe (a foe falls), crit, healed, last (the last
one standing), ally (a friend is badly hurt), down (a friend falls), down:<Name> / low:<Name> (that friend in particular).
The celebration lines come from docs/CELEBRATION_LINES.md. Writes plugin/rokugan/RokuganChatterData.sk and, for the
recorder, the list of lines.

python -E tools/chatter_lines.py [recorder_list.json]"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "plugin", "rokugan", "RokuganChatterData.sk")
LINES = {
    "Hiruma Natsuko": [
        ("start", "determined", "I saw them first. Just so we're clear."), ("start", "neutral", "Quiet feet. Loud spears."),
        ("low", "hurt", "I'm fine. It's mostly someone else's blood."), ("low", "hurt", "That one... I didn't scout."),
        ("foe", "happy", "And stay down."), ("foe", "neutral", "One less for the Wall."),
        ("crit", "happy", "Ha! Did you see that? Please say you saw that."), ("healed", "happy", "Oh, that's better. Thank you."),
        ("ally", "worried", "Get behind me! Now!"), ("down", "angry", "No! Get away from them!"),
        ("last", "determined", "Thirty years on the Wall. My father never once ran. Come on, then."),
        ("down:Haruki", "worried", "Haruki's down! Somebody count to five for him!")],
    "Kakita Rensei": [
        ("start", "neutral", "Shall we? I'd like to keep my sleeves clean."), ("start", "determined", "One breath. One cut."),
        ("low", "hurt", "An excellent strike. I dislike it."), ("low", "hurt", "This was... a new kimono."),
        ("foe", "neutral", "My condolences to your teacher."), ("foe", "happy", "Beautifully lost."),
        ("crit", "determined", "There. That was the one."), ("healed", "neutral", "I am in your debt. I will write a poem about it."),
        ("ally", "worried", "Hold on. I am coming."), ("down", "angry", "You will answer for that. To me."),
        ("last", "determined", "Alone, then. A duel is only ever alone.")],
    "Kitsuki Gendo": [
        ("start", "determined", "Everyone note the time. This will matter later."), ("start", "neutral", "Hm. Motive, opportunity, and very large teeth."),
        ("low", "hurt", "Observation: that hurt considerably."), ("low", "worried", "My spectacles! No. On my face. Good."),
        ("foe", "happy", "Case closed."), ("foe", "neutral", "The defendant rests."),
        ("crit", "surprised", "Oh! I should like to be able to repeat that."), ("healed", "happy", "Remarkable. I can feel my ribs agreeing."),
        ("ally", "worried", "You're bleeding. That's evidence, please keep it inside."), ("down", "worried", "No, no, no. That is not in my notes."),
        ("last", "determined", "The evidence suggests I should run. I object.")],
    "Akodo Shizue": [
        ("start", "determined", "Hold the line. Then we'll choose a better one."), ("start", "neutral", "I have read about this. It went badly for them."),
        ("low", "hurt", "A setback. Not a defeat."), ("low", "hurt", "I've had worse from staircases."),
        ("foe", "neutral", "Their centre is broken. Press on."), ("foe", "happy", "Page nine, exactly as written."),
        ("crit", "happy", "There was the opening!"), ("healed", "happy", "Good. Back into formation."),
        ("ally", "determined", "Close up around them! Don't leave a gap!"), ("down", "angry", "Fall back to me! No one is left behind!"),
        ("last", "determined", "Akodo-sama said there is no defeat in a Lion's heart. Let us see.")],
    "Isawa Haruki": [
        ("start", "worried", "One, two, three, four... oh dear, there are more of them."), ("start", "happy", "Good morning, kami! We need a small favour."),
        ("low", "hurt", "Ow. Ow! Is my sleeve on fire? Is it meant to be?"), ("low", "worried", "Ashimita? Ashimita, I'd like you to be in front now."),
        ("foe", "surprised", "Oh! It worked! Was that me?"), ("foe", "sad", "Sorry! So sorry! Rest well!"),
        ("crit", "surprised", "Too much! Too much fire!"), ("healed", "happy", "Oh, it tickles. Thank you."),
        ("ally", "worried", "Wait, wait, I know a prayer for this one!"), ("down", "worried", "Please get up. Please, please get up."),
        ("last", "determined", "All right. All five of you, please. Just this once."),
        ("down:Ashimita", "sad", "Ashimita! No! You're supposed to be the one who stands up!"),
        ("low:Ashimita", "worried", "You don't have to stand in front of everything!")],
    "Shosuro Mitsue": [
        ("start", "happy", "Places, everyone. Curtain!"), ("start", "neutral", "A tough crowd. I do love a tough crowd."),
        ("low", "hurt", "That was not in the script."), ("low", "hurt", "Ha. You should see my understudy."),
        ("foe", "happy", "Exit, stage left."), ("foe", "neutral", "No encore for you."),
        ("crit", "happy", "Oh, that got a gasp!"), ("healed", "happy", "Darling, you've saved the second act."),
        ("ally", "worried", "Not the face! Anyone's face!"), ("down", "angry", "That scene is mine to end. Not yours."),
        ("last", "determined", "A monologue, then. I've waited years for a monologue.")],
    "Ide Tamotsu": [
        ("start", "worried", "Friends! Can't we discuss this over tea?"), ("start", "happy", "I brought enough rice balls for everyone! No? All right."),
        ("low", "hurt", "Oof. I felt that in last year's dinner."), ("low", "worried", "I take it back. I don't like everybody."),
        ("foe", "sad", "He might have been a very good customer."), ("foe", "happy", "There! Now we can all sit down."),
        ("crit", "surprised", "Goodness! I am so sorry!"), ("healed", "happy", "Ah! Like the first soup of winter."),
        ("ally", "worried", "Stay with me, my friend. Tell me about your mother."), ("down", "sad", "No... no, we had supper planned."),
        ("last", "determined", "My friends are lying down. So now you will deal with me."),
        ("down:Ryuko", "sad", "Ryuko! RYUKO! Oh, please, not you."), ("low:Ryuko", "worried", "Ryuko, that's enough, come back to me!")],
    "Sayo": [
        ("start", "neutral", "Nobody bleed on the good herbs."), ("start", "worried", "All right, who's going to need stitches today?"),
        ("low", "hurt", "Physician... patch thyself. Ow."), ("low", "hurt", "I've been kicked by better mules."),
        ("foe", "neutral", "I could have treated that. If he'd asked nicely."), ("foe", "happy", "Off you go. Down the river."),
        ("crit", "surprised", "Huh. That's a nerve, that is."), ("healed", "happy", "Heh. So that's what it feels like."),
        ("ally", "determined", "You! Sit down before you fall down!"), ("down", "worried", "Don't you dare. I'm not finished with you."),
        ("last", "determined", "Just me? Well. I've sat with worse odds than this, and longer nights.")],
    "Shiba Ashimita": [
        ("start", "determined", "Behind me, Isawa-sama."), ("start", "neutral", "Two paces back, please. As we practised."),
        ("low", "hurt", "I can still stand. That is all I need."), ("foe", "neutral", "It will not trouble you again."),
        ("ally", "determined", "My shield is yours."), ("last", "determined", "A Shiba does not step aside."),
        ("low:Haruki", "worried", "Isawa-sama! Stay behind me!"), ("low:Haruki", "angry", "Strike at me! At ME!"),
        ("down:Haruki", "angry", "HARUKI! No... no! I was right HERE!"), ("down:Haruki", "sad", "I had one duty. One!"),
        ("down:Haruki", "angry", "You will not touch him again. You will not touch anything again!"),
        ("healed", "neutral", "Save it for him, please.")],
    "Shinjo Ryuko": [
        ("start", "determined", "Stay in the saddle, Ide-san. Figuratively."), ("start", "happy", "Finally! I was getting stiff."),
        ("low", "hurt", "I've fallen off faster things than you."), ("foe", "happy", "Ridden down!"),
        ("ally", "worried", "I've got you. Lean on me."), ("last", "determined", "The herd's behind me. So nobody gets past."),
        ("low:Tamotsu", "worried", "Tamotsu, get DOWN! You're the size of a cart!"),
        ("down:Tamotsu", "angry", "Tamotsu! TAMOTSU! Who did that? WHO DID THAT?"), ("down:Tamotsu", "sad", "Get up, you ridiculous man. Get up."),
        ("healed", "happy", "Good as new. Better, even.")],
    "Togashi Yosai": [
        ("start", "happy", "Oh good, visitors!"), ("start", "neutral", "I should warn you, I've had only one breakfast."),
        ("low", "hurt", "Interesting! I am leaking."), ("foe", "neutral", "He has become one with the floor."),
        ("foe", "happy", "Next! Is there a list?"), ("crit", "surprised", "I was aiming at a fly."),
        ("ally", "worried", "Breathe in. Now out. Now duck."), ("down", "sad", "Ah. No. I hadn't finished telling them about the bench."),
        ("last", "determined", "Now it is quiet. Now you may see the dragon."), ("healed", "happy", "Mm! Tastes of plums.")],
    "Hida Sachiko": [
        ("start", "happy", "HA! They brought friends!"), ("start", "determined", "Who wants to be tall? Too late!"),
        ("low", "hurt", "That almost woke me up!"), ("foe", "happy", "Next!"), ("crit", "happy", "BIGGER WINS!"),
        ("ally", "determined", "Oi! Pick on somebody my size!"), ("down", "angry", "You're going to need a smaller coffin!"),
        ("last", "determined", "Good. More for me."), ("healed", "happy", "Is there sake in this? There should be sake in this.")],
}


def celebrations():
    """{speaker: [(actor key, variants or None, ms, emotion, line)]}"""
    out, key, name = {}, None, None
    for l in open(os.path.join(HERE, "..", "docs", "CELEBRATION_LINES.md"), encoding="utf-8"):
        h = re.match(r"## (.+?) \(`(\w+)`\): (.*)", l)
        if h:
            name, key = h.group(1), h.group(2)
            continue
        c = [x.strip() for x in l.split("|")[1:-1]]
        if key and len(c) == 5 and c[1].startswith('"'):
            v = c[3].split(":")[0].strip()
            out.setdefault(name, []).append((key, None if v == "any" else v, int(c[4]), c[2], c[1].strip('"')))
    return out


MOOD = (("whisper", "neutral"), ("hush", "neutral"), ("strain", "hurt"), ("gasp", "hurt"), ("wheez", "hurt"), ("puzzl", "surprised"),
        ("sudden", "happy"), ("surpris", "surprised"), ("caught", "surprised"), ("fluster", "worried"), ("anxious", "worried"),
        ("regret", "sad"), ("wistful", "sad"), ("threat", "angry"), ("warn", "angry"), ("crisp", "determined"), ("solemn", "determined"),
        ("roar", "happy"), ("happ", "happy"), ("cheer", "happy"), ("jolly", "happy"), ("glee", "happy"), ("delight", "happy"), ("proud", "happy"),
        ("pomp", "determined"), ("giggl", "happy"), ("play", "happy"), ("eager", "happy"), ("warm", "happy"), ("smug", "happy"),
        ("boom", "happy"), ("expans", "happy"), ("grand", "determined"), ("grin", "happy"))


def mood(t):
    return next((m for k, m in MOOD if k in t), "neutral")


def main():
    cel = celebrations()
    q = lambda s: json.dumps(s, ensure_ascii=False)
    o = ["//\tGenerated by tools/chatter_lines.py from its LINES and docs/CELEBRATION_LINES.md. Spoken only, never shown.",
         "::Rokugan.CHATTER <- {"]
    for n, ls in LINES.items():
        w = {}
        for when, _, t in ls:
            w.setdefault(when, []).append(t)
        o.append("\t[%s] = { %s }," % (q(n), ", ".join("[%s] = [%s]" % (q(k), ", ".join(map(q, v))) for k, v in w.items())))
    o += ["};", "::Rokugan.CHEERS <- {"]
    for n, ls in cel.items():
        o.append("\t[%s] = { name = %s, lines = [%s] }," % (q(ls[0][0]), q(n), ", ".join(
            "[%s, %d, %s]" % (q(v) if v else "null", ms, q(t)) for _, v, ms, _, t in ls)))
    o.append("};")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o) + "\n")
    rows = [dict(map="battle", ev=when, name=n, emo=e, text=t) for n, ls in LINES.items() for when, e, t in ls]
    rows += [dict(map="victory", ev=str(v), name=n, emo=mood(e), text=t) for n, ls in cel.items() for _, v, _, e, t in ls]
    print(len(rows), "lines")
    if len(sys.argv) > 1:
        json.dump(rows, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
