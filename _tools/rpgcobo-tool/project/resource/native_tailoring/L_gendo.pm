/// Registered multi-view reconstruction.
return {
modeldata = "L_gendo.mdl"
bnd = [0.000000,52.500000,0.000000,125.000000,112.500000,125.000000]
material = [
	{
        name = "main"
        tec = "pbr.basic"
        mtype = 0
        cullface = SK_OFF
        basecol = 0xffffffff
        rough = 1.000000
        metal = 1.000000
        mparam = 0xff000000
        texmap = 0x02030000
        texture0 = "cloth/gendo_capture_srgb.png"
        texture1 = "cloth/gendo_capture_n.png"
        texture2 = "cloth/gendo_capture_s.png"
    },
	{
        name = "second"
        tec = "pbr.basic"
        mtype = 0
        cullface = SK_OFF
        basecol = 0xffffffff
        rough = 1.000000
        metal = 1.000000
        mparam = 0xff000000
        texmap = 0x02030000
        texture0 = "cloth/gendo_capture_srgb.png"
        texture1 = "cloth/gendo_capture_n.png"
        texture2 = "cloth/gendo_capture_s.png"
    }
]
}
