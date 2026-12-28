/// Registered multi-view reconstruction.
return {
modeldata = "mawashi_gohei.mdl"
bnd = [0.000000,52.500000,0.000000,125.000000,112.500000,125.000000]
material = [
	{
        name = "Ring_cotton"
        tec = "pbr.basic"
        mtype = 0
        basecol = 0xffffffff
        rough = 1.000000
        metal = 1.000000
        mparam = 0xff000000
        texmap = 0x00020300
        texture0 = "cloth/mawashi_gohei_cloth_srgb.png"
        texture1 = "cloth/mawashi_gohei_cloth_n.png"
        texture2 = "cloth/mawashi_gohei_cloth_s.png"
    },
	{
        name = "Gohei_athlete"
        tec = "pbr.basic"
        mtype = 2
        basecol = 0xffffffff
        rough = 1.000000
        metal = 1.000000
        mparam = 0xf26f4fff
        texmap = 0x00020307
        texture0 = "cloth/mawashi_gohei_skin_srgb.png"
        texture1 = "cloth/mawashi_gohei_skin_n.png"
        texture2 = "cloth/mawashi_gohei_skin_s.png"
    }
]
}
