return {
modeldata = "hida_lid.mdl"
bnd = [0.0, -0.0325015258789062, 0.0, 0.26599884033203125, 0.032501220703125, 0.26599884033203125]
material = [
  {
    name = "cakon_cooper_lid"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/cakon_cooper_lid.png"
    texture1 = "tex/cakon_cooper_lid_sfn.png"
    texture2 = "tex/cakon_cooper_lid_sfs.png"
  }
  {
    name = "cakon_hut_plank"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/cakon_hut_plank.png"
    texture1 = "tex/sf_wood0_n.png"
    texture2 = "tex/sf_wood0_s.png"
  }
]
}
