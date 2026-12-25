return {
modeldata = "mini_arena_M824.mdl"
bnd = [32.0, 5.0, 26.0, 46.0, 4.5, 18.0]
material = [
  {
    name = "ar_flags"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_ar_flags.png"
    texture1 = null
    texture2 = null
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
    name = "black"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.4000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_black.png"
    texture1 = null
    texture2 = null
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
]
}
