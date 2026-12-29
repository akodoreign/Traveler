return {
modeldata = "kudo_reed_bank.mdl"
bnd = [-0.022, 0.364, 0.025, 0.269, 0.384, 0.286]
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
    texture0 = "tex/nf_reed_gold_srgb.webp"
    texture1 = "tex/nf_reed_gold_normal.webp"
  }
]
}