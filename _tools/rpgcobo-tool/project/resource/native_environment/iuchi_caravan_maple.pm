return {
modeldata = "iuchi_caravan_maple.mdl"
bnd = [-0.065, 1.485, -0.049, 1.153, 1.595, 1.127]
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
    texture0 = "tex/nf_bark_maple_srgb.webp"
    texture1 = "tex/nf_bark_maple_normal.webp"
    texture2 = "tex/nf_bark_maple_matter.webp"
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
    texture0 = "tex/nf_maple_red_srgb.webp"
    texture1 = "tex/nf_maple_red_normal.webp"
  }
]
}