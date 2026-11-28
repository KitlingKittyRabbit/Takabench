"""Compose individual stems into the two near-field bouquets."""
from pathlib import Path
import random

from fg_paint import (ART, DEFS, GREENS, OUT, add, at, bell, bez, blend, bud,
                      end, fern, flower, fmt, group, leaf, leaf_to, line,
                      make_curve, normal, path, point, scale, spire, stem,
                      sub, tangent, unit)


def side_branch(parent, t, c1, c2, tip, width, green='teal'):
    twig = (bez(parent,t), c1,c2,tip)
    stem(twig,width,green)
    return twig


def attached(parent,t,tip,width,green,kind='lance',bow=0,flip=1):
    leaf_to(bez(parent,t),tip,width,green,kind,bow,flip)


def compound(parent,t,tip,span,green,seed,bow=0):
    fern(bez(parent,t),tip,span,green,seed,bow)


def fan(root, tips, green):
    for tip,width,bow,flip in tips:
        leaf_to(root,tip,width,green,bow=bow,flip=flip)


def thin_beds():
    group(name='inclined-meadow-leaves')
    # The small sprays near the middle sit well below the figure's feet.
    for curve,span,col,seed,kind,count in (
        (((-32,1293),(-2,1193),(-12,1115),(-4,1031)),30,'blue',21,'lance',7),
        (((57,1292),(83,1207),(21,1155),(35,1074)),27,'sage',22,'lance',8),
        (((185,1300),(145,1255),(161,1182),(149,1152)),32,'sage',23,'tooth',6),
        (((233,1303),(263,1268),(312,1242),(348,1202)),22,'sage',24,'tooth',5),
        (((294,1302),(327,1276),(369,1257),(397,1219)),12,'reed',25,'lance',6),
        (((705,1290),(690,1261),(652,1250),(634,1215)),19,'sage',26,'lance',6),
        (((788,1295),(783,1244),(766,1214),(764,1174)),19,'sage',27,'tooth',4),
        (((873,1279),(846,1213),(852,1185),(830,1147)),29,'blue',28,'tooth',6),
        (((1028,1296),(1017,1217),(1086,1150),(1090,1084)),34,'sage',29,'lance',7),
        (((1058,1261),(1035,1183),(1011,1110),(1023,1048)),27,'blue',30,'lance',6),
    ):
        spire(curve,span,col,seed,kind,count)
    # A few bowed blades sweep far out from each hillock and cross by their tips.
    fan((63,1320), [((-20,1096),9,-22,-1),((37,1119),9.8,-17,1),((90,1091),6,25,-1),((133,1181),10,-10,1)],'blue')
    fan((176,1304), [((125,1158),9,-14,-1),((203,1150),6,12,1),((277,1202),7,16,1)],'sage')
    fan((879,1310), [((796,1170),8,-22,-1),((871,1131),6,25,1),((998,1114),9.8,-14,1)],'blue')
    fan((1039,1309), [((975,1140),13,8,-1),((1026,1107),8,15,-1),((1110,1081),10,-18,1)],'sage')
    end()


def bluebells_left():
    group(name='left-harebells')
    cane=((-23,1192),(38,1076),(-10,920),(84,802))
    stem(cane,3.5,'sage',1.05)
    tip=side_branch(cane,.988,(87,794),(95,792),(93,785),1.2,'sage')
    bud(93,785,10,-9,'lilac','sage')
    for t,c1,c2,attach,size,angle,mirror in (
        (.977,(80,797),(70,788),(66,795),16,17,True),
        (.913,(74,814),(98,799),(100,807),19,-17,False),
        (.825,(58,839),(41,817),(36,830),22,19,True),
        (.732,(55,853),(77,834),(78,848),25,-16,False),
        (.624,(35,882),(22,850),(13,866),22,14,True),
    ):
        side_branch(cane,t,c1,c2,attach,1.55,'sage')
        bell(*attach,size,angle,mirror)
    for t,tip,width,sw in ((.19,(-9,1028),5,-4),(.34,(54,979),4.8,5),(.50,(2,934),4.4,-6),(.64,(57,884),3.7,4),(.79,(33,849),2.7,-3),(.885,(86,822),2.3,2)):
        attached(cane,t,tip,width,'sage',bow=sw,flip=1 if sw>0 else -1)
    end()


