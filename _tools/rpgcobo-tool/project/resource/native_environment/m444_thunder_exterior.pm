return {
modeldata = "m444_thunder_exterior.mdl"
bnd = [48.0, 3.113077402114868, 13.0, 48.0, 1.5940773487091064, 13.0]
material = [
  {
    name = "m444_thunder_ground"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m444_thunder_ground.png"
    texture1 = "tex/m444_thunder_ground_sfn.png"
    texture2 = "tex/m444_thunder_ground_sfs.png"
  }
  {
    name = "thunder_stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/thunder_stone.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
  {
    name = "thunder_char"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/thunder_char.png"
    texture1 = null
    texture2 = null
  }
]
}
