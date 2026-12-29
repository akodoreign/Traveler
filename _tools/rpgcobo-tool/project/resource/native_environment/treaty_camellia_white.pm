return {
modeldata = "treaty_camellia_white.mdl"
bnd = [-0.002, 0.555, -0.038, 0.577, 0.596, 0.517]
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
    texture0 = "tex/nf_bark_cherry_srgb.webp"
    texture1 = "tex/nf_bark_cherry_normal.webp"
    texture2 = "tex/nf_bark_cherry_matter.webp"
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
    texture0 = "tex/nf_camellia_white_srgb.webp"
    texture1 = "tex/nf_camellia_white_normal.webp"
  }
]
}