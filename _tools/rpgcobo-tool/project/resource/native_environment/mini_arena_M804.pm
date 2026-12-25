return {
modeldata = "mini_arena_M804.mdl"
bnd = [32.0, 1.9484829902648926, 34.5, 46.0, 1.4484829902648926, 25.5]
material = [
  {
    name = "ar_clay"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_clay.png"
    texture1 = "tex/sf_plaster2_n.png"
    texture2 = "tex/sf_plaster2_s.png"
  }
  {
    name = "track"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_track.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
  {
    name = "ar_sand"
    tec = "leaf.earth"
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
]
}
