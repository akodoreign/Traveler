return {
modeldata = "mini_arena_M855.mdl"
bnd = [32.0, 2.0222058296203613, 34.5, 46.0, 1.5222058296203613, 25.5]
material = [
  {
    name = "snow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_snow.png"
    texture1 = "tex/sf_snow0_n.png"
    texture2 = "tex/sf_snow0_s.png"
  }
  {
    name = "ar_court"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_court.png"
    texture1 = "tex/mini_ar_court_sfn.png"
    texture2 = "tex/mini_ar_court_sfs.png"
  }
]
}
