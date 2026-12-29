return {
modeldata = "m212_landbridge.mdl"
bnd = [43.0000, 1.2271, 13.0000, 43.0200, 1.1631, 13.0200]
material = [
  {
    name = "tidal_sand"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/sand.png"
    texture1 = "tex/sf_sand1_n.png"
    texture2 = "tex/sf_sand1_s.png"
  }
  {
    name = "tidal_wet"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tidal_wet.png"
    texture1 = "tex/tidal_wet_sfn.png"
    texture2 = "tex/tidal_wet_sfs.png"
  }
  {
    name = "cliff"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/cliff.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
  {
    name = "tidal_details"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.82
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = null
    texture1 = null
    texture2 = null
  }
]
}
