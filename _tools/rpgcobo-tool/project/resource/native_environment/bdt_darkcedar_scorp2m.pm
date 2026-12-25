return {
modeldata = "bdt_darkcedar_scorp2m.mdl"
bnd = [0.008, 1.103, 0.028, 0.717, 1.169, 0.743]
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
    texture0 = "tex/nf_bark_dead_dark_srgb.webp"
    texture1 = "tex/nf_bark_dead_dark_normal.webp"
    texture2 = "tex/nf_bark_dead_dark_matter.webp"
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
    texture0 = "tex/nf_lichen_srgb.webp"
    texture1 = "tex/nf_lichen_normal.webp"
  }
]
}