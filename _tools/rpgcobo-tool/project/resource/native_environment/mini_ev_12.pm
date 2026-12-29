return {
modeldata = "mini_ev_12.mdl"
bnd = [0.0, 0.1550000011920929, 0.0, 0.2199999988079071, 0.1550000011920929, 0.21448414027690887]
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
  {
    name = "track"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/mini_track.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
  }
]
}
