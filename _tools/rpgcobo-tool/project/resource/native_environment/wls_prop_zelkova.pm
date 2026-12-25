return {
modeldata = "wls_prop_zelkova.mdl"
bnd = [0.036, 1.944, 0.056, 1.589, 2.065, 1.292]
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
    texture0 = "tex/nf_bark_zelkova_srgb.webp"
    texture1 = "tex/nf_bark_zelkova_normal.webp"
    texture2 = "tex/nf_bark_zelkova_matter.webp"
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
    texture0 = "tex/nf_twig_snow_srgb.webp"
    texture1 = "tex/nf_twig_snow_normal.webp"
  }
]
}