return {
modeldata = "hoshi_tea_table.mdl"
bnd = [0.0, 0.2460000067949295, 0.0010000020265579224, 0.9200000166893005, 0.2460000067949295, 0.4509999752044678]
material = [
  {
    name = "rail"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tea_rail.png"
    texture1 = "tex/sf_wood2t_n.png"
    texture2 = "tex/sf_wood2t_s.png"
  }
  {
    name = "cedar"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/storehouse_board.png"
    texture1 = "tex/sf_wood1t_n.png"
    texture2 = "tex/sf_wood1t_s.png"
  }
  {
    name = "lacquer"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.4000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/tea_lacquer.png"
    texture1 = null
    texture2 = null
  }
]
}
