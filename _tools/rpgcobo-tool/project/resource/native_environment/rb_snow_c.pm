return {
modeldata = "rb_snow_c.mdl"
bnd = [-0.10468524694442749, 0.543155312538147, -0.00807085633277893, 1.8785386085510254, 0.9081553220748901, 0.988283634185791]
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
    name = "barrel"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_barrel.png"
    texture1 = "tex/rb_barrel_sfn.png"
    texture2 = "tex/rb_barrel_sfs.png"
  }
  {
    name = "lid"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8500
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rb_lid.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "plankdark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_plankdark.png"
    texture1 = "tex/sf_wood2_n.png"
    texture2 = "tex/sf_wood2_s.png"
  }
  {
    name = "notice"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rb_notice.png"
    texture1 = null
    texture2 = null
  }
]
}
