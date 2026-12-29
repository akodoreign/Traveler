return {
modeldata = "mini_card.mdl"
bnd = [0.0, 0.0, 0.0, 0.15000000596046448, 0.014999999664723873, 0.18000000715255737]
material = [
  {
    name = "card_edge"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_card_edge.png"
    texture1 = null
    texture2 = null
  }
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
    name = "card_back"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_card_back.png"
    texture1 = null
    texture2 = null
  }
]
}
