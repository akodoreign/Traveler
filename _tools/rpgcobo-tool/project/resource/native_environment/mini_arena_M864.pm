return {
modeldata = "mini_arena_M864.mdl"
bnd = [32.0, 1.7478926181793213, 34.5, 46.0, 1.2478926181793213, 25.5]
material = [
  {
    name = "ar_leaves"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_ar_leaves.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "ar_autumn"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_autumn.png"
    texture1 = "tex/mini_ar_autumn_sfn.png"
    texture2 = "tex/mini_ar_autumn_sfs.png"
  }
  {
    name = "ar_meadow"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_meadow.png"
    texture1 = "tex/sf_grass0_n.png"
    texture2 = "tex/sf_grass0_s.png"
  }
]
}
