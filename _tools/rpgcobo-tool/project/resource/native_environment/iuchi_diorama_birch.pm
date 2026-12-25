return {
modeldata = "iuchi_diorama_birch.mdl"
bnd = [-0.078, 1.668, -0.121, 0.995, 1.766, 0.884]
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