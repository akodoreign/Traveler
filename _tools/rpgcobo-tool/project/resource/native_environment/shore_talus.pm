return {
modeldata = "shore_talus.mdl"
bnd = [0.008, 0.285, -0.021, 0.549, 0.382, 0.395]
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
    texture0 = "tex/nf_bark_rock_srgb.webp"
    texture1 = "tex/nf_bark_rock_normal.webp"
    texture2 = "tex/nf_bark_rock_matter.webp"
  }
]
}