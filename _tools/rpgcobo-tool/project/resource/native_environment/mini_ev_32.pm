return {
modeldata = "mini_ev_32.mdl"
bnd = [0.015000000596046448, 0.029999999329447746, 0.0, 0.2850000262260437, 0.029247837141156197, 0.029999999329447746]
material = [
  {
    name = "dark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_dark.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
  }
  {
    name = "steel"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.3000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_steel.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "crimson"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/mini_crimson.png"
    texture1 = null
    texture2 = null
  }
]
}
