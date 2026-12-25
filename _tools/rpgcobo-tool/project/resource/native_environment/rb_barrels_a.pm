return {
modeldata = "rb_barrels_a.mdl"
bnd = [0.04000002145767212, 0.949999988079071, -0.019800007343292236, 1.5377705097198486, 0.949999988079071, 0.7882000207901001]
material = [
  {
    name = "sake"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_sake.png"
    texture1 = "tex/rb_sake_sfn.png"
    texture2 = "tex/rb_sake_sfs.png"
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
]
}
