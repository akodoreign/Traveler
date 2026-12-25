return {
modeldata = "kudo_sap_willow.mdl"
bnd = [-0.015, 1.582, 0.013, 0.782, 1.711, 0.823]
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
    texture0 = "tex/nf_willow_deep_srgb.webp"
    texture1 = "tex/nf_willow_deep_normal.webp"
  }
]
}