return {
modeldata = "bdr_keep_below_0.mdl"
bnd = [26.0, 4.4478, 20.5, 39.3247, 5.0478, 29.5]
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
    texture0 = "tex/bdr_roof_scorpion.png"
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
    texture0 = "tex/bdr_ridge_scorpion.png"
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
    texture0 = "tex/castle_rs1_scorpion_plaster.png"
    texture1 = "tex/sf_plaster1_n.png"
    texture2 = "tex/sf_plaster1_s.png"
  }
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.8
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/castle_rs1_scorpion_wood.png"
    texture1 = null
    texture2 = null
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
    texture0 = "tex/castle_rs1_scorpion_stone.png"
    texture1 = "tex/sf_sett1_n.png"
    texture2 = "tex/sf_sett1_s.png"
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
    texture0 = "tex/castle_rs1_scorpion_paper.png"
    texture1 = "tex/castle_rs1_scorpion_paper_sfn.png"
    texture2 = "tex/castle_rs1_scorpion_paper_sfs.png"
  }
  {
    name = "gold"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/bdr_gold.png"
    texture1 = "tex/hf_gold_n.webp"
    texture2 = "tex/hf_gold_s.webp"
  }
  {
    name = "gravel"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_snow.png"
    texture1 = "tex/sf_snow0_n.png"
    texture2 = "tex/sf_snow0_s.png"
  }
]
}
