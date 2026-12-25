return {
modeldata = "m632_rs1_ground.mdl"
bnd = [37.0, 3.0, 20.0, 37.0, 3.0, 20.0]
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
    name = "rs1_meadow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_meadow.png"
    texture1 = "tex/sf_grass0_n.png"
    texture2 = "tex/sf_grass0_s.png"
  }
  {
    name = "castle_rs1_ronin_accent"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_accent.png"
    texture1 = "tex/castle_rs1_ronin_accent_sfn.png"
    texture2 = "tex/castle_rs1_ronin_accent_sfs.png"
  }
  {
    name = "castle_rs1_ronin_wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_wood.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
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
