return {
modeldata = "traveler_diorama_pine.mdl"
bnd = [0.053, 1.542, 0.067, 1.158, 1.639, 1.021]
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
    texture0 = "tex/nf_bark_pine_grey_srgb.webp"
    texture1 = "tex/nf_bark_pine_grey_normal.webp"
    texture2 = "tex/nf_bark_pine_grey_matter.webp"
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
    texture0 = "tex/nf_pine_bright_srgb.webp"
    texture1 = "tex/nf_pine_bright_normal.webp"
  }
]
}