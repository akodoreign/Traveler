return {
modeldata = "mini_arena_M861.mdl"
bnd = [32.0, 1.6320240497589111, 34.5, 46.0, 1.1320240497589111, 25.5]
material = [
  {
    name = "ar_autumn"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_autumn.png"
    texture1 = "tex/mini_ar_autumn_sfn.png"
    texture2 = "tex/mini_ar_autumn_sfs.png"
  }
  {
    name = "ar_leaves"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_ar_leaves.png"
    texture1 = null
    texture2 = null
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
