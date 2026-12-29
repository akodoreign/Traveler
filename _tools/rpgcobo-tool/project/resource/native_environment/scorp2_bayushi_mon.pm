return {
modeldata = "scorp2_bayushi_mon.mdl"
bnd = [0.0, 1.0499999523162842, 0.0, 1.1799999475479126, 1.0499999523162842, 0.12999999523162842]
material = [
  {
    name = "frame"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/scorp2_town_wood.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
  }
  {
    name = "beam"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/scorp2_town_accent.png"
    texture1 = "tex/sf_lacquer1_n.png"
    texture2 = "tex/sf_lacquer1_s.png"
  }
  {
    name = "mon"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.4500
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/scorp2_bayushi_mon.png"
    texture1 = null
    texture2 = null
  }
]
}
