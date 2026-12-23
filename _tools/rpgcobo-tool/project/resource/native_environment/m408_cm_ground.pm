return {
modeldata = "m408_cm_ground.mdl"
bnd = [41.0, 4.0, 14.0, 41.0, 4.0, 14.0]
material = [
  {
    name = "rs1_earth"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9200
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rs1_detail_earth.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "rs1_paving"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8600
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rs1_detail_paving.png"
    texture1 = "tex/rs1_detail_paving_n.png"
    texture2 = null
  }
  {
    name = "castle_rs1_unicorn_accent"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9100
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_rs1_unicorn_accent.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "rs1_rock"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rs1_detail_rock.png"
    texture1 = "tex/rs1_detail_rock_n.png"
    texture2 = null
  }
  {
    name = "rs1_rock_s"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rs1_detail_rock.png"
    texture1 = "tex/rs1_detail_rock_n.png"
    texture2 = null
  }
]
}
