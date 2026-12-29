return {
modeldata = "mini_ev_20.mdl"
bnd = [0.0, 0.013000000268220901, 0.0, 0.17000000178813934, 0.014999999664723873, 0.10999999940395355]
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
    name = "straw"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_straw.png"
    texture1 = "tex/mini_straw_sfn.png"
    texture2 = "tex/mini_straw_sfs.png"
  }
]
}
