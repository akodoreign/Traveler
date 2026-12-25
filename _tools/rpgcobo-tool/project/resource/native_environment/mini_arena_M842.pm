return {
modeldata = "mini_arena_M842.mdl"
bnd = [32.0, 0.5958303213119507, 42.5, 62.0, 0.3041696548461914, 33.5]
material = [
  {
    name = "ar_sand"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_sand.png"
    texture1 = "tex/sf_sand1_n.png"
    texture2 = "tex/sf_sand1_s.png"
  }
  {
    name = "ar_wet"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_wet.png"
    texture1 = "tex/mini_ar_wet_sfn.png"
    texture2 = "tex/mini_ar_wet_sfs.png"
  }
  {
    name = "ar_meadow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_meadow.png"
    texture1 = "tex/sf_grass0_n.png"
    texture2 = "tex/sf_grass0_s.png"
  }
]
}
