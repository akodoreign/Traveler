return {
modeldata = "mini_ev_02.mdl"
bnd = [0.0, 0.029999999329447746, 0.0, 0.13500000536441803, 0.029999999329447746, 0.14000000059604645]
material = [
  {
    name = "straw"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_straw.png"
    texture1 = "tex/mini_straw_sfn.png"
    texture2 = "tex/mini_straw_sfs.png"
  }
  {
    name = "crimson"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_crimson.png"
    texture1 = null
    texture2 = null
  }
]
}
