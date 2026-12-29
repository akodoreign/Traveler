return {
modeldata = "field_seams_m288.mdl"
bnd = [40.5, 2.01855, 15.0, 40.525, 0.025, 15.025]
material = [
  {
    name = "phoenix_grass"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/phoenix_overland_grass.png"
    texture1 = "tex/sf_grass2_n.png"
    texture2 = "tex/sf_grass2_s.png"
  }
  {
    name = "phoenix_gravel"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/phoenix_overland_gravel.png"
    texture1 = "tex/sf_gravel1_n.png"
    texture2 = "tex/sf_gravel1_s.png"
  }
]
}
