return {
modeldata = "m432_white_snow_keep_rim.mdl"
bnd = [40.5, 7.697598457336426, 12.5, 40.5, 6.797494888305664, 12.5]
material = [
  {
    name = "m432_white_snow_terrain"
    tec = "pbr.fringeground"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m432_white_snow_terrain.png"
    texture1 = "tex/m432_white_snow_terrain_sfn.png"
    texture2 = "tex/m432_white_snow_terrain_sfs.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "wkeep_stone_cold"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/wkeep_stone_cold.png"
    texture1 = "tex/sf_rock1_n.png"
    texture2 = "tex/sf_rock1_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "wkeep_stone_black"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/wkeep_stone_black.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
    texture3 = "tex/sf_ground.png"
  }
]
}
