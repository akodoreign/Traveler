/// Hiruma Natsuko, field Sumai. Native 4K cotton weave.
return {
modeldata = "mawashi_hiruma.mdl"
bnd = [0.0,52.5,0.0,125.0,112.5,125.0]
material = [
    {
        name = "Crab_cotton"
        tec = "pbr.basic"
        mtype = 0
        cullface = SK_OFF
        basecol = 0xffffffff
        rough = 1.0
        metal = 1.0
        mparam = 0xff000000
        texmap = 0x02030000
        texture0 = "tex/crab/mawashi_hiruma.png"
        texture1 = "tex/crab/mawashi_hiruma_n.png"
        texture2 = "tex/crab/mawashi_hiruma_s.png"
    }
    {
        name = "Hiruma_athlete"
        tec = "pbr.basic"
        mtype = 2
        basecol = 0xffffffff
        rough = 1.0
        metal = 1.0
        mparam = 0xf26f4fdc
        texmap = 0x00020300
        texture0 = "tex/crab/hiruma_skin_srgb.png"
        texture1 = "tex/crab/hiruma_skin_n.png"
        texture2 = "tex/crab/hiruma_skin_s.png"
    }
]
}
