return {
modeldata = "bdt_birch_own.mdl"
bnd = [-0.115, 1.65, 0.038, 0.872, 1.743, 0.627]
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
    texture0 = "tex/nf_bark_birch_srgb.webp"
    texture1 = "tex/nf_bark_birch_normal.webp"
    texture2 = "tex/nf_bark_birch_matter.webp"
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
    texture0 = "tex/nf_birch_amber_srgb.webp"
    texture1 = "tex/nf_birch_amber_normal.webp"
  }
]
}