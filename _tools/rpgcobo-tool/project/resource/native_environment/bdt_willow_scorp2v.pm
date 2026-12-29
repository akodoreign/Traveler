return {
modeldata = "bdt_willow_own.mdl"
bnd = [-0.096, 2.282, -0.131, 1.49, 2.455, 1.565]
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
    texture0 = "tex/nf_bark_willow_srgb.webp"
    texture1 = "tex/nf_bark_willow_normal.webp"
    texture2 = "tex/nf_bark_willow_matter.webp"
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
    texture0 = "tex/nf_willow_srgb.webp"
    texture1 = "tex/nf_willow_normal.webp"
  }
]
}