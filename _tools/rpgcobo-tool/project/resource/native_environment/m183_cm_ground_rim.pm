return {
modeldata = "m183_cm_ground_rim.mdl"
bnd = [34.5, 2.781367540359497, 19.5, 34.5, 2.4011118412017822, 19.5]
material = [
  {
    name = "crpe_slate"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_slate.png"
    texture1 = "tex/sf_rock2_n.png"
    texture2 = "tex/sf_rock2_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "crpe_wet_lip"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_wet_lip.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
    texture3 = "tex/sf_ground.png"
  }
]
}
