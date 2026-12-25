return {
modeldata = "crab_ch1_shore_bedding.mdl"
bnd = [48.0, 1.1965000629425049, 7.204947471618652, 48.0, 0.32450002431869507, 2.039038896560669]
material = [
  {
    name = "dry"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crab_ch1_bedding_dry.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
  {
    name = "wet"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crab_ch1_bedding_wet.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
  {
    name = "pool"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crab_ch1_bedding_pool.png"
    texture1 = "tex/sf_earth2_n.png"
    texture2 = "tex/sf_earth2_s.png"
  }
]
}
