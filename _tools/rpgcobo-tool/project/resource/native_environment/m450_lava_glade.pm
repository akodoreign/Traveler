return {
modeldata = "m450_fitted_soil.mdl"
bnd = [38.0, 2.4894936084747314, 12.0, 42.0, 0.5204935669898987, 18.0]
material = [
  {
    name = "m450_lava_glade_soil"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m450_lava_glade_soil.png"
    texture1 = "tex/m450_lava_glade_soil_sfn.png"
    texture2 = "tex/m450_lava_glade_soil_sfs.png"
  }
  {
    name = "oracle_volcanic_crags"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/oracle_volcanic_crags.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
  {
    name = "oracle_volcanic_basalt"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/oracle_volcanic_basalt.png"
    texture1 = "tex/sf_rock1_n.png"
    texture2 = "tex/sf_rock1_s.png"
  }
]
}
