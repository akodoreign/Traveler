return {
modeldata = "m874_furnace.mdl"
bnd = [32.0, 0.5490000247955322, 23.25, 32.0, 0.014999999664723873, 23.25]
material = [
  {
    name = "furnace_ash"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/furnace_ash.png"
    texture1 = "tex/sf_sand2_n.png"
    texture2 = "tex/sf_sand2_s.png"
  }
  {
    name = "furnace_scorch"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/furnace_scorch.png"
    texture1 = "tex/furnace_scorch_sfn.png"
    texture2 = "tex/furnace_scorch_sfs.png"
  }
]
}
