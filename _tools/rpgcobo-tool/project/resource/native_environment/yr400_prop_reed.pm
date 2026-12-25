return {
modeldata = "yr400_prop_reed.mdl"
bnd = [-0.038, 0.408, 0.056, 0.463, 0.431, 0.491]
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
    texture0 = "tex/nf_bark_stalk_dry_srgb.webp"
    texture1 = "tex/nf_bark_stalk_dry_normal.webp"
    texture2 = "tex/nf_bark_stalk_dry_matter.webp"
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
    texture0 = "tex/nf_reed_brown_srgb.webp"
    texture1 = "tex/nf_reed_brown_normal.webp"
  }
]
}