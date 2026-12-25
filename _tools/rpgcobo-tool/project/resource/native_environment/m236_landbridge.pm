return {
modeldata = "m236_landbridge.mdl"
bnd = [43.0, 1.5490000247955322, 13.0, 43.0, 0.014999999664723873, 13.0]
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
]
}
