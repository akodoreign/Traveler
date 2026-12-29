/// tools/loom.py
return {
modeldata = "L_grandmother.mdl"
bnd = [0.000000,52.500000,0.000000,125.000000,112.500000,125.000000]

material = [
	{
		name = "main"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030000
		texture0 = "cloth/t_granny_1_srgb.png"
		texture1 = "cloth/arrow8w_n.png"
		texture2 = "cloth/arrow8w0_s.png"
	}
	{
		name = "second"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030000
		texture0 = "cloth/t_granny_2_srgb.png"
		texture1 = "cloth/check14w_n.png"
		texture2 = "cloth/check14w0_s.png"
	}
	{
		name = "fixed"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 0.720000
		metal = 0.000000
		mparam = 0xff000000
		texmap = 0x00000000
		texture0 = null
		texture1 = null
		texture2 = null
	}
]
}
