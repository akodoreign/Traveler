return {
modeldata = "yr400_prop_standard.mdl"
bnd = [0.0, 1.235, 0.0, 0.48, 1.235, 0.215]
material = [
  {
    name = "yr400_prop_standard"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/yr400_prop_standard.png"
    texture1 = "tex/yr400_prop_standard_sfn.png"
    texture2 = "tex/yr400_prop_standard_sfs.png"
  }
]
}
