return {
modeldata = "cakon_paddy_cedar_mesh.mdl"
bnd = [0.013, 2.134, -0.085, 1.26, 2.26, 1.207]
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
    texture0 = "tex/nf_sugi_gold_srgb.webp"
    texture1 = "tex/nf_sugi_gold_normal.webp"
  }
]
}