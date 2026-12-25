return {
modeldata = "mini_ev_22.mdl"
bnd = [0.0, 0.19500000774860382, 0.005000000353902578, 0.11999999731779099, 0.17499999701976776, 0.014999999664723873]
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
    name = "dark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_dark.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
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
]
}
