return {
modeldata = "mini_goban.mdl"
bnd = [0.0, 0.15000000596046448, 0.0, 0.5, 0.15000000596046448, 0.5]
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
    name = "board"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_board.png"
    texture1 = "tex/mini_board_sfn.png"
    texture2 = "tex/mini_board_sfs.png"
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
]
}
