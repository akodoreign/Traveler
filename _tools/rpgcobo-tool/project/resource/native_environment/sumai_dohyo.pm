return {
modeldata = "sumai_dohyo.mdl"
bnd = [0.0, 0.3400000035762787, 0.0, 4.0, 0.3400000035762787, 3.450000047683716]
material = [
  {
    name = "s_side"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_s_side.png"
    texture1 = "tex/mini_s_side_sfn.png"
    texture2 = "tex/mini_s_side_sfs.png"
  }
  {
    name = "s_clay"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_s_clay.png"
    texture1 = "tex/sf_plaster1_n.png"
    texture2 = "tex/sf_plaster1_s.png"
  }
  {
    name = "s_rope"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_s_rope.png"
    texture1 = "tex/mini_s_rope_sfn.png"
    texture2 = "tex/mini_s_rope_sfs.png"
  }
  {
    name = "white"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_white.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "s_plank"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_s_plank.png"
    texture1 = "tex/sf_floor0_n.png"
    texture2 = "tex/sf_floor0_s.png"
  }
]
}
