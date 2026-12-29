return {
modeldata = "field_m204_cedar.mdl"
bnd = [0.039, 2.653, 0.025, 1.973, 2.811, 1.945]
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
    texture0 = "tex/nf_bark_cedar_srgb.webp"
    texture1 = "tex/nf_bark_cedar_normal.webp"
    texture2 = "tex/nf_bark_cedar_matter.webp"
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
    texture0 = "tex/nf_sugi_srgb.webp"
    texture1 = "tex/nf_sugi_normal.webp"
  }
]
}