return {
modeldata = "m319_cm_ground_rim.mdl"
bnd = [45.0, 20.0, 6.559804916381836, 81.0, 20.0, 30.559804916381836]
material = [
  {
    name = "m319_silt_grade"
    tec = "pbr.fringeground"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m319_silt_grade.png"
    texture1 = "tex/m319_silt_grade_sfn.png"
    texture2 = "tex/m319_silt_grade_sfs.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "dark"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tortoise_cave_recess.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "thatch"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/clay_city_straw.png"
    texture1 = "tex/sf_tatami0t_n.png"
    texture2 = "tex/sf_tatami0t_s.png"
    texture3 = "tex/sf_ground.png"
  }
]
}
