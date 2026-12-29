return {
modeldata = "wls_prop_bar.mdl"
bnd = [0.0, 0.82, 0.0, 1.435, 0.82, 0.365]
material = [
  {
    name = "wls_prop_bar"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/wls_prop_bar.png"
    texture1 = "tex/wls_prop_bar_sfn.png"
    texture2 = "tex/wls_prop_bar_sfs.png"
  }
]
}
