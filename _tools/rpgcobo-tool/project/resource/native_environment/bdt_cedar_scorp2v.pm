return {
modeldata = "bdt_cedar_own.mdl"
bnd = [-0.03, 2.393, 0.003, 1.504, 2.535, 1.543]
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
    texture0 = "tex/nf_bark_cedar_pale_srgb.webp"
    texture1 = "tex/nf_bark_cedar_pale_normal.webp"
    texture2 = "tex/nf_bark_cedar_pale_matter.webp"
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
    texture0 = "tex/nf_sugi_goldv_srgb.webp"
    texture1 = "tex/nf_sugi_goldv_normal.webp"
  }
]
}