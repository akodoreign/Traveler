return {
modeldata = "mini_ev_23.mdl"
bnd = [0.009999997913837433, 0.039749279618263245, 0.0, 0.1899999976158142, 0.039749279618263245, 0.07000000029802322]
material = [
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
  {
    name = "ring_water"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ring_water.png"
    texture1 = "tex/mini_ring_water_sfn.png"
    texture2 = "tex/mini_ring_water_sfs.png"
  }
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
]
}
