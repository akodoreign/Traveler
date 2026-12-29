return {
modeldata = "m446_thunder_exterior.mdl"
bnd = [31.466869354248047, 2.340942859649658, 11.5, 31.466869354248047, 0.5147662162780762, 11.5]
material = [
  {
    name = "m446_thunder_ground"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/m446_thunder_ground.png"
    texture1 = "tex/m446_thunder_ground_sfn.png"
    texture2 = "tex/m446_thunder_ground_sfs.png"
  }
  {
    name = "thunder_wood_warm"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/thunder_wood_warm.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "thunder_cliff"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/thunder_cliff.png"
    texture1 = "tex/sf_rock1_n.png"
    texture2 = "tex/sf_rock1_s.png"
  }
]
}
