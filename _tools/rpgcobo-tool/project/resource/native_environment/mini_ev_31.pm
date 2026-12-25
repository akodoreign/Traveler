return {
modeldata = "mini_ev_31.mdl"
bnd = [0.0, 0.007000000216066837, 0.0, 0.2199999988079071, 0.014999999664723873, 0.1599999964237213]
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
    name = "stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_stone.png"
    texture1 = "tex/mini_stone_sfn.png"
    texture2 = "tex/mini_stone_sfs.png"
  }
]
}
