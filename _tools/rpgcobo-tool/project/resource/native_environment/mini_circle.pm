return {
modeldata = "mini_circle.mdl"
bnd = [0.0, 0.07750000059604645, 11.0, 26.0, 0.09749999642372131, 19.0]
material = [
  {
    name = "grass"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_grass.png"
    texture1 = "tex/sf_grass2_n.png"
    texture2 = "tex/sf_grass2_s.png"
  }
  {
    name = "stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_stone.png"
    texture1 = "tex/mini_stone_sfn.png"
    texture2 = "tex/mini_stone_sfs.png"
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