def roses_high_and_wild():
    group(name='high-cosmos-and-buds')
    left=((-37,1260),(73,1124),(-7,1001),(36,918))
    stem(left,4.3,'bottle',1.52)
    twig=side_branch(left,.73,(18,957),(1,912),(4,888),2.00,'bottle')
    bud(4,888,19,-18,'peony','bottle')
    compound(left,.49,(82,982),19,'teal',36,6)
    compound(left,.70,(-15,959),16,'bottle',37,-3)
    compound(left,.81,(56,936),12,'reed',38,4)
    flower(36,917,42,'peony',.28,15,52,cup=.59)
    right=((1040,1269),(986,1150),(1027,974),(913,856))
    stem(right,4.2,'reed',1.38)
    twig=side_branch(right,.76,(934,923),(906,906),(875,884),2.15,'reed')
    bud(875,884,16,-31,'peach','reed')
    compound(right,.46,(1044,1005),18,'sage',200,-5)
    compound(right,.64,(938,966),27,'reed',201,7)
    compound(right,.78,(978,901),15,'reed',202,-6)
    attached(twig,.64,(887,880),2.3,'reed',bow=3)
    flower(911,855,35,'peach',.34,-13,206,cup=.54)
    end()


def bluebells_right():
    group(name='right-harebells')
    cane=((1103,1258),(1063,1117),(980,1048),(1024,906))
    stem(cane,3.5,'blue',1.1)
    side_branch(cane,.989,(1025,894),(1038,889),(1038,895),1.2,'sage')
    bell(1038,895,17,-11)
    side_branch(cane,.931,(1020,911),(1008,900),(1003,907),1.32,'blue')
    bell(1003,907,22,14,True)
    side_branch(cane,.826,(1014,951),(1036,914),(1040,927),1.66,'blue')
    bell(1040,927,25,-9)
    side_branch(cane,.74,(1011,969),(998,945),(989,952),1.55,'blue')
    bell(989,952,23,23,True)
    side_branch(cane,.978,(1026,899),(1022,891),(1021,881),1.05,'sage')
    bud(1021,881,9,5,'lilac','sage')
    for t,tip,w,b in ((.28,(1025,1093),5,-3),(.40,(1060,1062),5,4),(.58,(994,999),4.4,-5),(.70,(1031,967),3.8,4),(.81,(999,938),2.6,-3),(.90,(1033,915),2.1,2)):
        attached(cane,t,tip,w,'blue',bow=b,flip=1 if b>0 else -1)
    end()


def sunny_stems():
    group(name='reaching-buttercups')
    a=((63,1270),(113,1141),(98,1042),(159,957))
    stem(a,3.45,'bottle',1.0)
    tw=side_branch(a,.68,(141,1010),(178,992),(190,941),2.1,'reed')
    tw2=side_branch(tw,.62,(178,965),(167,947),(166,932),1.34,'reed')
    bud(166,932,11,-17,'gold','reed')
    for t,tip,w,b in ((.25,(132,1125),17,6),(.41,(76,1065),16,-5),(.57,(148,1034),12,5),(.76,(116,982),8,-3)):
        attached(a,t,tip,w,'bottle','palm',b,1 if b>0 else -1)
    attached(tw,.52,(190,958),5.2,'reed','palm',3)
    flower(159,957,22,'gold',.67,-18,83,'butter',.24)
    flower(190,941,16,'gold',.48,15,84,'butter',.31)
    r=((987,1267),(943,1168),(883,1068),(844,993))
    stem(r,3.5,'bottle',1.28)
    tr=side_branch(r,.69,(873,1049),(894,1004),(882,977),2.2,'bottle')
    side_branch(tr,.67,(884,1001),(868,991),(864,970),1.5,'reed')
    bud(864,970,12,-17,'gold','reed')
    for t,tip,w,b in ((.26,(938,1128),19,4),(.42,(881,1110),19,-7),(.62,(900,1041),12,4),(.80,(831,1026),9,-2)):
        attached(r,t,tip,w,'teal','palm',b,1 if b>0 else -1)
    attached(tr,.48,(896,1006),7,'reed','palm',2)
    flower(882,977,16.5,'gold',.65,12,87,'butter',.30)
    flower(844,993,22,'gold',.62,24,88,'butter',.26)
    end()


