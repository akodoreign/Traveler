return {
modeldata = "shadowlands_thorns.mdl"
bnd = [0.04, 0.656, -0.011, 0.651, 0.688, 0.664]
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
    texture0 = "tex/nf_bark_thorn_srgb.webp"
    texture1 = "tex/nf_bark_thorn_normal.webp"
    texture2 = "tex/nf_bark_thorn_matter.webp"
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
    texture0 = "tex/nf_thorn_srgb.webp"
    texture1 = "tex/nf_thorn_normal.webp"
  }
]
}