return {
modeldata = "sumai_sign_4.mdl"
bnd = [0.0, 0.699999988079071, 0.0, 0.550000011920929, 0.699999988079071, 0.029999999329447746]
material = [
  {
    name = "straw"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/sumai_straw.png"
    texture1 = "tex/sf_tatami1t_n.png"
    texture2 = "tex/sf_tatami1t_s.png"
  }
  {
    name = "sign"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/sumai_sign_4.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "white"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/sumai_white.png"
    texture1 = null
    texture2 = null
  }
]
}
