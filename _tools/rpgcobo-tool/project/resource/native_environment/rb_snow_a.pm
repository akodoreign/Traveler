return {
modeldata = "rb_snow_a.mdl"
bnd = [-0.1550389528274536, 0.46452975273132324, 0.002707153558731079, 1.883370041847229, 0.8295297622680664, 0.9685838222503662]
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
    name = "crate"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rb_crate.png"
    texture1 = "tex/rb_crate_sfn.png"
    texture2 = "tex/rb_crate_sfs.png"
  }
]
}
