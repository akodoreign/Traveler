return {
modeldata = "mantis_silk_mulberry.mdl"
bnd = [-0.069, 1.421, -0.045, 1.458, 1.528, 1.244]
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
    texture0 = "tex/nf_bark_mulberry_srgb.webp"
    texture1 = "tex/nf_bark_mulberry_normal.webp"
    texture2 = "tex/nf_bark_mulberry_matter.webp"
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
    texture0 = "tex/nf_mulberry_srgb.webp"
    texture1 = "tex/nf_mulberry_normal.webp"
  }
]
}