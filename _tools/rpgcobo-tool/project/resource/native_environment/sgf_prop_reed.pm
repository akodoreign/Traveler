return {
modeldata = "sgf_prop_reed.mdl"
bnd = [0.007, 0.498, 0.001, 0.583, 0.552, 0.561]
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
    texture0 = "tex/nf_reed_pink_srgb.webp"
    texture1 = "tex/nf_reed_pink_normal.webp"
  }
]
}