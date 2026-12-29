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
    texture0 = "tex/iuchi_beam_story_palette.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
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
    texture0 = "tex/iuchi_indigo_story_palette.png"
    texture1 = "tex/sf_cloth0_n.png"
    texture2 = "tex/sf_cloth0_s.png"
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
