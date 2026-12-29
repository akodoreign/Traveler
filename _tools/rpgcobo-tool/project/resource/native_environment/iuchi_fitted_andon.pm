return {
modeldata = "iuchi_fitted_andon.mdl"
bnd = [0.0, 0.33799999952316284, 0.0, 0.18299999833106995, 0.30299997329711914, 0.18299999833106995]
material = [
  {
    name = "iuchi_beam"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_beam.png"
    texture1 = "tex/sf_wood2_n.png"
    texture2 = "tex/sf_wood2_s.png"
  }
  {
    name = "iuchi_indigo"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_indigo.png"
    texture1 = "tex/sf_cloth2_n.png"
    texture2 = "tex/sf_cloth2_s.png"
  }
  {
    name = "iuchi_paper"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_paper.png"
    texture1 = "tex/sf_paper0_n.png"
    texture2 = "tex/sf_paper0_s.png"
  }
]
}
