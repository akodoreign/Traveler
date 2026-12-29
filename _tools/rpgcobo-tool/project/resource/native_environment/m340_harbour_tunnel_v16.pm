return {
modeldata = "m340_harbour_tunnel_v16.mdl"
bnd = [33.0, 20.0, 9.057220458984375, 69.0, 20.0, 33.057220458984375]
material = [
  {
    name = "m340_harbour_smooth_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m340_harbour_smooth_floor.png"
    texture1 = "tex/m340_harbour_smooth_floor_sfn.png"
    texture2 = "tex/m340_harbour_smooth_floor_sfs.png"
  }
  {
    name = "harbour_tunnel_rock"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/harbour_tunnel_rock_vivid.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
]
}
