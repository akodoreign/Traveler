return {
modeldata = "rb_logs_c.mdl"
bnd = [-0.0032456517219543457, 0.7136200070381165, 0.012328088283538818, 1.7291431427001953, 0.7169761061668396, 0.8355252146720886]
material = [
  {
    name = "bark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_bark.png"
    texture1 = "tex/sf_bark0t_n.png"
    texture2 = "tex/sf_bark0t_s.png"
  }
  {
    name = "logend"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_logend.png"
    texture1 = "tex/rb_logend_sfn.png"
    texture2 = "tex/rb_logend_sfs.png"
  }
  {
    name = "leaf"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/rb_leaf.png"
    texture1 = null
    texture2 = null
  }
]
}
