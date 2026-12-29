return {
modeldata = "tortoise_prop_juniper.mdl"
bnd = [-0.034, 1.577, 0.08, 1.093, 1.686, 1.026]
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
    texture0 = "tex/nf_bark_juniper_srgb.webp"
    texture1 = "tex/nf_bark_juniper_normal.webp"
    texture2 = "tex/nf_bark_juniper_matter.webp"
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
    texture0 = "tex/nf_juniper_srgb.webp"
    texture1 = "tex/nf_juniper_normal.webp"
  }
]
}