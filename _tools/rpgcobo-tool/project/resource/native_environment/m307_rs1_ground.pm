return {
modeldata = "m307_rs1_ground.mdl"
bnd = [25.5, 1.875, 10.5, 25.5, 1.875, 10.5]
material = [
  {
    name = "rs1_earth"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_earth.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
  {
    name = "rs1_rock"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_rock.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
  {
    name = "castle_rs1_mantis_wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8700
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_rs1_mantis_wood.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "castle_rs1_mantis_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_mantis_floor.png"
    texture1 = "tex/sf_floor2_n.png"
    texture2 = "tex/sf_floor2_s.png"
  }
  {
    name = "scorp2_g_mantis_tatami"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/scorp2_g_mantis_tatami.png"
    texture1 = "tex/sf_tatami1_n.png"
    texture2 = "tex/sf_tatami1_s.png"
  }
  {
    name = "rs1_rock_s"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_rock.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
]
}
