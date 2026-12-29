return {
modeldata = "yr400_prop_well.mdl"
bnd = [0.0, 0.93, 0.0, 0.675, 0.93, 0.675]
material = [
  {
    name = "yr400_prop_well"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/yr400_prop_well.png"
    texture1 = "tex/yr400_prop_well_sfn.png"
    texture2 = "tex/yr400_prop_well_sfs.png"
  }
]
}