def daisies_outer():
    group(name='outer-whites')
    outer=((-47,1241),(13,1158),(7,1086),(0,1030))
    stem(outer,3.1,'teal',1.15)
    t=side_branch(outer,.61,(9,1098),(41,1066),(52,1028),2.1,'teal')
    attached(t,.57,(53,1048),6,'teal','tooth',3)
    attached(outer,.67,(-13,1060),6,'teal','tooth',-3)
    flower(52,1028,16,'ivory',.47,-9,94,'daisy',.20)
    flower(-2,1030,29,'ivory',.68,18,93,'daisy',.13)
    # An outward-facing bloom peeks back into the frame above the large roses.
    outer_r=((1102,1268),(1048,1160),(1065,1077),(1050,1001))
    stem(outer_r,4,'teal',1.43)
    tr=side_branch(outer_r,.74,(1066,1048),(1081,1023),(1083,995),2.2,'teal')
    bud(1083,995,17,19,'mauve','teal')
    compound(outer_r,.52,(1028,1074),18,'teal',255,-4)
    flower(1050,999,41,'mauve',.42,21,254,cup=.43)
    end()


def daisies_middle():
    group(name='middle-marguerites')
    left=((83,1310),(129,1227),(202,1191),(231,1102))
    stem(left,4.45,'teal',1.37)
    tw=side_branch(left,.59,(170,1175),(183,1162),(184,1141),2.4,'teal')
    tw2=side_branch(left,.79,(225,1147),(246,1112),(246,1080),1.9,'reed')
    bud(246,1080,11,-11,'ivory','reed')
    for t,d,w,b in ((.22,(154,1215),12,5),(.43,(150,1178),12,-5),(.65,(229,1154),9,3),(.78,(196,1129),6,-4)):
        attached(left,t,d,w,'teal','tooth',b,1 if b>0 else -1)
    attached(tw,.58,(168,1155),5,'bottle','tooth',-3)
    flower(184,1141,20,'ivory',.52,15,111,'daisy',.16)
    flower(231,1101,38,'ivory',.69,-18,113,'daisy',.11)
    right=((970,1303),(935,1221),(844,1197),(808,1118))
    stem(right,4.30,'blue',1.6)
    tw=side_branch(right,.61,(870,1175),(848,1153),(856,1128),2.25,'blue')
    bud(856,1128,13,23,'ivory','blue')
    for t,d,w,b in ((.31,(890,1228),13,-5),(.47,(892,1184),10,4),(.66,(824,1166),8,-4),(.81,(834,1136),7,4)):
        attached(right,t,d,w,'blue','tooth',b,1 if b>0 else -1)
    flower(808,1117,38,'ivory',.64,24,253,'daisy',.13)
    end()


def basal_greens():
    group(name='basal-blue-green-leaves')
    # Each broad shape is a leaf with both its margins visible. The gaps at the
    # base remain transparent between the two sloping masses.
    rng=random.Random(696)
    for xbase,tend,reach in ((-33,1,190),(9,-1,162),(43,1,128),(83,1,167),(121,-1,126),(162,1,119),(205,1,112),(253,-1,90),(288,1,68),(328,1,54),
                              (721,-1,63),(758,1,68),(795,-1,86),(837,-1,103),(874,1,123),(919,-1,116),(948,1,136),(991,-1,151),(1038,1,178),(1072,-1,160),(1103,-1,187)):
        origin=(xbase, rng.uniform(1292,1327))
        for j in range(4):
            sway=rng.uniform(-.77,1.23)*reach*(tend if j%2==0 else -tend)
            height=rng.uniform(.57,1.04)*reach
            tip=(xbase+sway,origin[1]-height)
            col=rng.choice(('spruce','spruce','teal','bottle','blue'))
            width=rng.uniform(9,19)*(reach/160)**.50
            leaf_to(origin,tip,width,col,bow=rng.uniform(-20,20),flip=rng.choice((-1,1)))
    # Taller leaves give the corners irregular, recognisable silhouettes.
    for curve,span,col,seed,kind,count in (
        (((-22,1300),(-22,1216),(32,1196),(22,1126)),32,'bottle',220,'tooth',7),
        (((105,1307),(140,1259),(108,1195),(114,1156)),41,'blue',221,'lance',7),
        (((195,1312),(192,1272),(159,1239),(158,1197)),37,'teal',222,'palm',6),
        (((264,1305),(251,1262),(281,1229),(275,1201)),29,'bottle',223,'tooth',7),
        (((782,1305),(785,1267),(809,1220),(793,1189)),27,'teal',226,'tooth',7),
        (((917,1314),(889,1274),(905,1227),(872,1190)),40,'spruce',227,'palm',6),
        (((1049,1306),(1006,1249),(994,1217),(1005,1169)),39,'teal',228,'lance',7),
        (((1097,1289),(1067,1227),(1084,1158),(1067,1124)),30,'blue',229,'lance',6),
    ):
        spire(curve,span,col,seed,kind,count)
    end()


