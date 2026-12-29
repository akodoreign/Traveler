return {
modeldata = "bdp_house.mdl"
bnd = [0.0, 2.1934, -0.2378, 3.5393, 2.3935, 2.8101]
material = [
  {
    name = "roof"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/bdr_roof_ronin.png"
    texture1 = "tex/hf_roof_n.webp"
    texture2 = "tex/hf_roof_s.webp"
  }
  {
    name = "ridge"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/bdr_ridge_ronin.png"
    texture1 = "tex/hf_ridge_n.webp"
    texture2 = "tex/hf_ridge_s.webp"
  }
  {
    name = "plaster"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_plaster.png"
    texture1 = "tex/sf_plaster0_n.png"
    texture2 = "tex/sf_plaster0_s.png"
  }
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_wood.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
  }
  {
    name = "stone"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_stone.png"
    texture1 = "tex/sf_sett0_n.png"
    texture2 = "tex/sf_sett0_s.png"
  }
  {
    name = "paper"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_paper.png"
    texture1 = "tex/castle_rs1_ronin_paper_sfn.png"
    texture2 = "tex/castle_rs1_ronin_paper_sfs.png"
  }
  {
    name = "accent"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_ronin_accent.png"
    texture1 = "tex/castle_rs1_ronin_accent_sfn.png"
    texture2 = "tex/castle_rs1_ronin_accent_sfs.png"
  }
]
}
