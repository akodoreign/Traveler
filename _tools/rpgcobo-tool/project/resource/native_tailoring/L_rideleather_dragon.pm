/// tools/loom.py
return {
modeldata = "L_rideleather.mdl"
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
		texture0 = "cloth/dragon_1_srgb.png"
		texture1 = "cloth/cloud2s_n.png"
		texture2 = "cloth/cloud2s0_s.png"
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
		texture0 = "cloth/dragon_4_srgb.png"
		texture1 = "cloth/stripe12s_n.png"
		texture2 = "cloth/stripe12s0_s.png"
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
	{
		name = "lacquer"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0x034112ff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
	{
		name = "second_lacquer"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0x935a11ff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
	{
		name = "lacing"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xceb75aff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
	{
		name = "metal"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xce7a11ff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
	{
		name = "undyed"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
]
}