def principal_corollas():
    group(name='cosmos-on-arch-stems')
    left=((18,1312),(56,1243),(151,1158),(115,1079))
    stem(left,6.45,'teal',2.1)
    sprout=side_branch(left,.64,(108,1152),(83,1136),(80,1109),2.65,'teal')
    bud(80,1109,18,-29,'lilac','teal')
    compound(left,.29,(145,1197),25,'teal',307,7)
    compound(left,.53,(63,1143),27,'bottle',308,-7)
    compound(left,.68,(164,1118),20,'teal',309,8)
    flower(114,1077,71,'lilac',.77,-19,311,cup=.15)
    right=((1069,1311),(1024,1241),(939,1204),(965,1121))
    stem(right,6.8,'teal',2.3)
    twig=side_branch(right,.52,(1008,1211),(1043,1159),(1045,1118),3.4,'bottle')
    bud(1045,1118,22,8,'peony','bottle')
    compound(right,.28,(963,1219),36,'teal',312,-10)
    compound(right,.57,(1026,1177),33,'bottle',313,6)
    compound(right,.77,(913,1152),24,'teal',314,-6)
    flower(964,1120,76,'peony',.64,19,315,cup=.19)
    end()


def lower_side_flowers():
    group(name='diagonal-side-cups')
    left=((137,1311),(169,1262),(269,1246),(292,1178))
    stem(left,5.5,'bottle',1.9)
    twig=side_branch(left,.65,(255,1232),(337,1204),(343,1169),2.95,'teal')
    bud(343,1169,15,16,'rose','teal')
    compound(twig,.37,(280,1185),17,'teal',412,-3)
    compound(left,.29,(168,1229),28,'bottle',413,-7)
    compound(left,.57,(292,1223),23,'teal',414,5)
    flower(292,1177,54,'rose',.30,-19,417,cup=.57)
    right=((922,1312),(888,1257),(805,1255),(774,1191))
    stem(right,4.9,'teal',1.83)
    twig=side_branch(right,.71,(804,1226),(747,1204),(729,1172),2.7,'teal')
    bud(729,1172,14,-22,'mauve','teal')
    compound(right,.34,(861,1240),24,'teal',418,-5)
    compound(right,.60,(833,1188),20,'blue',419,6)
    flower(774,1190,40,'mauve',.37,20,424,cup=.54)
    end()


def small_inward_flowers():
    group(name='flowers-toward-the-hem')
    left=((239,1311),(263,1258),(333,1246),(358,1198))
    stem(left,3.4,'teal',1.16)
    t=side_branch(left,.60,(312,1241),(315,1242),(320,1216),2.0,'teal')
    bud(320,1216,10,13,'gold','teal')
    for u,d,w,b in ((.28,(278,1238),12,-5),(.54,(331,1245),10,5),(.76,(332,1207),7,-4)):
        attached(left,u,d,w,'teal','palm',b,1 if b>0 else -1)
    flower(358,1198,18,'gold',.66,-13,522,'butter',.24)
    right=((915,1326),(887,1247),(897,1228),(879,1164))
    stem(right,3.6,'bottle',1.22)
    t=side_branch(right,.57,(895,1219),(922,1196),(923,1179),2.2,'teal')
    flower(923,1179,13,'gold',.60,-25,525,'butter',.32)
    attached(right,.72,(860,1177),7.5,'teal','palm',-3)
    attached(t,.39,(917,1197),5.5,'bottle','palm',2)
    flower(879,1164,23,'gold',.72,17,527,'butter',.21)
    # Two tiny flowers share the clear air underneath the feet. Their curves
    # taper into the negative space rather than drawing a line across it.
    l=((345,1297),(373,1272),(435,1275),(456,1238))
    stem(l,2.6,'sage',.78)
    attached(l,.48,(416,1250),4.9,'sage','tooth',-2)
    attached(l,.66,(443,1260),3.8,'sage','lance',2)
    flower(456,1238,12,'ivory',.61,-19,533,'daisy',.18)
    r=((720,1294),(697,1272),(655,1271),(645,1234))
    stem(r,2.65,'sage',.83)
    attached(r,.39,(683,1250),5,'sage','palm',3)
    attached(r,.65,(645,1252),5,'sage','palm',-2)
    flower(645,1234,10,'gold',.64,23,534,'butter',.23)
    # A low, ivory daisy is caught between darker near-field leaves on the left.
    s=((127,1306),(147,1283),(177,1282),(187,1244))
    stem(s,3.7,'bottle',1.2)
    attached(s,.43,(152,1253),7.5,'bottle','tooth',-2)
    flower(187,1244,37,'ivory',.72,15,535,'daisy',.18)
    s=((951,1307),(951,1275),(936,1258),(910,1236))
    stem(s,3.5,'teal',1.26)
    attached(s,.48,(925,1255),7,'teal','tooth',-3)
    flower(910,1235,31,'ivory',.52,-22,537,'daisy',.13)
    end()


