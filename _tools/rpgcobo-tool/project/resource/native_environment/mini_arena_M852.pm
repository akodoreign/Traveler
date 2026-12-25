return {
modeldata = "mini_arena_M852.mdl"
bnd = [31.0, 0.5866687893867493, 24.825515747070312, 45.0, 0.25513356924057007, 15.825515747070312]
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
]
}
