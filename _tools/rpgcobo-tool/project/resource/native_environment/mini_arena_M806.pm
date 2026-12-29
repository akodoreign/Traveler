return {
modeldata = "mini_arena_M806.mdl"
bnd = [32.0, 1.6155686378479004, 34.5, 46.0, 1.1155686378479004, 25.5]
material = [
  {
    name = "ar_taint"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_taint.png"
    texture1 = "tex/mini_ar_taint_sfn.png"
    texture2 = "tex/mini_ar_taint_sfs.png"
  }
  {
    name = "ar_moss"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_moss.png"
    texture1 = "tex/sf_moss0_n.png"
    texture2 = "tex/sf_moss0_s.png"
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
]
}
