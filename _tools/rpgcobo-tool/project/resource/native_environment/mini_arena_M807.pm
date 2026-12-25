return {
modeldata = "mini_arena_M807.mdl"
bnd = [31.0, 0.8485935926437378, 30.5, 45.0, 0.6068687438964844, 21.5]
material = [
  {
    name = "ar_glass"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_glass.png"
    texture1 = "tex/mini_ar_glass_sfn.png"
    texture2 = "tex/mini_ar_glass_sfs.png"
  }
  {
    name = "ar_nebula"
    tec = "leaf.earth"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_ar_nebula.png"
    texture1 = "tex/mini_ar_nebula_sfn.png"
    texture2 = "tex/mini_ar_nebula_sfs.png"
  }
]
}
