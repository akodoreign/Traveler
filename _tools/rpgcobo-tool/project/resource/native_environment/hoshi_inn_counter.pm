return {
modeldata = "hoshi_inn_counter.mdl"
bnd = [0.0, 0.484499990940094, -0.015000000596046448, 1.149999976158142, 0.4645000100135803, 0.42500001192092896]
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
  {
    name = "cotton"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/inn_cotton.png"
    texture1 = "tex/sf_cloth2_n.png"
    texture2 = "tex/sf_cloth2_s.png"
  }
]
}
