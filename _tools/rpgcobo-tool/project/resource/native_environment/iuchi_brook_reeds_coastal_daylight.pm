return {
modeldata = "iuchi_brook_reeds.mdl"
bnd = [-0.005, 0.259, -0.0, 0.213, 0.287, 0.195]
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
    texture0 = "tex/nf_reed_coast_srgb.webp"
    texture1 = "tex/nf_reed_coast_normal.webp"
  }
]
}