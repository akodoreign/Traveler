return {
modeldata = "hoshi_storehouse_rack.mdl"
bnd = [0.0, 0.9399999976158142, 0.002499997615814209, 1.1299999952316284, 0.9399999976158142, 0.3824999928474426]
material = [
  {
    name = "frame"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/storehouse_frame.png"
    texture1 = "tex/sf_wood2_n.png"
    texture2 = "tex/sf_wood2_s.png"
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
    texture0 = "tex/storehouse_board.png"
    texture1 = "tex/sf_wood1t_n.png"
    texture2 = "tex/sf_wood1t_s.png"
  }
]
}
