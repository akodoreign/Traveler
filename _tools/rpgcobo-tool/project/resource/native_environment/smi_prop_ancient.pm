return {
modeldata = "smi_prop_ancient.mdl"
bnd = [-0.034, 2.602, 0.042, 2.036, 2.812, 1.56]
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
    texture0 = "tex/nf_bark_ancient_srgb.webp"
    texture1 = "tex/nf_bark_ancient_normal.webp"
    texture2 = "tex/nf_bark_ancient_matter.webp"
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
    texture0 = "tex/nf_ancient_srgb.webp"
    texture1 = "tex/nf_ancient_normal.webp"
  }
]
}