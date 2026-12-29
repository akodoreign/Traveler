# cast.py -> cast.json : {"voices": {id: description}, "map": {speaker: voice id}}. Original designed voices only.
import json,re,zlib,collections,os
os.chdir("E:/TravelerStage/scratch/voice"); C=json.load(open("speakers.json",encoding="utf8"))
V={
"censor_monk":"A stern, middle-aged keeper of the Crane archives. He rebukes Rensei quietly, relents when pressed and worries about the paper and the lamps.",
"dueling_ground_steward":"The steward of the Kakita dueling ground. Courteous and firm, with a dry joke to take the sting out of refusing entry.",
"lamplighter":"Young lamplighter in the castle town. Restrained, precise, with a quick dry wit.",
"katsuo_the_white_brother":"Young male charm painter. Light and quiet with amused confidence, relishing his own tricks.",
"ryohei_the_eldest":"A weary strategist. A father making an honest effort to spare his men, accountable for their actions.",
"south_gate_captain":"Year 400 south gate captain at Otosan Uchi. An officer of the Imperial guard with a quiet, firm command. He softens when he mentions Ushimo and points out the shuttered house.",
"ashimoshi":"The samurai caught in a silent hurricane. A low, clear voice with a catch of breath. Relief when the wind falls still, then a quiet and urgent warning for his grandson.",
"old_nun":"An elderly contemplative nun. Rough at the edges and quietly dignified. A weight behind every word when prayers fail her, a private sense of achievement when she makes it to the steps.",
"council_clerk":"Young male Council clerk. Measured, precise American speech. A hint of nerves when speaking about the evidence, quiet pride in his work and a dry sense of humor in private. Hoju sounds like HOH-joo, Rujo ROO-joh.",
"shinjo_o_shito":"A forthright Unicorn envoy and mother of six. Clear, composed and slightly dry in company. Grief shakes the edges of her voice. Pronounce Ide as ee-deh and Keiyomi as kay-oh-mee.",
"hida_veteran":"A grizzled Hida soldier finishing three decades of service. Unhurried and plain-spoken. His patience has limits but he takes genuine pleasure in a fair contest. Saves his driest jokes for the road.",
"seppun_ryozo":"A young former Imperial guardsman with an eager, clear conversational delivery. Precise about his theory of the painted eggs. Speeds up when excited and goes quieter when afraid to be wrong.",
"gochu":"A worn young father from Yotomo, a miner with a catch in his voice when asking for food. Quiet and ashamed under questioning, then direct and increasingly steady as he offers help.",
"yasuki_kanbe":"Yasuki Kanbe, Hoshi magistrate. Dry, weighty and peremptory. Keep the indignation real and the lunches utterly serious.",
"isawa_mieko":"A young Phoenix scholar. Her words are careful and close, with a small catch before a difficult admission. She grows sharper as her dark half, then lets the hurt show. The same voice softens at dawn and finds a little dry humor again.",
"village_survivor":"An older woman from the first village on the road to the capital. Careworn and quietly proud. The question comes out in a sudden rush of fear, then her words steady when someone offers to walk alongside her.",
"bayushi_courtier":"Young Bayushi mourner seated at the memorial dinner. Low, careful courtesy. A catch of unease in the second breath, privately shaken by dreams of the caravan.",
"kaiu_yutaka":"Young Crab engineer, painter and wrestler. Grounded warmth, careful emphasis, dry humor and a gentler tone for the birds. Quiet on the rare occasion that someone takes him by surprise.",
"mantis_envoy":"A Mantis diplomat and painter in his forties. Smooth, faintly weathered voice with a little dry amusement at court. Clipped and disapproving when he notices the maid listening at dinner.",
"kaiu_mami":"Veteran Crab siege engineer in her sixties, bright and wry. Lean toward the listener for a confidence, savor the irony of battles in miniature and leave a beat before the punchline.",
"doji_poet":"A Crane poet and painter in her late twenties. Polite, pointed, precise and quietly playful. Let the dry joke or a small discovery briefly break through her composure.",
"sumai_steward":"The Lion official at Shiro Akodo. Crisp and courtly with a practical, dry wit. Underplay the jokes, especially the warning to duck.",
"narrator":"An elderly Japanese man of about seventy-five telling an old story beside a hearth. Deep, warm, slightly husky voice, very calm, unhurried, infinite patience, gentle Japanese accent in clear English. Soft pauses, quiet kindness, never dramatic.",
"natsuko":"A woman in her late twenties, a front-line scout. Low, dry, slightly rough voice, gallows humour, clipped and practical, light Japanese accent.",
"rensei":"A young man of about twenty-two, a well-bred duelist. Clear, soft, polite tenor, precise diction, shy and earnest, easily flustered, light Japanese accent.",
"gendo":"A man of about thirty, an investigator. Quiet, level baritone, dry and thoughtful, exact words, little emotion shown, light Japanese accent.",
"shizue":"A woman of about twenty-five, a military strategist. Cool, firm, clear mezzo voice, controlled and proud, warmth hidden underneath, light Japanese accent.",
"haruki":"A gentle young man of about nineteen, a mystic scholar. Light, breathy, quick voice, dreamy and sincere, slightly awkward, light Japanese accent.",
"mitsue":"A woman of about twenty-six, an actress and spy. Smooth, playful, velvety voice, teasing smile in it, able to turn cold in an instant, light Japanese accent.",
"tamotsu":"A charming man of about thirty, a diplomat. Warm, friendly, flowing tenor voice, smiling, persuasive, a little tired underneath, light Japanese accent.",
"sayo":"A young woman of about twenty, a boat-born herbalist. Bright, frank, earthy voice, quick and cheeky, kind, plain country speech.",
"yosai":"A broad cheerful tattooed monk of about forty. Deep, resonant, relaxed voice, deadpan dark humour, sudden booming enthusiasm, light Japanese accent.",
"ashimita":"A lean, tense bodyguard of about twenty-five. Low, controlled, serious male voice, restrained, as if holding back a storm, light Japanese accent.",
"ryuko":"A quiet woman of about twenty-four, a bodyguard. Low, steady, plain voice, few words, solid as a wall, light Japanese accent.",
"kage":"A nobleman and warrior of about thirty-five, grieving. Deep, hoarse, weary male voice, dignified, heavy with loss, light Japanese accent.",
"sachiko":"A loud, hearty woman warrior of about thirty-five. Big, brassy, laughing voice, rough and good-natured.",
"squeak":"A small ratling creature, young and excitable. Very high, squeaky, fast, raspy little voice, nervous and eager.",
"stich":"An elderly ratling guide. High, scratchy, wheezing creature voice, slow and sly.",
"nashiko":"An unearthly noblewoman, ageless and beautiful. Silken, low, intimate female voice, exquisitely polite, cold menace underneath, slow.",
"sanae":"A dignified noblewoman of about fifty. Gentle, cultured, low female voice, wise and quietly sad, light Japanese accent.",
"norie":"An elegant spymistress of about forty. Smooth, hushed, amused female voice, every word placed with care, light Japanese accent.",
"hiruto":"A stern warlord of about fifty. Hard, commanding, gravelly male voice, sparing with words, light Japanese accent.",
"karasu":"A survivor of about thirty-five behind a porcelain mask. Flat, dry, slightly muffled deadpan male voice, faintly eerie.",
"goro":"A huge good-hearted warrior of about thirty. Deep, slow, simple, friendly male voice.",
"gonta":"A very large, patient man of about forty-five. Very deep, slow, rumbling, gentle voice.",
"hiro":"A giant undertaker of about thirty-five. Deep, soft, humble male voice, plain country speech.",
"jinnai":"A wandering lay monk of about thirty-five. Warm, wry, easygoing male voice, light Japanese accent.",
"ijako":"A pale medium of about twenty-three who hears the dead. Soft, distant, whispery female voice, slow and strange.",
"rin":"A disciplined woman soldier of about twenty-four. Boyish, firm, clear alto voice, guarded.",
"mieko":"A frail sweet young woman of about twenty. Gentle, airy, kind voice.",
"dark_mieko":"The dark twin of a sweet young woman. Same light airy voice turned cruel, low, mocking and sing-song.",
"benjiro":"A grim steppe rider of about forty. Rough, fatalistic, sardonic deep male voice.",
"fujio":"A flirtatious letter-writer of about twenty-eight. Light, theatrical, amused male voice.",
"umebaa":"A sharp-tongued old herbalist woman of about seventy. Cracked, brisk, scolding, loving voice, country speech.",
"orochi":"An immense ancient sea serpent. Extremely deep, slow, resonant, inhuman voice, calm as the deep ocean, no humour.",
"oni":"A monstrous demon. Very deep, guttural, growling, cruel voice, slow.",
"goblin":"A nasty little goblin. High, croaking, cackling, spiteful voice.",
"kami":"A gentle nature spirit. Echoing, soft, ageless, androgynous voice, slow and kind.",
"ghost_m":"The ghost of an old warrior. Hollow, whispering, slow male voice, sorrowful, breathy.",
"ghost_f":"The ghost of a young woman. Hollow, whispering, slow female voice, sorrowful, breathy.",
"boy":"A lively boy of about nine. High, clear, quick child's voice.",
"girl":"A small girl of about eight. High, sweet, curious child's voice.",
"m_young_a":"A young man of about twenty. Eager, light tenor, friendly.",
"m_young_b":"A young samurai of about twenty-three. Proud, crisp, slightly nasal male voice.",
"m_adult_a":"A man of about thirty-five. Even, courteous baritone, light Japanese accent.",
"m_adult_b":"A man of about forty. Dry, tired, slightly rough mid-pitched voice.",
"m_adult_c":"A man of about forty. Rounded, formal, resonant voice of an official, light Japanese accent.",
"m_smooth":"A sly courtier of about thirty-five. Silky, insinuating, quiet male voice, light Japanese accent.",
"hida_taneo":"A big young Crab fighter. Direct and chesty, punchy consonants, comic indignation that can break into an easy belly laugh.",
"hida_yojimbo":"The bruised Hida caravan guard at Hoshi-no-Ichi. Low, gravelly but warm. Measured directions and a tired, wry sense of humour.",
"hoshi_cart_driver":"Hoshi-no-Ichi supply cart driver. A practical young man, clear and slightly grainy, weary and a bit sharp when crowded.",
"hoshi_merchant":"The Hoshi-no-Ichi buyer waiting for eggs. Clear, light, a hopeful upward catch and expressive disappointment.",
"village_herbalist":"Hoshi-no-Ichi herbalist. Calm and quietly amused, careful with instructions, patient with bruised travellers until they leave their tea unfinished.",
"hoshi_fisherman":"Hoshi-no-Ichi dockhand. Unhurried and direct about his fee, a dry little smile even after a fall. The wind gets his full attention. Quay rhymes with sea.",
"gonbei":"Hoshi-no-Ichi egg seller. The grumbling merchant gives way to a quiet request, relief as he counts every hen aloud, and the driest possible aside about poultry.",
"m_soldier_a":"A soldier of about thirty. Blunt, loud, hoarse male voice.",
"m_soldier_b":"A veteran sergeant of about forty-five. Gravelly, weary, steady male voice.",
"m_soldier_c":"A proud warrior of about thirty-five. Fierce, ringing, aggressive male voice.",
"m_old_a":"An old man of about seventy. Thin, kindly, slightly shaky voice.",
"m_old_b":"An old nobleman or abbot of about sixty-five. Deep, slow, dignified, weathered voice, light Japanese accent.",
"m_common_a":"A working man of about forty. Cheerful, broad, plain country voice.",
"m_common_b":"A tradesman of about thirty-five. Quick, nasal, talkative voice.",
"m_monk":"A monk of about forty-five. Calm, soft, even male voice, light Japanese accent.",
"m_thug":"A bandit of about thirty-five. Harsh, sneering, rough male voice.",
"yoritomo_rui": "Young Mantis deputy. Brisk, practical and quick to take charge. Fatigue shows through in private.",
"hiruma_scout":"Young adult female Crab field scout. Lively, quick and articulate, a frank warmth in greeting and a clipped, quiet delivery on watch.",
"tamori_rain_caller":"Female Dragon shugenja from the mountain shrine. Relaxed alto, measured, each phrase carefully placed, restrained dry humor.",
"agasha_fire_shugenja":"Resolute female Dragon shugenja with a firm, lightly roughened voice. Hard attacks, deliberate pauses, a clipped warning.",
"ashigaru_archer":"Young Wall bowman. Quiet understatement and dry humor.",
"yojimbo":"Wry and world-weary. He keeps trying to salvage his pride.",
"charcoal_burner":"An older charcoal worker who puts the children first. Low, dry and direct, speaking in short breaths. She hides warmth in her grumbling.",
"old_ito":"Elderly mountain seamstress with a light, precise, gently lilting voice. A dry sense of humor and a quicker wit than her unhurried manner suggests.",
"yogo_mai":"A young Scorpion shugenja. Gentle, almost coaxing, sweetly wry, with a small smile in her voice until the duty of making a written record calls for quiet precision.",
"kaiu_takakana":"An older, weather-beaten commander. A clear firm baritone, clipped dry wit, an occasional audible breath. Lets his voice soften only when he believes no one is listening.",
"wall_guard":"The young guard on the north road. Clear, measured and direct. A slightly grainy middle register with a light lift on the destination.",
"kuni_shugenja":"A young female Crab earth shugenja. A clear, level middle register, brisk and firm, with dry amusement when challenged.",
"m_mystic":"A shugenja priest of about forty. Measured, intense, low chanting quality, light Japanese accent.",
"f_young_a":"A young woman of about twenty. Bright, friendly, light voice.",
"f_young_b":"A young samurai woman of about twenty-two. Brisk, confident, clear voice, light Japanese accent.",
"f_adult_a":"A woman of about thirty-five. Warm, sensible, medium voice.",
"f_adult_b":"A noblewoman of about thirty. Refined, cool, precise voice, light Japanese accent.",
"f_smooth":"A courtly schemer of about thirty. Low, velvety, amused female voice, light Japanese accent.",
"f_soldier":"A woman warrior of about thirty. Strong, sharp, forthright voice.",
"f_old_a":"An old village woman of about seventy. Creaky, kind, chatty voice.",
"f_old_b":"An old noblewoman or nun of about sixty-five. Quiet, dignified, clear, slightly thin voice.",
"f_mystic":"A priestess of about thirty-five. Serene, soft, slow female voice, light Japanese accent.",
"voice_iuchiban":"A disembodied evil sorcerer. Whispering, layered, dry male voice, ancient and patient, very close to the ear.",
}
own={"Gochu":"gochu","":"narrator","Hiruma Natsuko":"natsuko","Kakita Rensei":"rensei","Kitsuki Gendo":"gendo","Akodo Shizue":"shizue","Isawa Haruki":"haruki","Shosuro Mitsue":"mitsue","Ide Tamotsu":"tamotsu","Sayo":"sayo","Togashi Yosai":"yosai","Shiba Ashimita":"ashimita","Shinjo Ryuko":"ryuko","Hiruma Kage":"kage","Hida Sachiko":"sachiko","Squeak":"squeak","Nezumi Shaman":"stich","Nezumi Warrior":"squeak","Stich'Kik":"stich","Doji Nashiko":"nashiko","Nashiko":"nashiko","Asako Kuhime":"f_adult_b","Doji Miyako":"f_smooth","Ghost Maiden":"ghost_f","Chihaya the Quick":"f_young_a","Ikoma Kenmaro":"m_young_b","Matsu Oboro":"f_old_b","Ship's master":"m_common_a","Hoshi Fisherman":"m_common_b","Masked seamstress":"f_adult_a","Blue-eyed woman":"nashiko","Kansen-Hana":"dark_mieko","The Demon":"oni","Doji Sanae":"sanae","Shosuro Norie":"norie","Akodo Hiruto":"hiruto","Iuchi Karasu":"karasu","Hiruma Goro":"goro","Gonta":"gonta","Hiro":"hiro","Jinnai":"jinnai","Akodo Ijako":"ijako","Akodo Rin":"rin","Isawa Mieko":"isawa_mieko","Mieko":"isawa_mieko","Gentle Mieko":"isawa_mieko","Dark Mieko":"isawa_mieko","Child-Mieko":"isawa_mieko","Moto Benjiro":"benjiro","Ide Fujio":"fujio","Ume-baa":"umebaa","The Orochi":"orochi","The Voice":"voice_iuchiban","Other voice":"voice_iuchiban","Iron Box":"voice_iuchiban","Many":"voice_iuchiban","Goblin":"goblin","Goblin prisoner":"goblin","Note":"narrator","???":"m_smooth","Reader":"m_adult_c","Kitsuki Seigen":"m_adult_b","Iuchi Kurosho":"m_old_b","Akodo Toturi":"m_adult_c","Hida Kisada":"hiruto","Hida Yakamo":"m_soldier_c","Bayushi Shoju":"m_smooth","Hioninmaru":"voice_iuchiban","Lantern Twins":"girl","Twin boys":"boy","Kaiu Takakana":"kaiu_takakana","Isawa Hoju":"m_old_a","Seppun Ryozo":"seppun_ryozo",'"Ryozo"':"m_soldier_b","Akodo Gusai":"m_young_b","Naohida":"m_soldier_a","Shinjo Tsune":"m_adult_a"}
S=lambda t:{x.strip() for x in t.split(";")}
girl=S("Little Mitsue;Little Hana;Young Sayo;Pilgrim girl;Megu;Suzu")
boy=S("Child;Kite child;Little Tamotsu;Little Yosai;Little Naohida;Child-Haruki;Kitsune boy;Gonta's boy;Riichi;Tomo;Riku;Taro;Shun;Toru;Village youth")
oldf=S("Granny Kinu;Old woman;Village grandmother;Refugee grandmother;Suzume grandmother;Kitsune grandmother;Auntie Fumi;Kitsune Herb-woman;Sada;Ohari;Fishwife;Village Herbalist")
oldfn=S("Old nun;Madame Hagi;Shinjo Miyahana;Tomie Cho;O-Tamai;Hiroe;Kiyoe;Doji Tomeko;Hida Tomoe")
oldm=S("Old Mosuke;Old Diver;Old pilgrim;Old actor;Net-mender;Mosaku;Farmer Goemon;Pigeon-keeper;Genzo;Dosan")
oldmn=S("Abbot of Osano-Wo;Abbot Munashii;Old priest;Village elder;Snake elder;Shrine-keeper;Akodo Shogen;Kakita Masanori;Isawa Kamasari;Iuchi Daiyu;Kitsuki Yasu;Kakita Morishu;Temple gatekeeper;Kasuga Yodo;Magistrate's clerk;Archive scribe;Kakita sensei;Teacher;Doji Tadaie;Matsu Tadanobu;Akodo Goroso")
fem=S("Asako Keiki;Matsu Hanae;Seppun Satomi;Matsu Kiku;Akodo Nishi;Yoritomo Rui;Masked seamstress;Kitsuki Oharu;Shosuro Osuko;Onui;Akari;Kiyo;Sariko;Daidoji Sakura;Kitsune Hana;Miya Yachiko;Daidoji Atsuko;Isawa Kasiko;Hostess;Yori;Matsu Hisae;Oyuki;Kakita Yuko;Kitsuki Ohana;Kakita Yumi;Bayushi Kei;Soshi Nihime;Refugee Herbalist;Moshi Wind-caller;Doji Himeko;Isawa Mutsuye;Muika;Reiko;Shinjo Natsue;Iuchi Shahai;Mirumoto Umeko;Iuchi Hatsune;Yasuki Kurako;Mio the lamp keeper;Haneko;Sanami;Bayushi Kaede;Akane;Togashi Kayo;Chiyo;Tami;Soshi Sayoko;Akodo Seoko;Kitsu Yoriko;Kitsuki Momo;Akodo Mitsuko;Kakita Rumiko;Aya;Sayu;Hida Teruko;Kitsuki Michiyo;Nori;Kaiu Sumiko;O-Sode's maid;Young flautist;Isawa Chiharu;Asako Fumiko;Yasuki Chihiro;Mina;Nami;Rinka;Shinjo O-Shito;Daidoji Hisako;Agasha Kanako;Mie;Isawa Uona;Aki;Ide Keiyomi;Isawa Akiko;Hida Ren;Agasha Kusuri;Kaiu Naname;Togashi Sumi;Bayushi Shiruko;Daidoji Eriko;Suzume Rika;Doji Aoi;Shosuro Mayumi;Tomi;Sea-shrine Priestess;Soshi Shinobu;Fude;Crane Field Medic;Shosuro Shiko;Senko;Ide Xue;Matsu Chitosa;Yogo Sumie;Bayushi Kyoko;Inari priestess;Soshi Rieko;Ide Kaneko;Shosuro Tsuyu;Bayushi Karyu;Shosuro Asami;Koharu;Ochika;Yogo Tetsue;Village priestess;Yogo Meyako;Crimson Blossom maid;Maid;Bath attendant;Lady-in-waiting;Haru;Silk-isle Herbalist;Akodo Tama;Doji Siko;Fish-seller;Herb seller;Imuro;Soshi Onaka;Amulet-bearer;Ghost Maiden;Kitchen servant;Seduced Sentry")-{"Imuro","Seduced Sentry"}
ghost=S("Ghost-Guard;Broken Guard;Peasant ghost;Historian's ghost;Ancestor;Shrine-keeper's Ghost;Mine Guardian;Tortured Spirits;Hantei Kusada")-{"Hantei Kusada"}
kami=S("Garden kami;Earth Kami;Oracle of Fire;Crow-Tengu;Naga champion;Fox servant")
def h(n,o): return o[zlib.crc32(n.encode())%len(o)]
def pick(n):
    if n == "Censor-monk": return "censor_monk"
    if n == "Dueling ground steward": return "dueling_ground_steward"
    if n == "Lamplighter": return "lamplighter"
    if n == "Katsuo the White Brother": return "katsuo_the_white_brother"
    if n == "Ryohei the Eldest": return "ryohei_the_eldest"
    if n == "South gate captain": return "south_gate_captain"
    if n == "Ashimoshi": return "ashimoshi"
    if n == "Old nun": return "old_nun"
    if n == "Council Clerk": return "council_clerk"
    if n == "Shinjo O-Shito": return "shinjo_o_shito"
    if n == "Hida Veteran": return "hida_veteran"
    if n == "Gonbei": return "gonbei"
    if n == "Hoshi Fisherman": return "hoshi_fisherman"
    if n == "Village Herbalist": return "village_herbalist"
    if n == "Cart Driver": return "hoshi_cart_driver"
    if n == "Merchant": return "hoshi_merchant"
    if n in ('Hida yojimbo',): return "hida_yojimbo"
    if n in ('Hida Taneo', 'Crab bushi'): return "hida_taneo"
    if n == "Wall guard": return "wall_guard"
    if n == "Yogo Mai": return "yogo_mai"
    if n == "Old Ito": return "old_ito"
    if n == "Charcoal-burner": return "charcoal_burner"
    if n == "Yoritomo Rui": return "yoritomo_rui"
    if n == "Hiruma Scout": return "hiruma_scout"
    if n == "Tamori Rain-caller": return "tamori_rain_caller"
    if n == "Agasha Fire-Shugenja": return "agasha_fire_shugenja"
    if n == "Ashigaru Archer": return "ashigaru_archer"
    if n == "Ronin Yojimbo": return "yojimbo"
    if n == "Kuni Shugenja": return "kuni_shugenja"
    if n in own: return own[n]
    if n in girl: return "girl"
    if n in boy: return "boy"
    if n in ghost: return "ghost_f" if "Maiden" in n else "ghost_m"
    if n in kami: return "kami"
    if n.startswith("Oni no") or n in("Troll","Maho Puppet"): return "oni"
    if n in oldf: return "f_old_a"
    if n in oldfn: return "f_old_b"
    if n in oldm: return "m_old_a"
    if n in oldmn: return "m_old_b"
    fam=n.split()[0]; clan=fam in S("Hida;Hiruma;Kaiu;Kuni;Yasuki;Doji;Kakita;Daidoji;Asahina;Kitsuki;Mirumoto;Togashi;Agasha;Tamori;Akodo;Matsu;Kitsu;Ikoma;Isawa;Shiba;Asako;Bayushi;Shosuro;Soshi;Yogo;Ide;Shinjo;Iuchi;Moto;Yoritomo;Moshi;Tsuruchi;Hantei;Seppun;Miya;Otomo;Kitsune;Suzume;Kasuga;Mibu;Hoshi") and len(n.split())==2
    if n in fem:
        if fam in("Bayushi","Shosuro","Soshi") or n in("Miya Yachiko","Doji Siko"): return "f_smooth"
        if fam in("Hida","Matsu","Daidoji","Shinjo","Yoritomo","Mirumoto","Kaiu") : return "f_soldier"
        if fam in("Isawa","Kitsu","Asako","Moshi","Iuchi","Agasha","Kuni") or "priest" in n.lower(): return "f_mystic"
        return h(n,["f_young_b","f_adult_b"]) if clan else h(n,["f_young_a","f_adult_a"])
    l=n.lower()
    if re.search(r"bandit|thug|cultist|bloodspeaker|enforcer|deserter|mob|drunk",l): return "m_thug"
    if re.search(r"monk|abbot|novice|pilgrim|kito|acolyte",l) or fam=="Togashi": return "m_monk"
    if re.search(r"priest|shugenja|tamori|rain-caller|asahina|witch|lorekeeper",l) or fam in("Isawa","Iuchi","Kitsu","Kuni","Agasha","Tamori","Yogo"): return "m_mystic"
    if re.search(r"guard|sergeant|soldier|bushi|archer|sentry|ashigaru|veteran|scout|captain|marine|yojimbo|general|commander|berserker|spearman|outrider|ronin|sapper|hunter|jade|duel|champion|warrior",l): return h(n,["m_soldier_a","m_soldier_b","m_soldier_c"])
    if fam in("Bayushi","Shosuro","Soshi"): return "m_smooth"
    if re.search(r"courtier|envoy|herald|clerk|magistrate|inspector|governor|official|commander|harbour ?master|scribe|bard|poet|karo",l): return "m_adult_c"
    if fam in("Hida","Hiruma","Matsu","Moto","Kaiu","Yoritomo","Daidoji"): return h(n,["m_soldier_a","m_soldier_b","m_soldier_c"])
    if clan: return h(n,["m_young_b","m_adult_a","m_adult_b","m_adult_c"])
    return h(n,["m_common_a","m_common_b","m_young_a","m_adult_b"])
M={n:pick(n) for n in C}
M.update({"Yasuki Kanbe":"yasuki_kanbe","Village Survivor":"village_survivor","Bayushi courtier":"bayushi_courtier","Kaiu Yutaka":"kaiu_yutaka","Mantis envoy":"mantis_envoy","Kaiu Mami":"kaiu_mami","Doji Poet":"doji_poet","Doji poet":"doji_poet","Sumai steward":"sumai_steward","Ikoma Kenmaro":"m_young_b","Matsu Oboro":"f_old_b","Chihaya the Quick":"f_young_a"})
json.dump({"voices":V,"map":M},open("cast.json","w",encoding="utf8"),ensure_ascii=False,indent=1)
b=collections.defaultdict(list)
for n in sorted(C,key=lambda k:-C[k]): b[M[n]].append(n)
print(len(V),"voices;",[v for v in V if v not in b],"unused")
for v in V:
    if v in b and (len(b[v])>2): print(v,sum(C[n] for n in b[v]),":",", ".join(b[v])[:420])
