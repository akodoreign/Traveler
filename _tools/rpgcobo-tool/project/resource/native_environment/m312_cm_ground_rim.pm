return {
modeldata = "m312_cm_ground_rim.mdl"
bnd = [28.0, 20.0, 0.5572195053100586, 64.0, 20.0, 24.557220458984375]
material = [
  {
    name = "gusai_wall_silt"
    tec = "pbr.fringeground"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/gusai_wall_silt.png"
    texture1 = "tex/gusai_wall_silt_sfn.png"
    texture2 = "tex/gusai_wall_silt_sfs.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "bond"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9200
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_bayushi_stone.png"
    texture1 = "tex/tortoise_cave_relief_n.png"
    texture2 = null
    texture3 = "tex/sf_ground.png"
  }
]
}
