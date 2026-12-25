return {
modeldata = "m104_quarry.mdl"
bnd = [33.0, 5.274499893188477, 16.5, 33.0, 3.2744998931884766, 16.5]
material = [
  {
    name = "scree"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/quarry_scree.png"
    texture1 = "tex/sf_gravel1_n.png"
    texture2 = "tex/sf_gravel1_s.png"
  }
  {
    name = "face"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/quarry_face.png"
    texture1 = "tex/sf_rock4_n.png"
    texture2 = "tex/sf_rock4_s.png"
  }
  {
    name = "grass"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/meadow.png"
    texture1 = "tex/sf_grass1_n.png"
    texture2 = "tex/sf_grass1_s.png"
  }
]
}
