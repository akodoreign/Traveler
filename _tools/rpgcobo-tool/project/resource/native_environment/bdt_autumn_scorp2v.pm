return {
modeldata = "bdt_autumn_own.mdl"
bnd = [-0.052, 1.723, 0.094, 1.38, 1.863, 1.23]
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
    texture0 = "tex/nf_bark_maple_warm_srgb.webp"
    texture1 = "tex/nf_bark_maple_warm_normal.webp"
    texture2 = "tex/nf_bark_maple_warm_matter.webp"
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
    texture0 = "tex/nf_maple_gold_srgb.webp"
    texture1 = "tex/nf_maple_gold_normal.webp"
  }
]
}