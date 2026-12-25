return {
modeldata = "m370_rs1_ground.mdl"
bnd = [10.25, 1.75, 8.75, 8.75, 1.25, 5.25]
material = [
  {
    name = "rs1_paving"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_paving.png"
    texture1 = "tex/sf_sett0_n.png"
    texture2 = "tex/sf_sett0_s.png"
  }
  {
    name = "castle_rs1_autumn_stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_autumn_stone.png"
    texture1 = "tex/sf_sett0_n.png"
    texture2 = "tex/sf_sett0_s.png"
  }
  {
    name = "castle_rs1_autumn_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_autumn_floor.png"
    texture1 = "tex/sf_floor0_n.png"
    texture2 = "tex/sf_floor0_s.png"
  }
]
}
