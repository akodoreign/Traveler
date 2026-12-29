return {
modeldata = "mini_ev_30.mdl"
bnd = [0.0, 0.07500000298023224, 0.0, 0.25999999046325684, 0.07500000298023224, 0.05999999865889549]
material = [
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_wood.png"
    texture1 = "tex/sf_wood0_n.png"
    texture2 = "tex/sf_wood0_s.png"
  }
  {
    name = "black"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.4000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_black.png"
    texture1 = null
    texture2 = null
  }
]
}
