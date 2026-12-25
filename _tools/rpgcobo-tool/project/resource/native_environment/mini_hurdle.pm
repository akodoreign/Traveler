return {
modeldata = "mini_hurdle.mdl"
bnd = [0.0, 0.550000011920929, 0.0, 0.2549999952316284, 0.550000011920929, 1.350000023841858]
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
]
}
