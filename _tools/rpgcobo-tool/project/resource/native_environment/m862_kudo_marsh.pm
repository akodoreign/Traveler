return {
modeldata = "m862_kudo_marsh.mdl"
bnd = [31.999998092651367, 0.25, 31.999998092651367, 32.01899719238281, 0.26899999380111694, 32.01899719238281]
material = [
  {
    name = "river_silt"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/kudo_silt.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
  {
    name = "marsh_mud"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/kudo_marsh_mud.png"
    texture1 = "tex/sf_earth1_n.png"
    texture2 = "tex/sf_earth1_s.png"
  }
]
}
