"""The Oracle's late outfitter and the Osano-Wo smith and pilgrim inn.

Run python -B tools/field_shrine_shops.py after dress_rooms.py. Bind the
shipped room meshes directly. The aliases prevent the ordinary shop generator
from rebuilding a shared room under the name of another map. No event data,
collision, walls or old-save positions are rewritten.
"""
from copy import deepcopy
import json
from field_furniture import (ENV, Mesh, RED, BLACK, LACQUER, BRASS, BRONZE,
                             CHESTNUT, INDIGO, PALE, bar, box)
from field_surface import fine_furniture
from field_hearth import profile

DARK = (32, 49, 42)
JADE = (44, 130, 94)
MINT = (160, 210, 145)
PINE = (75, 114, 84)
FLOOR = 1.
TOP = .81
# Local lowest vertex after scaling, measured against the room floor.
BASE = {'scorp2_f_shelf_100x150x50': .0074, 'scorp2_f_box_50x50x50': .0039,
        'stone_lantern_granite': .0036}


def chest(g, paint):
    # A two-drawer till with an open slatted base. Fits one 1 x .5 m cell pair.
    for x in (-.406, .406):
        for z in (-.154, .154):
            box(g, x, 0, z, .098, .074, .095, BLACK)
            box(g, x, .074, z, .079, .673, .076, paint)
            box(g, x, .103, z, .086, .024, .081, BRONZE)
    box(g, 0, .123, 0, .914, .056, .421, CHESTNUT)
    box(g, 0, .179, .025, .776, .308, .27, BLACK)
    for i in range(-8, 9):
        box(g, .042*i, .179, -.134, .019, .301, .045, CHESTNUT)
    box(g, 0, .480, 0, .924, .042, .445, BRONZE)
    box(g, 0, .522, 0, .882, .205, .401, BLACK)
    for x in (-.210, .210):
        box(g, x, .537, -.211, .395, .174, .039, paint)
        box(g, x, .593, -.233, .144, .060, .012, BRONZE)
        bar(g, (x-.048,.62,-.243), (x+.048,.62,-.243), .007, BRASS)
        for side in (-.162, .162):
            bar(g, (x+side,.624,-.224), (x+side,.624,-.24), .009, BRASS)
    box(g, 0, .727, 0, .974, .056, .493, BLACK)
    box(g, 0, .783, 0, .964, .027, .479, CHESTNUT)
    for x in (-.433, .433):
        box(g, x, .738, -.246, .073, .024, .006, BRASS)


def jade():
    g = Mesh()
    chest(g, DARK)
    box(g, -.048, TOP, 0, .768, .038, .341, BLACK)
    box(g, -.048, .848, 0, .731, .012, .303, RED)
    for j, x in enumerate((-.31, -.16, -.01, .14)):
        # Irregular uncut pieces on red cloth. Keep the lower facets in contact.
        h = (.110, .082, .13, .097)[j]
        profile(g, "ink", x, .014, [
            (.860,0.,0.,.041,.059,DARK),
            (.887,0.,0.,.062,.083,JADE),
            (.860+h*.82,.011,-.014,.048,.061,PINE),
            (.860+h,.013,-.021,.025,.038,MINT)], 6)
    for z in (-.103, .046):
        bar(g, (.35,.842,z), (.35,.842,z+.09), .031, PALE, 10)
        bar(g, (.35,.842,z+.037), (.35,.842,z+.051), .032, RED, 10)
    return g


def ledger():
    g = Mesh()
    chest(g, LACQUER)
    box(g, -.084, TOP, 0, .533, .018, .309, RED)
    box(g, -.084, .828, 0, .513, .022, .296, PALE)
    for i in range(2):
        for j in range(6):
            x = -.278+i*.254+j*.030
            for z in (-.095, -.048, .025):
                box(g, x, .850, z, .005, .002, .022+.005*((i+j)%4), BLACK)
    bar(g, (-.084,.850,-.134),(-.084,.850,.134),.004,BRONZE)
    box(g, .307, TOP, .084, .126, .040, .118, BRONZE)
    box(g, .307, .85, .084, .097, .011, .092, BLACK)
    bar(g, (.249,.82,-.084),(.423,.82,-.136),.010,RED)
    return g


def smith():
    g = Mesh()
    chest(g, INDIGO)
    return g


def put(name, x, z, y=FLOOR, scale=1.):
    return [name, x, y, z, scale, 0.]


def files(db, read):
    result = {}
    for key, make in (('jade', jade), ('smith', smith), ('register', ledger)):
        result.update(fine_furniture('field_pilgrim_'+key, make()))

    # One palette throughout the shrine towns. Keep the Oracle's room shape
    # and replace the neighbouring clan's banners in this shop alone.
    goods = read('mini_room_m976.pm')
    if goods.count(b'banner_lion') != 4 or goods.count(b'rug_lion') != 4:
        raise ValueError('Review oracle wall hangings')
    result['field_oracle_goods.pm'] = goods.replace(b'banner_lion', b'banner_ronin').replace(b'rug_lion', b'rug_ronin')

    for mid, source, role in (('M986', 'M976', 'oracle'), ('M988', 'M978', 'smith'), ('M989', 'M979', 'pilgrim')):
        row = deepcopy(db[source])
        terrain = source.lower() + '_rs1_room'
        if row['terrain'] != terrain or not row['hideStockScenery']:
            raise ValueError('Review native room shape in '+source)
        key = 'field_'+role+'_room'
        result[key+'.pm'] = read(terrain+'.pm')
        row['terrain'] = key
        placed = []
        for old in row['placements']:
            if old[0] == 'scorp2_f_counter_100x100x50':
                if role == 'pilgrim':
                    # M989 serves both lodging and the shrine store, with
                    # separate collision cells west of each clerk.
                    placed.extend((put('field_pilgrim_register', 7., 8.25),
                                   put('field_pilgrim_jade', 10., 8.25)))
                elif role == 'smith':
                    placed.extend((put('field_pilgrim_smith', 7., 7.75),
                                   put('field_sword_rack', 7.02, 7.75, FLOOR+TOP, .78)))
                else:
                    placed.append(put('field_pilgrim_jade', 7.5, 7.75))
                continue
            if old[0] == 'scorp2_b_ronin_hiruto_courtyard_hall':
                # The donor has a 9.4%-scale house within the solid rear wall.
                continue
            if old[0] in BASE:
                old[2] = FLOOR - BASE[old[0]]
            if old[0] == 'mini_room_m976':
                old[0] = 'field_oracle_goods'
            placed.append(old)
        if sum(p[0].startswith('field_pilgrim_') for p in placed) != (2 if mid == 'M989' else 1):
            raise ValueError('Review cabinet count in '+mid)
        row['placements'] = placed
        if 'poolLights' in row:
            for light in row['poolLights']:
                if light[:3] == [3.25, 2.0, 4.75]:
                    light[1] = 1.9764
        if mid in db and db[mid] != row:
            raise ValueError('Review existing room on '+mid)
        db[mid] = row
    result['index.json'] = json.dumps(db, ensure_ascii=False, indent=2).encode()
    return result


if __name__ == '__main__':
    changes = files(json.loads((ENV / 'index.json').read_bytes()), lambda key: (ENV / key).read_bytes())
    for key, data in changes.items():
        (ENV / key).write_bytes(data)
