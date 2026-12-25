return {
modeldata = "coastal_entrance.mdl"
bnd = [48.25, 3.5464999675750732, 17.25, 4.342998504638672, 3.5464999675750732, 4.343000411987305]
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
    texture0 = "tex/cliff.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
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
    texture0 = "tex/coastal_tunnel_interior.png"
    texture1 = "tex/coastal_tunnel_interior_sfn.png"
    texture2 = "tex/coastal_tunnel_interior_sfs.png"
  }
]
}
