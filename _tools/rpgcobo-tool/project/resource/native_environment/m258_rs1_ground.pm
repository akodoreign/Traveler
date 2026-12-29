return {
modeldata = "m258_rs1_ground.mdl"
bnd = [8.0, 0.75, 8.0, 3.0, 0.25, 2.0]
material = [
  {
    name = "castle_rs1_lion_wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8700
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_rs1_lion_wood.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "castle_rs1_lion_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_lion_floor.png"
    texture1 = "tex/sf_floor1_n.png"
    texture2 = "tex/sf_floor1_s.png"
  }
]
}
