return {
modeldata = "mini_arena_M892.mdl"
bnd = [31.0, 2.7769033908843994, 34.5, 45.0, 2.2769033908843994, 25.5]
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
    name = "ring_air"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ring_air.png"
    texture1 = "tex/mini_ring_air_sfn.png"
    texture2 = "tex/mini_ring_air_sfs.png"
  }
]
}
