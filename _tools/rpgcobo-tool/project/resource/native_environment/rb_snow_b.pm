return {
modeldata = "rb_snow_b.mdl"
bnd = [-0.12160241603851318, 0.7685248255729675, -0.012519896030426025, 1.9058486223220825, 1.1335248947143555, 0.9631831049919128]
material = [
  {
    name = "snow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_snow.png"
    texture1 = "tex/sf_snow2_n.png"
    texture2 = "tex/sf_snow2_s.png"
  }
  {
    name = "bamboo"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.6000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rb_bamboo.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "rope"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_rope.png"
    texture1 = "tex/sf_cloth0_n.png"
    texture2 = "tex/sf_cloth0_s.png"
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
    texture0 = "tex/rb_white.png"
    texture1 = null
    texture2 = null
  }
]
}
