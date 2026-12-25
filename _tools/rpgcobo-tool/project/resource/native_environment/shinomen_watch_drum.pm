return {
modeldata = "shinomen_watch_drum.mdl"
bnd = [0.0, 0.491, 0.0, 0.507, 0.499, 0.397]
material = [
  {
    name = "wood"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x02030000
    texture0 = "tex/nf_bark_lacquer_srgb.webp"
    texture1 = "tex/nf_bark_lacquer_normal.webp"
    texture2 = "tex/nf_bark_lacquer_matter.webp"
  }
  {
    name = "hide"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.75
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/nf_bark_hide_srgb.webp"
    texture1 = "tex/nf_bark_hide_normal.webp"
  }
]
}