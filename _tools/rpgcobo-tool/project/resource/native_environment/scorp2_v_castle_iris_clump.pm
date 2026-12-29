return {
modeldata = "castle_iris_clump.mdl"
bnd = [0.001, 0.299, -0.001, 0.205, 0.317, 0.223]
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
    texture0 = "tex/nf_bark_stalk_srgb.webp"
    texture1 = "tex/nf_bark_stalk_normal.webp"
    texture2 = "tex/nf_bark_stalk_matter.webp"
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
    texture0 = "tex/nf_iris_srgb.webp"
    texture1 = "tex/nf_iris_normal.webp"
  }
]
}