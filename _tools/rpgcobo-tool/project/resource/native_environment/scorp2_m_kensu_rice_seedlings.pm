return {
modeldata = "kensu_rice_seedlings.mdl"
bnd = [-0.025, 0.238, 0.011, 0.276, 0.267, 0.268]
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
    texture0 = "tex/nf_rice_srgb.webp"
    texture1 = "tex/nf_rice_normal.webp"
  }
]
}