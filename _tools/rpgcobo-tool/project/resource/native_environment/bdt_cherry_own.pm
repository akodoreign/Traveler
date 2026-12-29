return {
modeldata = "bdt_cherry_own.mdl"
bnd = [-0.037, 1.603, -0.07, 1.272, 1.751, 1.244]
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
    texture0 = "tex/nf_bark_cherry_srgb.webp"
    texture1 = "tex/nf_bark_cherry_normal.webp"
    texture2 = "tex/nf_bark_cherry_matter.webp"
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
    texture0 = "tex/nf_cherry_srgb.webp"
    texture1 = "tex/nf_cherry_normal.webp"
  }
]
}