return {
modeldata = "m624_rs1_ground.mdl"
bnd = [26.0, 4.25, 18.0, 24.0, 3.75, 16.0]
material = [
  {
    name = "castle_rs1_dragon_wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8700
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_rs1_dragon_wood.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "castle_rs1_dragon_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_dragon_floor.png"
    texture1 = "tex/sf_floor1_n.png"
    texture2 = "tex/sf_floor1_s.png"
  }
  {
    name = "castle_rs1_dragon_accent"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_dragon_accent.png"
    texture1 = "tex/castle_rs1_dragon_accent_sfn.png"
    texture2 = "tex/castle_rs1_dragon_accent_sfs.png"
  }
  {
    name = "scorp2_g_dragon_tatami"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/scorp2_g_dragon_tatami.png"
    texture1 = "tex/sf_tatami2_n.png"
    texture2 = "tex/sf_tatami2_s.png"
  }
]
}
