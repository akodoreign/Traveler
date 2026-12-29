return {
modeldata = "kabuki_act_mirror.mdl"
bnd = [0.0, 1.621500015258789, 1.7604999542236328, 8.3149995803833, 1.560499906539917, 0.890500009059906]
material = [
  {
    name = "mirror_flat"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/kabuki_mirror_flat_paint.png"
    texture1 = "tex/kabuki_mirror_flat_paint_sfn.png"
    texture2 = "tex/kabuki_mirror_flat_paint_sfs.png"
  }
  {
    name = "frame"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tea_rail.png"
    texture1 = "tex/sf_wood2t_n.png"
    texture2 = "tex/sf_wood2t_s.png"
  }
  {
    name = "mirror"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.7600
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/kabuki_bronze_mirror.png"
    texture1 = null
    texture2 = null
  }
  {
    name = "lacquer"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/kabuki_lacquer.png"
    texture1 = "tex/sf_lacquer0_n.png"
    texture2 = "tex/sf_lacquer0_s.png"
  }
  {
    name = "jade"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/kabuki_jade.png"
    texture1 = "tex/sf_lacquer2_n.png"
    texture2 = "tex/sf_lacquer2_s.png"
  }
  {
    name = "mat"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/tea_tatami.png"
    texture1 = "tex/sf_tatami1t_n.png"
    texture2 = "tex/sf_tatami1t_s.png"
  }
]
}
