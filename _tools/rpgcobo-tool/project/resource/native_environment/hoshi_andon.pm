return {
modeldata = "hoshi_andon.mdl"
bnd = [0.0, 0.30000001192092896, 0.0, 0.19499999284744263, 0.30000001192092896, 0.19499999284744263]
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
    texture0 = "tex/storehouse_frame.png"
    texture1 = "tex/sf_wood2_n.png"
    texture2 = "tex/sf_wood2_s.png"
  }
  {
    name = "glow"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff160000
    texmap = 0x00020300
    texture0 = "tex/andon_paper.png"
    texture1 = "tex/andon_paper_sfn.png"
    texture2 = "tex/andon_paper_sfs.png"
  }
]
}
