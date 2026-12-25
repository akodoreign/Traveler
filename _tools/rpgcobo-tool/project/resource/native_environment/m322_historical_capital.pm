return {
modeldata = "m322_historical_capital.mdl"
bnd = [33.0, 1.0, 12.5, 33.01899719238281, 1.0190000534057617, 12.518999099731445]
material = [
  {
    name = "capital_400_snow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/capital_400_snow.png"
    texture1 = "tex/sf_snow1_n.png"
    texture2 = "tex/sf_snow1_s.png"
  }
  {
    name = "capital_400_trail"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/capital_400_trail.png"
    texture1 = "tex/sf_earth1_n.png"
    texture2 = "tex/sf_earth1_s.png"
  }
  {
    name = "m322_capital_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m322_capital_floor.png"
    texture1 = "tex/m322_capital_floor_sfn.png"
    texture2 = "tex/m322_capital_floor_sfs.png"
  }
]
}
