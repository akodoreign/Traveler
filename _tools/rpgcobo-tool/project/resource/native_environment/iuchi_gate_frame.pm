return {
modeldata = "iuchi_gate_frame.mdl"
bnd = [1.5, 2.0199999809265137, 0.0, 2.0, 2.0199999809265137, 0.5099999904632568]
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
    name = "iuchi_slate"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/iuchi_slate.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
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
]
}
