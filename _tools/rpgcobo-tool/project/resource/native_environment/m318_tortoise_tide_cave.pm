return {
modeldata = "m318_tortoise_tide_cave.mdl"
bnd = [33.192501068115234, 3.6916699409484863, 16.75, 33.192501068115234, 2.9248523712158203, 16.75]
material = [
  {
    name = "m318_sediment_atlas"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m318_sediment_atlas.png"
    texture1 = "tex/m318_sediment_atlas_sfn.png"
    texture2 = "tex/m318_sediment_atlas_sfs.png"
  }
  {
    name = "m318_rounded_ridge"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9200
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/m318_rounded_ridge.png"
    texture1 = "tex/m318_rounded_ridge_n.png"
    texture2 = null
  }
  {
    name = "tortoise_cave_slate"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tortoise_cave_slate.png"
    texture1 = "tex/sf_rock4_n.png"
    texture2 = "tex/sf_rock4_s.png"
  }
  {
    name = "tortoise_cave_recess"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tortoise_cave_recess.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
]
}
