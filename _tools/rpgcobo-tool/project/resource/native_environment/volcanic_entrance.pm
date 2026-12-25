return {
modeldata = "volcanic_entrance.mdl"
bnd = [55.25, 3.5464999675750732, 16.75, 4.342998504638672, 3.5464999675750732, 4.343000411987305]
material = [
  {
    name = "rock"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/furnace_basalt.png"
    texture1 = "tex/sf_rock2_n.png"
    texture2 = "tex/sf_rock2_s.png"
  }
  {
    name = "interior"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/volcanic_tunnel_interior.png"
    texture1 = "tex/sf_rock4_n.png"
    texture2 = "tex/sf_rock4_s.png"
  }
]
}
