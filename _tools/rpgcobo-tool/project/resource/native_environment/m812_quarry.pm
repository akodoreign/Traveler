return {
modeldata = "m812_quarry.mdl"
bnd = [32.0, 4.024499893188477, 32.0, 32.0, 3.5244998931884766, 32.0]
material = [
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
]
}
