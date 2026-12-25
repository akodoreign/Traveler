return {
modeldata = "bdt_deadcedar_own.mdl"
bnd = [0.086, 1.707, -0.042, 0.809, 1.808, 0.92]
material = [
  {
    name = "wood"
    tec = "leaf.wood"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x02030000
    texture0 = "tex/nf_bark_dead_srgb.webp"
    texture1 = "tex/nf_bark_dead_normal.webp"
    texture2 = "tex/nf_bark_dead_matter.webp"
  }
  {
    name = "leaf"
    tec = "leaf.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.95
    metal = 0.0
    mparam = 0xff000000
    texmap = 0x00030000
    cullface = SK_OFF
    alphatest = 1
    texture0 = "tex/nf_lichen_srgb.webp"
    texture1 = "tex/nf_lichen_normal.webp"
  }
]
}