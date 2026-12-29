return {
modeldata = "field_seams_m175.mdl"
bnd = [34.0, 2.01855, 14.25, 34.025, 0.025, 14.275]
material = [
  {
    name = "waste_earth"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/waste_earth_story_palette_dried_lit.png"
    texture1 = "tex/sf_earth1_n.png"
    texture2 = "tex/sf_earth1_s.png"
  }
  {
    name = "ochre_ash"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/shadowlands_ochre_ash_story_palette.png"
    texture1 = "tex/sf_sand0_n.png"
    texture2 = "tex/sf_sand0_s.png"
  }
  {
    name = "waste_ash"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/waste_ash_story_palette.png"
    texture1 = "tex/sf_sand1_n.png"
    texture2 = "tex/sf_sand1_s.png"
  }
]
}
