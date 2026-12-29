return {
modeldata = "lava_crust_shelf.mdl"
bnd = [-0.001, 0.128, 0.001, 0.95, 0.246, 0.387]
material = [
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x02030000
    texture0 = "tex/nf_bark_basalt_v_srgb.webp"
    texture1 = "tex/nf_bark_basalt_v_normal.webp"
    texture2 = "tex/nf_bark_basalt_v_matter.webp"
  }
  {
    name = "lava"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8
    metal = 0.0
    mparam = 0x00ff30ff
    texmap = 0
    texture0 = "tex/nf_bark_lava_srgb.webp"
    texture1 = "tex/nf_bark_lava_normal.webp"
  }
]
}