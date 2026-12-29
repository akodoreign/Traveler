return {
modeldata = "mini_arena_M859.mdl"
bnd = [32.0, 4.800000190734863, 28.800762176513672, 46.0, 4.699999809265137, 19.800762176513672]
material = [
  {
    name = "ar_wet"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_wet.png"
    texture1 = "tex/mini_ar_wet_sfn.png"
    texture2 = "tex/mini_ar_wet_sfs.png"
  }
  {
    name = "ar_cliff"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_cliff.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
]
}
