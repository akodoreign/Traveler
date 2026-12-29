return {
modeldata = "mini_arena_M860.mdl"
bnd = [32.0, 6.650000095367432, 24.25, 30.0, 8.850000381469727, 16.25]
material = [
  {
    name = "ar_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_floor.png"
    texture1 = "tex/sf_floor0_n.png"
    texture2 = "tex/sf_floor0_s.png"
  }
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_wood.png"
    texture1 = "tex/sf_wood0_n.png"
    texture2 = "tex/sf_wood0_s.png"
  }
  {
    name = "gold"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.3500
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_gold.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "dark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_dark.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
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
]
}
