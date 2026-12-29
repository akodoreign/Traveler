return {
modeldata = "mini_ev_50.mdl"
bnd = [0.0, 0.006000000052154064, 0.0, 0.10999999940395355, 0.014999999664723873, 0.1599999964237213]
material = [
  {
    name = "paper"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_paper.png"
    texture1 = "tex/sf_paper2_n.png"
    texture2 = "tex/sf_paper2_s.png"
  }
  {
    name = "ink"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_ink.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "crimson"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_crimson.png"
    texture1 = null
    texture2 = null
  }
]
}
