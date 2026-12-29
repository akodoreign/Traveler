return {
modeldata = "wind_grass.mdl"
bnd = [-0.014, 0.275, -0.003, 0.209, 0.3, 0.198]
material = [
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
    texture0 = "tex/nf_grass_bright_srgb.webp"
    texture1 = "tex/nf_grass_bright_normal.webp"
  }
]
}