def large_margins():
    group(name='cropped-corner-cosmos')
    left=((-19,1338),(12,1298),(3,1275),(11,1256))
    stem(left,7.9,'spruce',2.42)
    right=((1112,1342),(1067,1308),(1083,1271),(1076,1249))
    stem(right,8,'spruce',2.52)
    flower(10,1254,108,'peach',.78,16,615,cup=.12)
    flower(1075,1247,106,'mauve',.80,-23,616,cup=.145)
    end()


def front_seagrass():
    group(name='near-leaf-contours')
    # Limited overlaps help the very large edge blooms sit within the planting.
    for curve,span,col,seed,kind,count in (
        (((63,1318),(94,1293),(106,1254),(139,1239)),20,'teal',707,'lance',5),
        (((123,1320),(135,1295),(116,1263),(120,1238)),14,'bottle',708,'tooth',5),
        (((255,1301),(263,1263),(232,1242),(239,1208)),21,'teal',709,'lance',6),
        (((833,1322),(850,1295),(853,1254),(840,1228)),22,'teal',712,'tooth',6),
        (((997,1314),(971,1279),(977,1249),(960,1226)),23,'blue',713,'lance',6),
    ):
        spire(curve,span,col,seed,kind,count)
    fan((31,1301),[((-15,1214),6,8,-1),((57,1250),7,3,1)],'spruce')
    fan((162,1305),[((107,1244),9.2,-9,-1),((167,1250),4.8,7,1),((229,1262),8,5,1)],'bottle')
    fan((292,1308),[((271,1245),6.1,7,-1),((379,1257),8,10,1),((365,1278),5.4,3,1)],'teal')
    fan((348,1311),[((451,1269),6.4,12,1),((401,1269),5.1,-6,-1)],'sage')
    fan((707,1306),[((617,1268),6,-9,-1),((657,1251),5.0,7,1)],'sage')
    fan((799,1304),[((744,1253),5.8,-7,-1),((711,1266),6.4,-4,-1),((819,1246),5.3,5,1)],'teal')
    fan((951,1307),[((916,1258),7,-8,-1),((984,1249),7,6,1)],'spruce')
    fan((1092,1312),[((1030,1249),6.0,-7,-1),((1097,1235),9.2,7,1)],'bottle')
    end()


def draw():
    ART.append('<g id="fg-planting" stroke-linecap="round" stroke-linejoin="round">')
    thin_beds()
    bluebells_left()
    roses_high_and_wild()
    bluebells_right()
    sunny_stems()
    daisies_outer()
    basal_greens()
    daisies_middle()
    principal_corollas()
    lower_side_flowers()
    small_inward_flowers()
    large_margins()
    front_seagrass()
    end()
    document = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<svg xmlns="http://www.w3.org/2000/svg" id="fg-foreground" width="1080" height="1280" viewBox="0 0 1080 1280" stroke-linecap="round" stroke-linejoin="round">',
                '<defs>', *DEFS, '</defs>', *ART, '</svg>']
    (OUT/'foreground.svg').write_text('\n'.join(document)+'\n',encoding='utf-8')


if __name__ == '__main__':
    draw()
