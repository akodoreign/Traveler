return {
modeldata = "town_door_frame.mdl"
bnd = [0.5, 1.0, 0.19049999117851257, 0.5, 1.0, 0.26350000500679016]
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
    texture0 = "tex/door_frame.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
  }
  {
    name = "recess"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/door_recess.png"
    texture1 = "tex/sf_wood1t_n.png"
    texture2 = "tex/sf_wood1t_s.png"
  }
]
}
