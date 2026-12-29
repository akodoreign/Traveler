"""Kneel for the lord, hear the merchant and let him pass."""
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands


from math import sin, pi


def motions():
    """At the back of the hall, at the dais and on the walk past Rensei."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(325):
        kneel=1.-smooth(i,0,66) if i<70 else smooth(i,142,201) if 140<=i<210 else 0.
        bow=(smooth(i,70,98)-smooth(i,99,138)) if 70<=i<140 else 0.
        seat=i<210
        gesture=smooth(i,210,240)-smooth(i,243,266) if 210<=i<270 else 0.
        glance=smooth(i,270,292)-smooth(i,297,324) if i>=270 else 0.
        # Share the glance with the neck so the upper back clears the mantle.
        lean=.032+.477*bow+.114*sin(kneel*pi)+.102*glance
        world,goals={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            key=blend(b["keys"][2360 if seat else 2186],b["keys"][2186],kneel)
            incline={"spine":-lean,"head":-.082-.212*bow-.199*glance}.get(name,0.)
            turn={"head":.624*glance}.get(name,0.)
            if incline or turn:
                absolute=(local_matrix(key)@p)[:3,:3]
                spin=matrix(np.array([0.,0.,1.]),incline)@matrix(np.array([0.,1.,0.]),turn)
                rot=absolute@spin@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F" else -1
                if seat:
                    target=[15.+11.*bow-7.*kneel,21.+36.*kneel-9.*bow,(9.+5.*kneel)*side]
                elif side>0:
                    # Follow the front opening on the way out and back in.
                    tuck=1.2*4.*gesture*(1.-gesture)
                    target=[8.+22.*gesture,57.+24.*gesture,15.-9.*gesture-tuck]
                else:
                    target=[8.,57.,-15.]
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array(target),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
            world[b["id"]]=local_matrix(key)@p
    # Only Depura walks under this mantle. Retain the fine walking cycle
    # below the belt and keep both wrists at the opening above his swords.
    walk={b["name"]:b for b in load(PROJECT/"resource/native_chara/motion_short.mot")["parts"]}
    ids={b["name"]:i for i,b in enumerate(parts)}
    hips=rows[ids["pelvis"]]
    rest_spine=local_matrix(rows[ids["spine"]][210])@local_matrix(hips[210])
    for frame in range(64,128):
        for j,b in enumerate(parts):
            name=b["name"]
            track=walk[name]
            k=track["keys"][frame-track["start"]]
            idle=rows[j][210]
            if name.startswith(("pelvis","thigh","shin","foot","skirt")):
                key=blend(k,k,0.)
            elif name=="spine":
                # Counter the pelvic twist while retaining a little shoulder roll.
                aligned=rest_spine@np.linalg.inv(local_matrix(hips[-1]))
                stable=dict(idle,q=quaternion(aligned[:3,:3]/np.asarray(idle["s"])[:,None]))
                key=blend(stable,k,.10)
            else:
                key=blend(idle,k,.08)
            if rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
    return motion_bytes(parts,rows)


def cloak():
    """Depura's mantle, settled over L_kamishimo with NeDO/DAT at 9.81 m/s²."""
    import base64,hashlib,zlib
    from borders.mesh import Mesh
    from fallen_maps_props import line
    # Shoulder-space fixed point cloth. Rebuilds and repacks do not need a GPU.
    # Gravity trajectory a6109878011589a54cf6cd52f91ef4b6acdb41efcf2ab6ef9cf93c06614d89c2
    packed=(
        b"c-kGCb-)$H*T>K7?gatqE~Og;1O#c2Zj@FDK|tU~mvnb`H;AB=3QC8BqO^pxbm!fenRDLn^Zs*K_PNjA+4;<=@60onepgRu9{s8A"
        b"&^kJ!F4Ir+kNS%a(ZA{dou->=J6)qYYBfEe`)U@wqDN{3X?mi%lcS!hR+I#`2BlEXRB=iTo0Zb3=PEH}P%qRg$*5kcYmz~|R>vj1"
        b"daJfe8rWr$0(O!lf$b-*dZXHjp*O05yn+2#9>ErnoAg>`kn{9XC6eRxLdE$v*!#Sho~tXo9QH4s4tt1)(=)Y`d(cz0h1+0k8@Mh#"
        b"R;&0U*kzm-V_w8*VHYsr&U}6<k8%Ak>>@rP37^?137=ml3BNlBb_<V@r+8)`d9Ds}2iTMRsk~5^xrQW+p{%^bc#6QrB!|4hI5Ws="
        b"m0yxe!uUOTi+8d77VqVA!aKg=g!g^M3Ge=x6XxL&zrmb5<ky&=NBk0V^@J1V?KwYH+2{>F#(ajbpOEk))shm)L(F+fd7y?<CP`qC"
        b"TN1c@Ah*>HsvtMiA*w6?sx#C|E~#tOMb4>*G+0il*R+VXsnlvS{i+hFeY9Uibn5@P-=shA$>($$#4VjyyD6EvsJ^3&>R&aNa;j_i"
        b"t^(@1>Ovo=o2n_5R=3p0R8HMixv8T1PbH(u>W+FNRn>jGMOF1k9g#}vvDz%<VdqI1*kMu}_rI2c>Y-{ZIn@KqPeyz`kG!kysgxr0"
        b"pECTCZmCE7AKg%w_&i-x$N30dRlE2nx}rAnYPzhJ@(jADX7W(FpeAq^I;TePXLME#;>uXJeYp_cq9><^?GDPP)i?ZD60ZM|g!>02"
        b";WIx-!si!C!taiggy-~@f7C4gQWBnDAG5cSD@elk7Ln^1Lv~3RPfAG`o09(&i1J;P3e*zDe}f;Wa&nOq-s?0cyyG9R!{m2Rn=6Mn"
        b"VIKB#!kp~GC$Gu@{MH*e%y-ngbewNu4o~t8%;#CyCUl7t=J_UH#hgFnE13Vcd<iTZjB^jA!ubED_v9~i1H_N3=Tun^D@#pepGu~_"
        b"l3gl;x=2G*E%lT}tB;gYlT<#HPR&$lRerSq|1YPO<7ai%8hoy``c56BF6sxhiTbK-YBmj3zo@}9R_#`8X^Ps1RX0l=RE21sI;>LC"
        b"LiIaFzE~Ysmt~>)L+z6}>QA*sro&E@iMaDW8L3XFW-<_;DK9<n`CQTgznerpRR`27uBP^=Yg|J8s!s6x>Sy&cC&TxyW}kk*{QpNA"
        b"LF6Q@1*xBCh3dphX_;!xV`!0T%3bmOb+|Fc@(GuLt;AVrjw%nz^Hf>BD+$+s$b8)2DhZ#NFA1L?CJDdWQ4*e0UzX#Ur6l3`*=2(o"
        b"$w_20zV|IBjNvvXjOR2bjBP(BjPplM81o8F82=njc$Z0>@LnVNg!)Vd@t=6#KCqLdJ15LT7u??`Uvt9zbmpV#t#rfhrlMZFA9L8B"
        b"_hLSW@^1Adjpbj|AezPrbH0!h=6^kJfam_gYt$t=%FDp$5-(7WddxGxk9iXKrIk@&nqR(EHC0w{?X60xBC4gTqspjis)MSkK2YDP"
        b"hUz^vTeVS1)CSypNqbZmJo9hW3z7V)8lpDPJ*<iu^a|^tHyNylrsOy)R4GdAELR!nUD!xcIIFQ%lR4|ue({{|)G9G*y&8+SwnlYE"
        b"3|gt`!#9?z;_#xSDxDlri&cR4nXhi}Vl@kMI95$jJGi?VtCn+9HB?REk5nHulryVNsy9c}M*WYkQgih+@1xH^X9YD;4S6Ir0=xFq"
        b"5Hzd7mf+m5`B~w94!$mpR9@aE4OMYo0b7Ab!Perhq%kOeB285r&MVDSM~+Dw)rIeKNBH|6+!O0+3lCN^cpi^dD|r|vjO}Zl1MhCc"
        b"3o+*Myj1yIgjcCFl7rW&Vv>%(Q*|XNY-e#mXRH{z2J;ZND?s^`U5fd6YZs|dw4H}}Q#@OJNQq$^Qz}sFN!jpSQz<|9SL>(@cSX#t"
        b"!)?`hYRfIuW9r8Z!FMWrB7<7bWx#hY7g6QaInJw^s{c5j>Z#fyj?YoU5S<5MexFc#wMz+R;-X5UDk7WaP<d2xr+|7#<#S4^7gW)y"
        b"qW+}@&Zp`)wRZZbAE=8nUQMR~&UEz!4RfZciZsTVqO#LuT#HO~W~&=A!C9d8$Z*&t(%+eh*wxjUh@ADgGe&(P4V{rHpHy*%s>D*v"
        b"8K@p|dZ)KK#ewRI2>GvS2jAJNnyKlS!P;s#4?>LT$DgT!st*^#TI|P3RAxlrJCsR%!TV7WG~`8;R#oG^upe<lR0;(Vx6`YPpqx=9"
        b"L#)oA((!glxIaTuV<mKht;;o0H8kfOs35-NfHSG~@YeUidJ`8`-FO0*Qv<mZ*HmNq6Rfy7oENjbj^E*L)UW)=_Qjab*dgix@3Ui-"
        b"CtK`Pc=Sp;Q&p8Yb_U*evYnzv%4j=It&nf+NVQi6*x|@%gY7V7Wt1I?d7B7Zfo9--8(L}yswwonZKuAcUA7kd_k=B_F3?SzAO5Rt"
        b"R^{QHlEYU^b4W#0GrmvdF)Np;F}&dn^-yd1Z<+zWnonC0L)RnPK1KE&tWr7W=^Itbc}SnCPn|fGQN0|cvZxtOYCQ9MC!cynd%^l9"
        b"opf5NKk2ITty)TtopI_bdJS8Zv@=2FAlID?%8A?=cnfyss9)q2xX+S%&S=$NE<1x%3poLr<z$!BO=Xr1PDgn0ET=Upt3FO+b$}Z="
        b"HPt3A;*>+Z^o~<VjYG!Dss<x|B~|_5MIjC5c6i&NTncqYKYj=HE51hesR?hTyHpL)`z}_0E8NM;CFmg~1LY?a*;A<RlJIwO5BEpP"
        b"e^h~+%Pnfa1##Vq4d0_L`7eG*U+{8%0o$9II&p1&7apAxQDh{CHXl~q1zQ>sW}B^!YHgZrqz-cr`#Hwn+;&54_K6*=(#waSSz2<#"
        b"wvbF9I7pI%-6C<YDt3uAebpsVb^zuoDemW>G<Fc?Fe_|FDr~<}%c(q`f0*jn!pNJS+jQ{7K~^bJi|li(=-=!WDyXj6L-dhyP?=U&"
        b"d3Xu(YgL|2!?5aS&^pw?9Z`>DbOz97Rl%7~v(;D5k2FqAb`DclwaGb4b<|1cKPskPI00o*sod1?>%49eRBol*n(7MGaC;+qH+P4t"
        b"&eYZ&i+cNOcM3+^)19V_^a15d(gk*tv~tI&@lwwnsJcpdw>#ok0k?xHEa}`9Dw!y^4l0@Z&c~=`4?9KGPrTU4sa9}rCykoMwXo7g"
        b"aAxNP4MNp&9ej7AE*u5chiE*vL=+p!`PF{v!g1P1O;Mrkp{hI!wiM#_KFW#gd=Sx4(eL!go{)nicBSm4T-;B7rHWi#c2Xlwjq6r?"
        b"jdxQU{tg+SIrrhC^eI>2g!q__Z&6=<V4vZ8cUwc#d6s<_wOJSV)Ml<^6Jlj1`;j`!*3`$lJTM*59h@`0kR1=0{&?RVVA@00o1SW>"
        b"EHvHJR+(k~r%uUy(+_jC$|O+UXa*r8Z#R9^H+00*RKL+VQ%Ieo+a?KCabTWMK$+}CdPh~Z2PmuRWH(S@HPuc9<)3Uns--U54)m3Z"
        b"+m<v{rRC<xwH2L`6sq=4CG=7goX=^i+U|^`)#|b{pGK*~?t1!K6>)c?0{hH8g?f6ZdxO%bW$sJz=?~YZBlNGEM6IGnZf-S%&bU2Q"
        b"EjsRwP+90IxWACA?s)VIC%|{MY;ymnddp(Bi)tm~-Bzls^m6OMi(9$nRmj!dg6LE7xf#`Nw$3|<HK&}2=J0Anm9gB{xj;j>3fA7Y"
        b"oWj{oBT#X!qN&Js^Jq5rL0vM2E28@B3Xh%xUp_;#s1h%x*;Jf6(;Uje<!AxDwM0wkiajdx>9t)Vvyt<<%XBKwAITJI$RyLKB_HRR"
        b")Pkq;9NhT~HC;`9kG}))=k^!s$p`FV8qPEA8JfZ!>`hwCrR-DM#4+pB0lsEj)ZTkdHc(z;$}7#2O*2$NeL=jmd}X?-*7BM8T8)tE"
        b"xU*WynC^&jAA|2Lsf9I=l^TP470PC^prS5fB3e%aO&s0qL~{Y%>?*Sd-R$pXJt#jn(<qzDXnP`7SFw%J;e2CDQv(psjrw@K%}%J%"
        b"Y-V)B3!O)j-8tYqMF;lKNr&nxiCYl0Y7zGn`c^e@+rjtyxr3>!TIkM1X8X-uhyLoEyNCXy`|eqcA@1Izkz_%<Igytvp=<WuN8gvu"
        b"D}`8{&a0z-7RPI<rpR6QGu1`Ty3JH|`3+<X$V#`6N-7iFESQs?ZerA0jor7jk#o6sXf8ho*-5<5IRvIt5n+aM3uhUP<Xp})`0q0{"
        b"l;-g+R40ph6gtWATvzpiFQ>(whR94kz-|R>Vg81CQW`E#ec;7J1L#kCM0(RhyGVLa2JRwV=p!y6UsHYd(T6qTJ=~2x<B{mUYjQR2"
        b"kLM)i(Rk(+I}@vDqg{seHo$&Q6S<b%Nh>%DqUCN5%-?i}&zWoJaJHD&=xnE&<fy?qoBS%d)HD@UUMXan<J~ivPZ7;r(@;&9x4Nd<"
        b"DR1-#h<LAcDwT*L?Wxk_nP=3R(wg%$nhKi(w2G>m@96-2ZsyQ!8es;LQX9<|lv$lM6+qdTOkkATMyMRC*vB$jHMI}qfcn<{fnNWH"
        b"GhDJcF?Th3`aJGY`CV0W@1dXQ;Cj?sjdF9ri&wc7D3?0mHX}pV-T%=Adg)H0Eg-v^CXnatqPCRWJ4xjzy?2AsQd;j7J(2XDr;bWt"
        b"FOym?8Nq$1Xg4Rk_==keZ+gIe2eEpi8&Wcv<32(kINZHVhq<kLoK|u%_cxl%fwKu7dc;|T2sz7{NaOf(XAo%Sb2`I|U#jNdyIa+P"
        b"9g7GuiW{hU)Q;1^)&%9+R2r0PBlCVkb&-WDQUkgU%8hA1DA&jJBB@2mxvNyC5?oTMQY}!fhG@T=YrqcYnpA_Ua(!g>MBEzB{Ks~o"
        b"_Po{(K%djwj;0A*-A<=9oYgKyKjXu{p7AO3GbNGl%pa6O#+o~nSlSp3MWY0WXO#RVld2-g;pwgAna+wFeO;$Uz5Pft9Ru-4^jNI^"
        b"hf<Ma4pM1~na%V$r7-irI<px<8>x_K3$3b-sX=e4mni_hTVN6+#_l(_q@ucQjz~M@o1Gx|o}G)nxq<Bo|4r!@KyOpRZ3Km&u{%K4"
        b"sow5<L9gKMlqTwX_a7;wj=8TTrtZ5b5I2;UpLS3ZuPRNXcf2;#j*@x3sXWL|p!D$HrSw9wdt2$Wl=qI%ZmHv)p&3%#y8taFsdtv@"
        b"$$#z%sxC(n4T{Q-?p8`J3$a=r@i=!jD0g;8(^4+u_D7VqP8Y<+6HZI`?>whAD7SUW!h;Gr1&|Zps7&zXz0eV+@&wqP=qOSmx29Do"
        b"=wrS}$>7DyVY9$9lcOH3M5*a-P)<u*?O{ntr$IR>5vuD%l#fe`OO;u(2an#*iKsDr`5kbt#>uHHC*~}u<<8pz)S6c#D)!=Dwkjxp"
        b"VjG}$&1PHC34U!l(o_E3^daVDW)ej_z^ta1TnF4=b0M>zGK2DQXcjSZ3iI%<K1*N7L4A_O$=`Yp{UCSr_jC%Z=h1T^GXktV(}haG"
        b"Hl~)~UW!IgV)*Pv%4$UZp^wa6QL33aAq7-_^S#sq@yXH)#J`r=>Y=G3+f^o;8G27~_XZS~Pu-aOta`ddWQv*!;vLimx0igZ4!SeY"
        b"ZCrIX%QN!f>4zwhcT?uTYUv6uPEXZ9yeMU-lwNfTC6m{ZE=ftR8y%A7-cZ^kt-bLyR4QT(G?SFxXz+c2_+JT`x+fKoEpA7w{Dp1{"
        b"y3eECI>>7s-H&Mzf9MuNl#ZO7sI`7~(jr36ay;Dm+<7Zw;mh}-IJ`iNn+RY28;Zj?*j8Leot8?R0@X}WK1V0fuP%X2!QC-;Pi$p6"
        b"CwoEpysQT0({j)*mOs(2{!flcX8u@?NGYgTze^21%15OE`le%2hwJc3smLk#qEzKe_MSB3_4bu~!~Lz5(OlOip;esIrlUjr%De}C"
        b">X0c$4|p+r?I!m$ZRj#r1F1*+f$2r*C7&5Y<-{=~!TP)&M|EVo9!=fk7d?O$f^{eO#Xa4GE=r^;&>Kl)^1^rCHSbbcN@kwRm#}AL"
        b"Jf%0g<R>a<mZ2x8YDP+O^@V9KAF2@`+fuDF*`bA;G(Im;adVpYsiy8M{u_LMMIS#I#QPyWJ5pcma&t>wb;_+KO!wTja)CnkTUm!F"
        b"Jy-gZcDG0aV)qZp58}7r2dTZd+>(M`GWtX6d)aA^boYwTV(IFAh_|Tem89B;;YGmrnVW~o$lq=@$|>92G~~%5H!<DjQEnu=xxM>D"
        b"=5ulPmJH#z^N;l9gU$)*$J3lWpxM&-QHFAEXO#?x+B;VULVKDjUnQsppz{gxTru>{Qza*#qREmTUGroi<k#u)udPC}WV2N?8@=lh"
        b"nJ(K<eNC4CY;PGS?{Xy>Ed@9+?8oS##z;+6Ut^>eH|7c8o1SM&b-r#_NK@Wyzn4xt#QuztG_w0;5$8e8z6+Gk%PBr!?!eA7A=J#T"
        b"O;YHURZKd%%O9F-&?57g+*DFn7pBr+TAa$tde~;NO6RAsV4V?uaYo1Js65s$<OV$YiWo_04oWse?Dfbh@55WWP%iU7nM*}YQ#nGF"
        b"OeuLz%}hF|!+p&guB7IeGu%P_Y`*95>WUe|n^kxBW9W0^-1a<OEp{hxd-bFHJ(pF7+&?*`y5OR>0p&!phhDh3WHM|;X+y8v7E%hV"
        b"dr1mP>P?WRlG9r%=cJmq1>W$rcR+rUQQluNO$K{s<V$JnotDb-zW0Ze6W=`|#pEA%uVj{8?oVQPnY&4@!k1UbFQ7a}X7dN`BrtvB"
        b"jFA8Fey6|m;3-ZQ>B-HVFQhl;beiD)6ID|>fO2K2$0J}%a24dd9PHsb9hA?Cl9(65XI|L<A%Yx7gsmxyK)I%jvA;`os1-}4lAN{u"
        b"FeYQGNf~(byRb$1ESCZ6If&v_xjFVFs&ZDYidA&SHUQ;qwk5uIgl&&C*3@>xX!GJ3oA{X-F2C|_GhKG@RI^fk<S)$+vKN$pmjAev"
        b"*@K;o_sk(FB)&c&MdheIC52_NK8>+V#hu==Oz)AUvP*w2zsdzYAMxh79w`su(Ot!(ET$oRDxdif{`G;$EQ1iS4R1hIc8$-1@;=to"
        b"!z|-GYNGiTmFRl&Dfd=KO%Yy%`s%v<PR(*-(CyZ^g}J`k;Wpr0>WJHe1Ju$};1xIA4ZMc#xQDqH>gsD;9jxP=9XUFM1d`dyBiE&@"
        b"S62R#&%L^G2z*=14>I5DB%@@!*I7PA-0p<A%<r|A(jxBXQc!MVourV1Ze#4$tZ{3}IppPvn3?u&37LlKtDyAf*G?|P#=TBvsJ)Y%"
        b"6tK;l82l)wqxlO^e#!MwV?W~3JQOwumsd|YH7nRe{0BW|-!4Qwblvu%SNxN$291B5b+Fsh8<b!2bh}KR@<BUL9`IvZL+(JsN(GyZ"
        b"FY<p}m>2LZJh?R#>+(=S9&=5oTXAm2JFW0nJk}=02%FhdG6j?~%Tj)9pmXuh<^x&6V@*X_!7WW~*$K*x<R+Ii%_Iq`>(-K6Ug&m`"
        b"SN7^o*v*=*zm}3RSa*OgjMdHI7t3``%-(MOA^hdCeowBT0#7Wj;L%Sx4dpiHxHOeCzwwt;*(~R2RL_j!oz&X2=Nq706|rord5?>$"
        b"<tDJL)J}88j!_fbNp_Z6;BK)U)Oz<k^s}Gcw>GId?55+JbjmG(CtL*gDRj;43>E2~JA#X#ds=|nB$c;?AIJyZ5h#XDy^H*(4DufG"
        b"ep&4K*u&f4k@S-puyv%J$MB58o<YYF^8(H#58XHH%5nEO-{Xz$13tzR-Rr!T+qvg?JQs2Q;$G;aPCz66%{j>Jd4jWxzvQOQHg3f^"
        b"oQ+%$`#LN5Bj{j@I2Tsv5>5$ydj&gCsaAmRaazvz>;h!XleQ0S;FY#IeaC%3c|Es9zr2=*BL1%At#&Y|T(Pxf0mp4x*kt@K&*v<>"
        b"gl9p)`~vm^{JV%NqhDUjO?Z#pgz-$W+cCmc_BT{%`RqZS#E;Ag*lp%4>_~H+=W=s%pSOYXQ@+B*%}aJ9t%-A1L}QKpk6oHMy^Pl+"
        b"Sj)JsCq48V?3awycX=gZ_&NSf4(R=S3U&BK?60t%0Zk{98NfNInE8@xQ5EwE`n(3F053y_m6U&{?&cBnu#x7t&8X&^HMXkSV1`?0"
        b"Fm4?vuPfXhww~JL&a~OoP7r@Zhuo8xsXyKOb~!v+K@q;{X5lLI#4XMl$n|RSTgm5r!Plg&*PG8sPj3u%YUg=#_*dEPt>6W+!&?XS"
        b"f3~*<Ij^0!ii=AjZzUHJ&s)wJL3s)KmJ?Vlmw1yqn|CqR8)oJUcO(ylHZlZ!A2@@!E$?vpz@tVv-Jno3aK1)8l+|g+<*--R9J9Ye"
        b"HR0sY@td)>A7ZcKwbiJD@7rUr=Rx^P-er43_nZb_?g+jPuIt)k(vH8es{{(B9U?9Ggsmr^@?Dz|5jnCqkd2dIcc~ty<qljI@wyN<"
        b"<)Zw?ehwAvknMn<&#;{_wl8fD?!kp@U+&LO%s|*3W;n(_+Dzne+{(=4bzI%d<5OJ1EWrDwH%mB;JkcvK1H1HUWQcKkEflwQu%)Dx"
        b"UdEk4d<L}jae4%AmUX&2AC}*B3sirPbR~W%NlboDL3vDSD7GKNTfcxWU$^6^l{sWLQx~(&UZBBdoMoC|I@m&LwyA7eqt?n~JE3DL"
        b"3oqX4wzRJL)$M05gYtCyBb{(J;0b5leYQ2-f~Oax0NkPYd)nTYs$Ob*duJ~X*4uQi6#ovs)%Zs_>ec75vde40jb)}+mp?=#uLHjM"
        b"U~@ttsl`d<o?C+-@-eqMl%|btWnRx?-H&(_w{kz=j+_Izqb1*R3W4lqCm;5EzIAdSX4Z1Db6M<VWa4~$OQi&bpJ1Ot5l#(8#Z`K~"
        b"Wdq6xeff9F1eIz5Wk=`J6Z+=2sJ?P>J&ZjEe`t?Oc5Y$UNEV)IhoMUQ**26^e9mT-lu$7L<987a)^ZGy;cLWkYm4JfM(|G$)+cNh"
        b"uEg_gcI1mrHWy+`ahs3Z@k{tr2mZwrg&k)~b3gvVR76y$X{zu6RA1Hj0cVEyB}T-q1+sf}9rk3Bu8+$83*CsbNgZ968%k4MnZE_="
        b";=B|;&A~s*CjBmUNzduG_O`_J4QnL5`O{`Y-2U03r#H)Oclr!u=g?QCo865*x}m*8gG^DIR*g2vp@RS5-ZG8UHrJZ$YP*}&KBir6"
        b"DSMC(xb-kc$KCdrqjPS5TZ10D6K#6*$cxZP6!kXQ8`8!*U@yoR?=;l^P2LTAQ2z8DVeZa*FKvI><Grw-$Sm)%Edt7qY(B{gn?;oO"
        b"5Si^BR?9W`@?E<dzI@9rL|(pP`)~{QtZmNO-BY#!UvvJpb$Fxmr>({Vony8P*KmHf`8l0)0P}rM?Xj=y4)v=&YkNbpKVzW{*i)c<"
        b"$nFQ_!}j}xH?ULj1}AMNR9}DDQs|^GKd6b1*=lyJ9I=D!2-$B}+s3jRzm;8nwdd?T<lb9$9qOz{@Yo&pKTzIjjn#Ia&BTA$L$(kv"
        b"w7=VO+}WP6HLz+<+J>mH|FVri`Lt~U%9rfdpnStl<{IX<-GPXG$6n=3=ALDKsUO&PLHQA`C+TO%_O0|Qn?x$;7q*;K#81DLCi-7H"
        b"RsN^{vfs%pjj`eL>+C=BpPpr(q8=M*lTm)t!<Iyi-O{$8My8q_N?)47b}e-?sqIPXZ(c!<8DlO$1>fW@H6N?Z?k~{7x437_KlHPE"
        b"ABxLfSDP_()J<XA&;|E>`yst?i`&GM*{ft9p_XoFuSs98y}c+)y<YZ=9Px%?BsabBs9bM*lWcc6jO)s%!A99a(%u_k^GE@2xJ{3|"
        b"Jj_P?*d1ao@+o%^W?(y_#|)nAcDG&O%N;RS?_+h<<{M5sTNS?ir7g`voYpok*L7Ohw4BZP40HZiHMW=Sc2(CNwS81QdkntZ#O|^o"
        b"eP%b<qtwjKLG{(j4n$u5+%~kI(3ds~e7TK%$NniTY%#lDJ_G$x(%4S3O{Bj44wUQLU+rB^c;;GY9%pSQu7UMa40j$`-!`@}K5CoU"
        b"3_Q=a#CST|&+Uis<u7ez)Yxr7d>i6qUF7Ai7Q4Tuw}rZH`XiI)Hv{c?PHP6+fS>50sNH_iBW%cH^cee$o9Ic_axp#G7L-DIEUNgA"
        b"HFhSYx$c4LVX*$f?vxF>j{RFs>yPXmcys|PlFej<VqM0>;DdF+v<tHHbu%55kC|U+sQJO%rD<laNrQ;p6guk~w+j^UjqXTuh_<<N"
        b"%p&^DU5h^cnER8dOIO@OCJ!{~Q^ul#`q$i-7TzOsLneFLT$P`_ckFrj*Gpsf$!jmOT_DfBEVhfB^wQgkvfN7v%3Zv7Z7wP1C9`Ru"
        b"fF-d$KX((^3w+V_>=xebikZYSUEh4gU%Jmtea`DXL4>>OJT|3}mmiv3JjS_)T-3z*&xp<A+<;F!Q<u##`0_ckANzLyn61dm*US>+"
        b"<r`)iYKj|X2q@pitPh}j<|A91?i*!Y`p>*If5{D#)ozq)=2JUbE@SQ+%SAICk>;XVYH#yD<~zHRPn+M6gHIvj73TBiihXIXniuwf"
        b"y=4d$`W=%JdHDhA*+TZADaQBBLsNk_nJ1<ue`{Ww&$+SDW&~n2+4cOsaqVe-*CetyIi!<VM}E}F?Q8y4r?&UGmd=Fh_jNY=o@B&z"
        b"eaWL!As$xJF*{${Yu{{@+4`<I4v#)>uE||}+`N@k<~NfOUGpYWhCVS%ObcphCYzzu)eMB{Hq^8;XK9M5XN2aviA+Yd#LWcmYuqAc"
        b"EB)YBFcaukx2|c2h~3<jM@H^oGDF?!ZhWX%1Iz>I=8Zx3zsj2p_4K5-%v_Wg-a4~Syx2xFSB&?a=_D7tRp=+ydy7qB>E$gjIi-|0"
        b"&!mC^HV2jFTXzO}f*bBsvzZUO6U=y??+!O@xsyA<)Z(IUKU0REIsHry-tF`;DbO$f&lua<>4qw@kki?mvoBOTv&ZgIt<8`2TlJ+`"
        b"j6J`OW{ef;Y<k&0VLL!y?t&aO1hr=lTMvE4Lz4*iZ<{mH(ImB-qyysINNH!j!o0RKeQXBUk@h+|-I;a?I-%9}OH|6+kas^fN8!z#"
        b"%w<H2Z_GnG-u5t|ZEky;cQ}{rV>0ti)7up1b*2w;?*Q{HDAzG#P>U5Z6U`dVVy2o?95XY_E554d7|Uz*Li2=s>Sg98m)GmeBTl8i"
        b"hqe*Z8%<S7sn?k9Qa~>@Go-Gb0sV5A9uAfId)?Dqf^OEyJi~rRYp7zmO+!<VDwwLKHhpS7G~MWHliSRqZ%ry_;ZqFjXEfE_t+7|<"
        b"o`6Qa!o8wb(kAzw9tg@Wp|qWJBV7y`*)^#syO+$ok%nFx^GJqy+08@w#VZWIzU7sILgU5CnZ1%WR>91YcX0icT=$Bb3bMs3U<%1V"
        b"FOSI~<-A;=oYs5ayyeKv3d(ofjG+97n;HtuQa3SXrn@V;3YT)NE(BGCbsA`2MvI;01p29M=e*Td><7+E{kwgm9_X!huli3fwIkF$"
        b"J<fito*}}y>V<A?Pti+V8@op@^~ZJ;z12x=BYFcrc!!?qGv*w+nGl-ABV7X3*CSom)`D$?Nb^W{u~+zk9%Se9Z9T=d;+uMz&B6EZ"
        b"UAOIXeD5~<Mqjcct&hCg#75fK?AGX%e8oh%Ag?r9SLNQuHEp16zH5eZK9k0*<qRexv_{t1%nLrRbC`e^>%8U;chZH;B`&T@ncM8@"
        b"3MQGnjVhS3VxqE`!!){tnJA@o0kclJ>P*nU7V3AQvHh++_?oY^_Rw3s((h4e^FWtJS9MK)jvDNY9)(K#fZj$^&31jA#=3oUMAO`1"
        b"`WP*Br|22<y*pQTrakTwT@7{DDxDh{d4qn3ih4ijSLlhh>8GficSC_Y=^fWk#P|Nz|4N3~8U35&gq<d7Vt=9Uzvms&<z%P#tIjXO"
        b"y`S{^hy&YoO3C1D(Q!8J_xe0)uyuMfpLCb&vAn{aqg!)tcd{<e<=ja+7yHf>odkPQlXTq9b;jvC_A6(!K5a`n!}MMoSAF$&cE9SO"
        b"=inShZ{)g<71RamsiC@oJxxP(dApK^A%jhzQ95p#&~SYKn&SYy-&~OX`k~n@1N8gomj~&Rwz>?|)ocn}H?jZl06b?l|4$D_CD=_*"
        b"M?Kv~ueCSqQ2m?z!Hz;rG|Z0GH<9fp=+`!@ouuDElpl{VFM+MVJ<JT<lB=3U=!f!}m3jjxuhVBa)SL8k{#$R;FL{psMPK31^&b5f"
        b"=hw&dCHAA!=$`LIXLS*IgzHvfqmz1syr+-omC_8K--rHs6V$Sw^?H3v9_kfZV~1;zPK({i+3?4jX0mRG8f=vAjT*b3UQN?YSN%5)"
        b"cMIx=G{r5hchWMqydFV6x>a=xI_%carLoUgTW3ahTpw$uve!tzMa9(=cAeK+`|#q9`ne>Fb=8+8AMDRkB-U9^kSwwGx{W;bn(H#M"
        b"*Q=-Vp$@O9v!iCKu9Hg^uQIxScFX-g<x=_w{?je0$MZ@zr*6f4+>E*`mv=Mh>>N6ow2R$}45&TlJ8ATF+sR3(PuLHgr1}>dDAFtJ"
        b"0To7*>?p-iA6s4}(h0p_68#A%zoSdz6h$(f-cF+w`nLI$lIX37a7u4ShEe(oqM)l&K>PA^Zd(PmxJ?FI4ONn(o7tJHqyO2@F!y6^"
        b"R+eayy=If>ZFZAQ36CCPQzNQ0u<21FXSNwI&hsWM#=Ho&EGTCK<r*eGR&P=Bf&P&*n$r3Lztt7=BR;OH=?6Sj*VbpanQo+i=N!6?"
        b"KE=<XPWmlhiMr|>l3*Li<LGPMUy|wedZAR+&GfI*SJ&5n$!c9kUz1C^23WAJs*}=trULx2yeX@zLhUT6zoLHl_SvAE6Z>6*-J8)R"
        b"n&jSzHqc7<any@`a-T+Z=`Z(LR2Uk_izqGj6JJCQHSu0W8j9uX$jYx?0Q=Tc`lV!#x%#4%jw!uG%EW9m3LYJgTA&hp7=4IJ`&yJo"
        b"CV7{lEK<umA0?Idyi?IDChtUaj_<mMqaV>v?T#kGmw${}b6<CD^buEZ*F;&cC$%mjKI*KAo`CZ5=rSlTjgHz<&irVb4b{|Wfjy+g"
        b"N28$OO^&+S3Tk%L2);Zos%X#A+^CS<N(&>$&ZfoDY4aJ)iPo4DG$mRO%2T7i%m$emu^Aw<qD-JXGb(74;<~Io$1|e3sQM>FU)iQS"
        b"HX3X*^OR_oy=v!2n?ZR=bP$x6NB`LRc6Id7X0mG{w&%>sC^IOpjLKp+YGd>{*Ec^$Q=nk)i+%#-BhdwZp-)Et@nL-~y2j)6mFOrp"
        b")VHHOoLN7^^}Q&H9`WgjbUHa1DP0w;mF^~(>u9DF)32kSq^*7$osb#&NpwYy=||CX>{CC8TuN!~MOmPU-HpmXC%GLpM-}pKGzNM3"
        b"QnZQsyYr$yXrenmT7>FrQPh!ky9=W#bje*1<)H{aO+~rAxsgX5yg6XK05(Q{dh>B7acoKST8hD5kZQ37(PpU<n;i|4g0V@_XA*fs"
        b"q7rh#>lx*Q&e<i(Bn`Zd(L0jc`!agTuGa#T@3~E)t$f_AjoDb?mdDKWbxUBDD!LzF#<Wucvv<rX7Co{HoI=q>P|hD62IXAQkD#0}"
        b"nhVOQqoFu4nLcW7E2`{KEgMtsgVZI;5oNQ#Ql99AnGd_)G^6a%0+W)`M@vz^WQYzT*JZ^|`$@JaIVfk1a)NTU=mUF}vqV+xbWRhs"
        b"2IZ7dKj<JCqUrGEoY6+R+2)V-gL0whoULbzMfYq*`#}`hv!+Ot344x3qVn9=l!-cU6H`5!!ylRY(JoGBKE?Y!(ru!Dd5``oI?Ka#"
        b"H}I{g`$juBwH_7i<LlA%=obGT&5M%A{%B!TM*fTzNA2YSt|v)0Ju})O4fWLMs0`QBqKmRqPmdl$|C|AjQ)UMIF_)Pc6@&6QGirbu"
        b"Y+5u33fQ!0InLnKj`q_yw?>4sez2d@LAPp@P*+!sa#74H7p0~WUg;<a_3}Q9lG1vwc$A#}^-AD6W2{sZm-4Za(Ld5KRwUXabz^x!"
        b"xnwLWC_AxtLHVpFVNO}-`C$fW=Di9NLFarNzTm{(o$vxbaIb|s;LGR38Hm_N!*<-y-5r+aO75>=R-7XEEfjmg*%dyr3!NR|KlW>9"
        b"Yk0_(b~c4Sfbz<44k#}UzXj!GVLMP>7uK+e)pubDoX6T2rhvNhLwLh1hTVofV{JIiq^70eTu@#f?lfy;O?cPzm9?P<%4@<bpu9FL"
        b"Y|rrOuskR)30vAvd12TGlvjjPLHYaeJNWX}aIgK=?g-D=x^`!H$7Zm*!Vr{y3A6B0vooy5gUrFO8#gn5hfBD$xfJf^<mN_r3iaH>"
        b"@C@(Jufn6;Pe<W)uAtp$6DQVbqMdv$$`M`R-=cz%Bio~*(Fd|ODjv0w%dlf5xh@Pps;mn}N2Hf70?*p0KZqX4SzR)U&_S1mKV~xJ"
        b"qJmV`RETO(ds7jSd90}t&7&@E82&<|-Iw7+TJJs$TR;i97nVa^eLc*L?&(sPo+@}}!_+jy`zuUKJG|pz272Hf4bxDb*s)Mc?bxC4"
        b"inNOD4u6zpvF+gqsSsNqHkahF`C%!!>P-xD$!c!|D7W<ngK|l)Pxz8kcwNJb{KRb^?nGX08O{aey5ZNLTq&%|mE8(q4rZr9sQ6Fk"
        b"<M6Rv?34~K+RjeN@GvMB`G3l}!nyXK${G%{qt*LiM^Mfe*2JmGLScUUhzf^{b2-JrQ)UGf4cC}flqVc#(o(i?y16Xxhg-~Q$rD~R"
        b"eI##au=}1TOpm;rH!OsRoja_Ayqqm;g}j_O?2Ejd6O^yoBH;!oY9+!wcCalSp0>4ZIZ#e#KMpk_cG)l|YV420`aIOs2nT@jr{OA`"
        b"ANV}n!=C9B9_LHCC-{D+2Zz6L7d<B2$RFrw;aU!(rQtR{8g0hP-yHoCT3#3J2@A`X=wR3q(fe>XQb->NH_C^w2c@Gv8lJ=M)t}*g"
        b"#O*U-2yOggn1WK7>tTK<pLfDf=nL~O>`tT2i*P2jch`qoX@t8t97Er^v%+TBp_l;5FWjMFJ}6y%!)#R3`zFjx6TA*#cG~Z?4s+03"
        b"uX&h-O2j@39cmV95Z;hZu}{Js(k@mm#NK<XNZ493#j=DS$$c+bm`8r_98mtoi-MR`@LmNkIlcEFxXdrzo55}<VE+V*c(r>h=)wKn"
        b"-9c@x;_eFaF~P?8r1Nv|%r0@Z2A6FYXLE4GmT@)&TR?efFdx;|{9rgJFA6$h2WC}J#im#5g3R^}tq-0;71$W;H*07^FyFMM<-u^1"
        b"p5_M=(fKV5zB8+2d2r73mKDJpQyJH(pgXPz@<Xjz7F4pccz)2@HsiTLKTuv0OatZhK?3E?!5%21TZ7ZKmi;NX3(CI)VlSAVgF?L4"
        b"><U`&aC0~qfrx!3SPRwb-(VN2>pQ_dKB->>zw#2TgCDuIj)f~wccl)O@#83GxS4lFCBxIaJgO9iJU^-#7Le6Z{jeFLcjIulyn)?-"
        b"4*JvZ0QNOnhi7Gu{tA@$>h7TYpY9LJ@0bywR>VvSt6~3QR@fE$Q_I4s)W&TReow>PYT*d<P^H7q=(L+JERXX)nZv@A(@P%ap~jwq"
        b"U(fRVpaA{hJq-$xirowFS8uV~K@w^oyByq=-m$-eUD7>vFqkM!W7~tak~_8{C@-(P89{#RT#OAeN`G%?;NjdzA5ebJ>k?eyz-^0n"
        b"Kj(fHEW<8yjR1Q)Zn>ZlD3=b3f^w-K8UN*!2=I3%PLbfM?dlW=j)HQoAffuo6fA%*rv~M5Dt*w_)>herQuck7Gf0X(nOwnDbD8o6"
        b"TX5<wS1{RpPMLy%(27z8W1!fj4OWA4=HR61C0Vc@D&smSC}#=sfO4jw0y?QQK`V4pDTBT?8)pm>d^r~=Z?pwKd7v#EoCW3L!9!3k"
        b"86@IMresix*PGHoJ051L24lFcX%wvH?51_Fg`et9!FJxSdk33&x*mr6_4TA+KBv+1f(3jv+7N8ujnS{cNmPDEgE&u&P6c^oUUVt="
        b"RCYwyf}!#-x*4pK?D}r7UmEG>!CCBOM8SReNhbp3f3aFpkTUOsaz0Z8l$)7yA<oU2+Tmns=GtH_4RId@Lus>nIrxmuyT^k{IPJ45"
        b"C_x3i?}H-L%3B%~rN!V?lFoxyDS9_HBq&U^WBr0u)IIi1@K}b%z6kL5AhAZlH2ES{Dd;FgV}*mtV!bRuK~&l)KzW4c1+FymBL4;F"
        b"^Pc-x&`;g-_e1Br;;-a&?w|f39^mftn}hOiK2Bk|zxt^``Dfn;<*oir`;D{NKVd&|*8AISq?Y*e?GZKC|JF`c3;h<hv0CNlw*}QY"
        b"KQf8c2LCT}oxbx|nT@p0A8Ed%B|bDNn&XdvMmXPJ2FgqQ-$8kqf6r9HwTFnk%zq!0m-yxE9G>U51m)R&0_DYi0_Ao7cc8q<-v`QD"
        b"{0j-b>_0<Z-svaj%Vwuv9+Y?c9g&xh`eUGq{Npcyc75Alhm8Cb_9q?TO-Jd(AX`bN4W_fFa|Sq*6@3WqOQM>=aUK<Y7QE&mQQIK5"
        b"OpLk)P2{_%SMaUei24O<B&{BTd9JA^1ZQNVo*Ueg&3bhZLJiv%q#&&i2Kgu_Vn{V=Vr~VUX^43pOrpl_#$W|~>&^`Zqf;IoG(&aW"
        b"6Q6OtFM^M#xYqzo+j*6OGPK4k5tOHEUY?)=rH^F+@g}h}K?WKSOBB46@v*=^EF)tN{n?1#m;5g1st)_rB~fg<Uj+KedOs8TsU^N6"
        b"ExlR(GcM+h^DlAC8{+Tdt8Pz!6>o6c`a^l3+thCZ$_@Q;pxnUEz<)b+d;`kW{X3vs**^)&<@_DisAB$HdrTGZ`{OT>iues}OI6y>"
        b"YD=ne{!^Tb{n+1cZc}-GzS%@&{Xsb4TGa1hvQl1uh`BBW{6(Prfq%gCl;Zv^Q2xLdC{M-lgbQ5EF9XU2{N}a==k@!5a#4R8s;{#C"
        b"Mnvq&{y{|S>i!j5$JX}Wpp&ZSr-SxY&#!`$_Ko~b+{d)>NASm{n?Hw>m_cBDNssXt^F}?(p9jrlxj&st>P`McbmPDJQ~6MI(q9fQ"
        b"zUd#~{?T)ILC+}ibIPzN7BrIOQSxAr{1c@KR-t#!8tjI?T_8AxU5qk_qU&_cAiycI=AismcLwF`W^hoI8k#A=*HFM#1{0})+a_3y"
        b"uDM1qkhZ!dg623a@Lo^@Co_`;6{!sTt~_=29{H8%d+(}Wo$h*n`_<?@5G+frW4rxqG$OXekIRhMO8=NljLr1tOOM!azq?e7b@gka"
        b"25aFL!(L=PP@d&g@d@f#Y5xhA@e29>a5C?Ge-Gbu(}ME%uImruL2f+$C0BJ{#w&vIi+C1Lei9eE%()l8XS+GK<A2$5&eix1G!JLu"
        b"v+SShkNE%WeD!zy6Wdl@il?$=)z$bdlU7}e{|s&ZdVIS1fv&{+nD%rk-UVmuj>QLJr{$0MJXBw2;(I{(Z2T$|_cL*AlHxieD4&Uc"
        b"2+DuNKLh1s@!rtBPQ|C$>-OLHCe+xs;zv+p-;G~KC-pcUK^1ux&kSFF9<PS#>s7o1R1t{}#y&+#e+ny;&7Z}mbpd}SuheD0w7dSq"
        b"AI}AJ6Mr;6joO0suBZ=I!q{kne~`b4=KD{%W3<|TPx?ha_zh%!^ou`0PDOkC<xp*Y_jgHIea=4#h2*yXpRCZYF#jjC8@vlWH+_&7"
        b"=Ku=^RnRq82s+UK(=?bs_1tv9eE72U`_m5hf!_i>)H%NnrSJ}bX$5Z!nEuaO?$@C0-VEG->W%ViQ@+>$zan*rb@y}7gjhR2k_EBG"
        b"{vTjn#a|?SW5xWQQazU0uLET}kzZV{cwsy<`l;t};m+Qj_(QJXU5cOORNi0l-=Jn6h_B!u+^zB9JlI_mZ_Cx(<?$-)xXa?%KzUJI"
        b"@p5NQ{J!n(%!r?~<(-M~tyVe1;#2J@H89@AE>T0`6>u72Ts)Djq$b5Lnhda;%>$YoA8&r7@$nv}0}Y9HG})<dysx<_1LCvLNezqd"
        b"Lc|^szXZy|<31>lh^GbRVe#UiJRsiGw&cE`{2mX9Plv)eA^rpU<>~Qb=$B{5Z$lMX7`LFjB%T#{d1<^VI;oXdrCrPq@xENd?2V6M"
        b"t^bHm<P-X0d;%}jcjIHZqkbJ9fgLEqs=gDY@W=9xQ7(T0e;a*-$kr~Z<v-%q(Wibk=@xzI*OTc{XTP5uk9zn^M52NIPf}8k_m5-u"
        b"d7gh0=L6UKZ{&#H<tL>l`cFSM&hg&xD^o4=+V4nxP10aID4+J{ATRIo`_V7%8owpob!YhXaf*HjXjb#S0oi_DE8N-T)%BtHd*yLm"
        b"G*;ZNLfvBd{5&)RG_5R;CB^ER7YpM{WKis0ybn68Gx7SUwD-k7lpEf*coytJZiqAY@Rr8!b5(Cf{4^@<vGHB#ng_*~^A@)=C=YR4"
        b"$J^m=rka7W>wXr87deeVd4*FKzTCs98UMppa4KWAJ*QNBqCKmM#yj9IflJ0q+iz5bxHZ*OmG~)>8FsCCNLAw_LAfHlxC51pw*}=w"
        b"@&92bttfnat$YZ7?<J+<7eKjG{52?-Ml`s<AI6K>xm+aP1iKZ5;=SzqToROT+Dh>sp<~yGpRhx1o%nyC+$he7*q?&(1@mdV611-t"
        b"@z(s6=@{?91x)|=5U84?<0GMW%>db1dRcrZwChdq^h|nJd=TocWARbEA^JByk9$Wi;=8#;ME-ql8oldhk*}hR@RSKr4!^e?j`I5p"
        b"B#cV<TcCqg@sD8tqOpHf=Ii$UOPmnv>%T(}KtCs?HcQ}xpO`KFS2#Cv)E`Ix2WRT)uK"
    )
    buf=zlib.decompress(base64.b85decode(packed))
    if hashlib.sha256(buf).hexdigest()!="5f5234096cfd878a5bcc01cf85c59f697e11ef1af6f0e370715120084acbfeb7":
        raise ValueError("Corrupt mantle bake")
    cloth=np.frombuffer(buf,dtype="<i2").reshape(36,81,3).astype(float)/4096.
    # Interpolate the binding directly on the simulated weave. Shared
    # vertices give the soft silk continuous normals across the folds.
    r,c=cloth.shape[:2]
    base=np.arange((r-1)*c).reshape(-1,c)[:,:-1].ravel()
    tri=np.stack([base,base+c,base+1,base+c,base+c+1,base+1],1).reshape(-1,3)
    xyz=cloth.reshape(-1,3)
    uv=np.full((len(xyz),2),.5)
    g=Mesh()
    y,x=np.indices((r,c))
    edge=np.minimum(x,c-1-x)
    tone=np.clip(1.0+.052*np.cos(np.pi*x/4.)-.16*(1.-y/(r-1.)),.68,1.12)
    ink=(40,25,39)
    copper=(108,53,43)
    gold=(161,112,59)
    for lining in (False,True):
        colors=np.empty_like(cloth)
        colors[:]=(79,37,38) if lining else (70,43,54)
        colors[(y<3)|(edge<=3)|(y>=r-4)]=ink
        colors[(edge==2)|(y==r-3)]=copper
        colors[(edge==1)|(y==r-2)|(y==1)]=gold
        colors[(y==r-3)&(x%5==0)]=(184,134,71)
        # precise() scales each material buffer in-place. Give the lining
        # independent storage so the outer layer is scaled exactly once.
        g.tris("ink",xyz.copy(),tri[:,::-1] if lining else tri,uv,(colors*tone[:,:,None]).reshape(-1,3))
    # Tack both ends of the cord to the bound edge, just inside the shoulder points.
    clasp=(0.,-.054,.147)
    for i in (1,c-2):
        a=cloth[7,i]
        b=(a[0]*.56,-.029,.142)
        line(g,a,b,.0044,gold)
        line(g,b,clasp,.0044,gold)
        line(g,cloth[6,i],cloth[8,i],.006,gold)
    line(g,(0.,-.054,.140),(0.,-.054,.153),.014,gold)
    line(g,(0.,-.054,.153),(0.,-.054,.157),.007,(87,37,33))
    return g


def build(root):
    from court_frames import save
    from payroll_props import precise
    save(root,"depura_cloak",precise(cloak()))
    write(root/"lion_dismissal.mot",motions())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
