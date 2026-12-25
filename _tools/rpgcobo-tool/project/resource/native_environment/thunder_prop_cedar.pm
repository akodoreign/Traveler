return {
modeldata = "thunder_prop_cedar.mdl"
bnd = [-0.053, 2.702, -0.009, 1.975, 2.863, 1.906]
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