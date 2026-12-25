return {
modeldata = "coast_lantern.mdl"
bnd = [0.0, 0.6840000152587891, 0.0, 0.3050000071525574, 0.6840000152587891, 0.3050000071525574]
material = [
  {
    name = "stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/cliff.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
  {
    name = "glow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.5100
    metal = 0.0
    mparam = 0xff160000
    texmap = 0
    texture0 = "tex/lantern_flame.png"
    texture1 = null
    texture2 = null
  }
]
}
