return {
modeldata = "iuchi_storm_hanging.mdl"
bnd = [0.0, 0.7770000100135803, 0.06499999761581421, 0.3799999952316284, 0.6969999670982361, 0.06499999761581421]
material = [
  {
    name = "iuchi_iron"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_iron.png"
    texture1 = "tex/sf_iron2_n.png"
    texture2 = "tex/sf_iron2_s.png"
  }
  {
    name = "iuchi_storm_cloth"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_storm_cloth_story_palette.png"
    texture1 = "tex/sf_cloth2_n.png"
    texture2 = "tex/sf_cloth2_s.png"
  }
]
}
