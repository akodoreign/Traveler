return {
modeldata = "cav_rice_shoots.mdl"
bnd = [-0.009, 0.233, 0.01, 0.195, 0.252, 0.18]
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