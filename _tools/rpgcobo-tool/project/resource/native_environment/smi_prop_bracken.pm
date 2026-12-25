return {
modeldata = "smi_prop_bracken.mdl"
bnd = [0.021, 0.351, -0.033, 0.556, 0.376, 0.487]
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
    texture0 = "tex/nf_fern_bright_srgb.webp"
    texture1 = "tex/nf_fern_bright_normal.webp"
  }
]
}