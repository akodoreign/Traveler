return {
modeldata = "akodo_winter_pass_pine.mdl"
bnd = [0.058, 2.54, -0.124, 1.582, 2.702, 1.524]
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
    texture0 = "tex/nf_pine_snow_srgb.webp"
    texture1 = "tex/nf_pine_snow_normal.webp"
  }
  {
    name = "snow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xf2f6ffff
    rough = 0.85
    metal = 0.0
  }
]
}