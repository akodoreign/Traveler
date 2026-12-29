return {
modeldata = "mini_arena_M865.mdl"
bnd = [32.0, 1.3059234619140625, 34.5, 46.0, 0.9830079078674316, 25.5]
material = [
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
  {
    name = "ar_storm"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_storm.png"
    texture1 = "tex/mini_ar_storm_sfn.png"
    texture2 = "tex/mini_ar_storm_sfs.png"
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
