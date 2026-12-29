return {
modeldata = "m381_rs1_ground_rim.mdl"
bnd = [8.5, 1.75, 8.5, 7.0, 1.25, 5.0]
material = [
  {
    name = "castle_rs1_dragon_stone"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_dragon_stone.png"
    texture1 = "tex/sf_sett0_n.png"
    texture2 = "tex/sf_sett0_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "castle_rs1_dragon_floor"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_dragon_floor.png"
    texture1 = "tex/sf_floor1_n.png"
    texture2 = "tex/sf_floor1_s.png"
    texture3 = "tex/sf_ground.png"
  }
]
}
