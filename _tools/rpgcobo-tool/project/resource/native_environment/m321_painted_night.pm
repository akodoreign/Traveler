return {
modeldata = "m321_painted_night.mdl"
bnd = [20.5, 2.7761454582214355, 6.5, 53.5, 1.3935465812683105, 37.5]
material = [
  {
    name = "ink"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/painted_night.png"
    texture1 = "tex/painted_night_sfn.png"
    texture2 = "tex/painted_night_sfs.png"
  }
  {
    name = "glow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.2800
    metal = 0.0
    mparam = 0xff160000
    texmap = 0
    texture0 = "tex/painted_ink_core.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "lapis"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.2800
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/painted_ink_lapis.png"
    texture1 = null
    texture2 = null
  }
]
}
