return {
modeldata = "hoshi_tea_mat.mdl"
bnd = [0.0, 0.027000000700354576, 0.0, 0.47999998927116394, 0.027000000700354576, 0.9200000166893005]
material = [
  {
    name = "mat"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tea_tatami.png"
    texture1 = "tex/sf_tatami1t_n.png"
    texture2 = "tex/sf_tatami1t_s.png"
  }
  {
    name = "hem"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tea_hem.png"
    texture1 = "tex/tea_hem_sfn.png"
    texture2 = "tex/tea_hem_sfs.png"
  }
]
}
