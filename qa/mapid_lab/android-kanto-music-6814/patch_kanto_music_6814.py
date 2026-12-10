#!/usr/bin/env python3
"""Restore the overworld music manifest only in the owned disposable 6814 QA copy.
No game is downloaded, no save is opened, and no original installer is edited.
The file is generated from the pinned project tables; verify ownership and
the immutable existing track bytes before writing it.
"""
import argparse
from contextlib import contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import stat

REV = "bf0ba3ce38888d381897adfa879c25f0c51b615b"
SESSION_FINGERPRINT = "c47aa36a2f8a3893736b57bc19389bb379d3ff3290979dba10647b29a414c503"
NONCE_FINGERPRINT = "d13a21b183a54206e6c02fc22fa81b17133dcb714d987e0c791cca7171909bff"
CACHE = ".cache/BlueMapID-Android-Integrado-build"
CHANNEL = "android-mapid-integrated-compile"
VERIFY_CHANNEL = "android-mapid-hoenn-manual-candidate"
PREFIX = "BlueMapID-Android-Verify-"
COMPILE = "BlueMapID-Android-Compile-"
READY = "Data/blue-mapid-android-manual-candidate-ready.json"
STAMP = "Data/blue-mapid-hoenn-android-candidate.json"
OUTPUT = "Data/blue-mapid-android-integrated-compile-outputs.json"
SOURCE = "Data/blue-mapid-android-integrated-source-manifest.json"
OWNER = "Data/blue-mapid-android-integrated-compile-owner.json"
REMAP = "Data/blue-kanto-install.json"
MANIFEST_NAME = "blue-kanto-music.txt"
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
RD = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
HEX = re.compile(r"[0-9a-f]{64}\Z")
FIXED = frozenset(("Data/Map2000.rxdata", "Data/Map2001.rxdata", "Data/Map2004.rxdata",
    "Data/MapInfos.rxdata", "Data/PluginScripts.rxdata", "Data/map_metadata.dat",
    "Data/map_connections.dat", "Graphics/Characters/NPC_RSE_Mom.png",
    "Graphics/Characters/Object_Ball.png", "mkxp.json"))

MAPPING = {"5":276,"6":277,"7":278,"8":279,"9":280,"10":281,"11":282,"12":283,"13":284,"14":285,"15":286,"16":287,"17":288,"18":289,"19":290,"20":291,"21":292,"22":293,"23":294,"24":295,"25":296,"26":297,"27":298,"28":299,"29":300,"30":301,"31":302,"32":303,"33":304,"34":305,"36":306,"37":307,"38":308,"39":309,"40":310,"41":311,"42":312,"43":313,"44":314,"45":315,"46":316,"47":317,"48":318,"53":319,"54":320,"55":321,"56":322,"57":323,"58":324,"59":325,"60":326,"61":327,"62":328,"63":329,"64":330,"65":331,"66":332,"67":333,"68":334,"69":335,"70":336,"71":337,"72":338,"74":339,"75":340,"76":341,"77":342,"78":343,"79":344,"81":345,"82":346,"86":347,"87":348,"88":349,"90":350,"91":351,"93":352,"94":353,"95":354,"96":355,"97":356,"98":357,"100":358,"101":359,"102":360,"103":361,"104":362,"105":363,"106":364,"107":365,"108":366,"109":367,"110":368,"111":369,"112":370,"113":371,"114":372,"115":373,"117":374,"118":375,"119":376,"120":377,"121":378,"122":379,"123":380,"124":381,"125":598,"126":599,"127":74,"128":75,"141":382,"142":383,"143":384,"144":385,"145":386,"146":387,"147":388,"152":389,"153":390,"155":391,"156":392,"157":393,"158":394,"159":395,"160":396,"161":397,"162":398,"163":399,"164":400,"165":401,"168":402,"169":403,"170":404,"171":405,"172":406,"173":407,"174":408,"175":409,"176":410,"177":411,"178":412,"179":413,"180":414,"181":415,"182":416,"183":417,"184":418,"185":419,"186":420,"187":421,"188":422,"189":423,"190":424,"191":425,"193":426,"194":427,"195":428,"196":429,"197":430,"198":431,"199":432,"200":433,"201":434,"202":435,"203":436,"205":437,"206":438,"207":439,"208":440,"209":441,"210":442,"211":443,"212":444,"213":445,"214":446,"215":447,"216":448,"217":449,"218":450,"219":451,"220":596,"221":597}
TRACKS = {"1-50. Fuchsia City.mp3":[2519608,"0deb201598fd26506ebff94107835958a29a1e7a"],"1-21. Pokémon Center.mp3":[2373479,"84d66c090bb6166302af201c747ffc7d84984005"],"1-40. Celadon City.mp3":[3012065,"c7e8a9652b7b4051db40a67049e633aebe77f884"],"1-25. Pokémon Gym.mp3":[2512492,"abab992de32b3d5a15da0c705f559addc0b79451"],"1-55. Cinnabar Island.mp3":[2504213,"6c2b231fc7773dcb2cce54a9a8bef7503a6f9485"],"1-13. Road to Viridian City - Leaving Pallet Town.mp3":[1915229,"4055c52e2bb031b53cd74aa29696cad8fed49534"],"1-56. Pokémon Mansion.mp3":[3929732,"587ddd8fb0f607997acedfa0eb2522660868ab85"],"1-34. Mt. Moon.mp3":[5200282,"e48646bb61e0de621f6784d06f8ba737c0eca176"],"1-08. Professor Oak's Laboratory.mp3":[1526909,"a3ae410e5c8dc7711c8d5a0be55fa0ac2b7a284b"],"1-06. Pallet Town.mp3":[2998298,"e16b2aa1b7f74d5dd5325a24fb79f191d8b2d154"],"1-15. Pewter City.mp3":[3975661,"e6f59ef44fc22f9b69c06da2286ef9e941dbf5e0"],"1-32. Road to Cerulean City - Leaving Mt. Moon.mp3":[2305191,"5d4e1b31d3579c57bffc11a9a1a00e43776142d4"],"1-48. Road to Fuchsia City - Leaving Lavender Town.mp3":[2395573,"f35845bfcf79514b4e41de5e1789ab7318f8b962"],"1-47. Silph Co..mp3":[3798319,"8f347e28439e4ffe873ae952d59ea5e90a50ef12"],"1-36. S.S. Anne.mp3":[4265261,"2aecc75c32fa37263f0d948daf7b4c38c1abcb32"],"1-35. Vermilion City.mp3":[2639001,"770504ddaa1568015fef6f62a433037eb663182c"],"1-17. Viridian Forest.mp3":[5397080,"d4c9ec78900368d43b256617e123aa6ebead683a"]}
MANIFEST = "BLUE_KANTO_MUSIC_V1\tKANTO\ta1e046f8529465ec3fad899e77bf6f83969fba9b13f279070c3d6312f4f41f9e\nSCOPE\t321\tBILL_COTTAGE\t0\nSCOPE\t373\tCELADON_CENTER\t0\nSCOPE\t372\tCELADON_CITY\t0\nSCOPE\t374\tCELADON_DEPT_1F\t1\nSCOPE\t375\tCELADON_DEPT_2F\t1\nSCOPE\t376\tCELADON_DEPT_3F\t1\nSCOPE\t377\tCELADON_DEPT_4F\t1\nSCOPE\t378\tCELADON_DEPT_5F\t1\nSCOPE\t380\tCELADON_DEPT_ELEVATOR\t1\nSCOPE\t379\tCELADON_DEPT_ROOF\t1\nSCOPE\t381\tCELADON_GYM\t0\nSCOPE\t313\tCERULEAN_BIKE_SHOP\t0\nSCOPE\t310\tCERULEAN_CENTER\t0\nSCOPE\t309\tCERULEAN_CITY\t0\nSCOPE\t312\tCERULEAN_GYM\t0\nSCOPE\t314\tCERULEAN_HOUSE_A\t0\nSCOPE\t315\tCERULEAN_HOUSE_B\t0\nSCOPE\t316\tCERULEAN_HOUSE_C\t0\nSCOPE\t317\tCERULEAN_HOUSE_D\t0\nSCOPE\t311\tCERULEAN_MART\t0\nSCOPE\t318\tCERULEAN_RANSACKED_HOUSE\t0\nSCOPE\t596\tCHAMPION_HALL\t0\nSCOPE\t433\tCINNABAR_CENTER\t0\nSCOPE\t435\tCINNABAR_GYM\t0\nSCOPE\t432\tCINNABAR_ISLAND\t0\nSCOPE\t436\tCINNABAR_LAB\t0\nSCOPE\t434\tCINNABAR_MART\t0\nSCOPE\t324\tDAY_CARE\t0\nSCOPE\t345\tDIGLETT_ENTRANCE_ROUTE_11\t0\nSCOPE\t294\tDIGLETT_ENTRANCE_ROUTE_2\t0\nSCOPE\t346\tDIGLETT_TUNNEL\t0\nSCOPE\t450\tELITE_AGATHA_ROOM\t0\nSCOPE\t449\tELITE_BRUNO_ROOM\t0\nSCOPE\t451\tELITE_LANCE_ROOM\t0\nSCOPE\t448\tELITE_LORELEI_ROOM\t0\nSCOPE\t291\tFOREST_GATE_NORTH\t0\nSCOPE\t290\tFOREST_GATE_SOUTH\t0\nSCOPE\t386\tFUCHSIA_CENTER\t0\nSCOPE\t385\tFUCHSIA_CITY\t0\nSCOPE\t388\tFUCHSIA_GYM\t0\nSCOPE\t387\tFUCHSIA_MART\t0\nSCOPE\t390\tFUCHSIA_SAFARI_GATE\t0\nSCOPE\t389\tFUCHSIA_WARDEN_HOUSE\t0\nSCOPE\t597\tHALL_OF_FAME\t0\nSCOPE\t288\tINDIGO_GATE\t0\nSCOPE\t447\tINDIGO_LOBBY\t0\nSCOPE\t446\tINDIGO_PLATEAU\t0\nSCOPE\t353\tLAVENDER_CENTER\t0\nSCOPE\t357\tLAVENDER_FUJI_HOUSE\t0\nSCOPE\t355\tLAVENDER_HOUSE\t0\nSCOPE\t354\tLAVENDER_MART\t0\nSCOPE\t356\tLAVENDER_NAME_RATER\t0\nSCOPE\t352\tLAVENDER_TOWN\t0\nSCOPE\t437\tMANSION_1F\t0\nSCOPE\t438\tMANSION_2F\t0\nSCOPE\t439\tMANSION_3F\t0\nSCOPE\t440\tMANSION_B1F\t0\nSCOPE\t306\tMT_MOON_1F\t0\nSCOPE\t307\tMT_MOON_B1F\t0\nSCOPE\t308\tMT_MOON_B2F\t0\nSCOPE\t305\tMT_MOON_CENTER\t0\nSCOPE\t277\tOAK_LAB\t0\nSCOPE\t276\tPALLET_TOWN\t0\nSCOPE\t297\tPEWTER_CENTER\t0\nSCOPE\t296\tPEWTER_CITY\t0\nSCOPE\t299\tPEWTER_GYM\t0\nSCOPE\t301\tPEWTER_HOUSE_NORTH\t0\nSCOPE\t302\tPEWTER_HOUSE_SOUTH\t0\nSCOPE\t298\tPEWTER_MART\t0\nSCOPE\t300\tPEWTER_MUSEUM\t0\nSCOPE\t278\tPLAYER_HOME\t0\nSCOPE\t358\tPOKEMON_TOWER_1F\t0\nSCOPE\t359\tPOKEMON_TOWER_2F\t0\nSCOPE\t360\tPOKEMON_TOWER_3F\t0\nSCOPE\t361\tPOKEMON_TOWER_4F\t0\nSCOPE\t362\tPOKEMON_TOWER_5F\t0\nSCOPE\t363\tPOKEMON_TOWER_6F\t0\nSCOPE\t364\tPOKEMON_TOWER_7F\t0\nSCOPE\t279\tRIVALS_HOUSE\t0\nSCOPE\t350\tROCK_TUNNEL_1F\t0\nSCOPE\t351\tROCK_TUNNEL_B1F\t0\nSCOPE\t349\tROCK_TUNNEL_CENTER\t0\nSCOPE\t293\tROUTE2_HIDDEN_HOUSE\t0\nSCOPE\t292\tROUTE2_SECRET_GATEHOUSE\t0\nSCOPE\t280\tROUTE_1\t0\nSCOPE\t348\tROUTE_10\t0\nSCOPE\t344\tROUTE_11\t0\nSCOPE\t400\tROUTE_15\t1\nSCOPE\t401\tROUTE_15_GATE\t1\nSCOPE\t384\tROUTE_18_CYCLING\t1\nSCOPE\t382\tROUTE_18_FUCHSIA\t1\nSCOPE\t383\tROUTE_18_GATE\t1\nSCOPE\t424\tROUTE_19\t1\nSCOPE\t289\tROUTE_2\t0\nSCOPE\t425\tROUTE_20\t1\nSCOPE\t431\tROUTE_21\t1\nSCOPE\t287\tROUTE_22\t0\nSCOPE\t441\tROUTE_23\t0\nSCOPE\t319\tROUTE_24\t0\nSCOPE\t320\tROUTE_25\t0\nSCOPE\t303\tROUTE_3\t0\nSCOPE\t304\tROUTE_4\t0\nSCOPE\t322\tROUTE_5\t0\nSCOPE\t327\tROUTE_6\t0\nSCOPE\t369\tROUTE_7\t1\nSCOPE\t365\tROUTE_8\t1\nSCOPE\t347\tROUTE_9\t0\nSCOPE\t393\tSAFARI_EAST\t0\nSCOPE\t395\tSAFARI_NORTH\t0\nSCOPE\t394\tSAFARI_REST_EAST\t0\nSCOPE\t396\tSAFARI_REST_NORTH\t0\nSCOPE\t392\tSAFARI_REST_SOUTH\t0\nSCOPE\t398\tSAFARI_REST_WEST\t0\nSCOPE\t399\tSAFARI_SECRET_HOUSE\t0\nSCOPE\t391\tSAFARI_SOUTH\t0\nSCOPE\t397\tSAFARI_WEST\t0\nSCOPE\t403\tSAFFRON_CENTER\t0\nSCOPE\t402\tSAFFRON_CITY\t0\nSCOPE\t406\tSAFFRON_DOJO\t0\nSCOPE\t366\tSAFFRON_GATE_EAST\t1\nSCOPE\t323\tSAFFRON_GATE_NORTH\t1\nSCOPE\t328\tSAFFRON_GATE_SOUTH\t1\nSCOPE\t370\tSAFFRON_GATE_WEST\t1\nSCOPE\t405\tSAFFRON_GYM\t0\nSCOPE\t408\tSAFFRON_HOUSE_A\t1\nSCOPE\t409\tSAFFRON_HOUSE_B\t1\nSCOPE\t410\tSAFFRON_HOUSE_C\t1\nSCOPE\t404\tSAFFRON_MART\t0\nSCOPE\t407\tSAFFRON_TRAINER_FAN_CLUB\t1\nSCOPE\t426\tSEAFOAM_1F\t1\nSCOPE\t427\tSEAFOAM_B1F\t1\nSCOPE\t428\tSEAFOAM_B2F\t1\nSCOPE\t429\tSEAFOAM_B3F\t1\nSCOPE\t430\tSEAFOAM_B4F\t1\nSCOPE\t421\tSILPH_10F\t0\nSCOPE\t422\tSILPH_11F\t0\nSCOPE\t412\tSILPH_1F\t0\nSCOPE\t413\tSILPH_2F\t0\nSCOPE\t414\tSILPH_3F\t0\nSCOPE\t415\tSILPH_4F\t0\nSCOPE\t416\tSILPH_5F\t0\nSCOPE\t417\tSILPH_6F\t0\nSCOPE\t418\tSILPH_7F\t0\nSCOPE\t419\tSILPH_8F\t0\nSCOPE\t420\tSILPH_9F\t0\nSCOPE\t423\tSILPH_ELEVATOR\t0\nSCOPE\t411\tSILPH_LOBBY\t1\nSCOPE\t339\tSS_ANNE_1F\t0\nSCOPE\t340\tSS_ANNE_2F\t0\nSCOPE\t342\tSS_ANNE_B1F\t0\nSCOPE\t341\tSS_ANNE_CAPTAIN\t0\nSCOPE\t343\tSS_ANNE_DECK\t0\nSCOPE\t325\tUNDERGROUND_NORTH\t0\nSCOPE\t371\tUNDERGROUND_ROUTE7_WEST\t1\nSCOPE\t367\tUNDERGROUND_ROUTE8_EAST\t1\nSCOPE\t368\tUNDERGROUND_ROUTE8_TUNNEL\t1\nSCOPE\t329\tUNDERGROUND_SOUTH\t0\nSCOPE\t326\tUNDERGROUND_TUNNEL\t0\nSCOPE\t331\tVERMILION_CENTER\t0\nSCOPE\t330\tVERMILION_CITY\t0\nSCOPE\t334\tVERMILION_FAN_CLUB\t0\nSCOPE\t337\tVERMILION_FISHERMAN_HOUSE\t0\nSCOPE\t333\tVERMILION_GYM\t0\nSCOPE\t338\tVERMILION_HARBOR\t0\nSCOPE\t335\tVERMILION_HOUSE_A\t0\nSCOPE\t336\tVERMILION_HOUSE_B\t0\nSCOPE\t332\tVERMILION_MART\t0\nSCOPE\t443\tVICTORY_ROAD_1F\t0\nSCOPE\t444\tVICTORY_ROAD_2F\t0\nSCOPE\t445\tVICTORY_ROAD_3F\t0\nSCOPE\t442\tVICTORY_ROAD_HUB\t1\nSCOPE\t282\tVIRIDIAN_CENTER\t0\nSCOPE\t281\tVIRIDIAN_CITY\t0\nSCOPE\t295\tVIRIDIAN_FOREST\t0\nSCOPE\t284\tVIRIDIAN_GYM\t0\nSCOPE\t285\tVIRIDIAN_HOUSE_NORTH\t0\nSCOPE\t286\tVIRIDIAN_HOUSE_SOUTH\t0\nSCOPE\t283\tVIRIDIAN_MART\t0\nMAP\t324\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t313\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t314\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t315\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t316\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t317\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t318\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t321\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t373\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t372\tKanto/1-40. Celadon City.mp3\t100\t100\nMAP\t381\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t310\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t309\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t312\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t596\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t433\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t435\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t432\tKanto/1-55. Cinnabar Island.mp3\t100\t100\nMAP\t450\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t449\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t451\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t448\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t291\tKanto/1-13. Road to Viridian City - Leaving Pallet Town.mp3\t100\t100\nMAP\t290\tKanto/1-13. Road to Viridian City - Leaving Pallet Town.mp3\t100\t100\nMAP\t386\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t385\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t388\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t390\tKanto/1-50. Fuchsia City.mp3\t100\t100\nMAP\t288\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t447\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t446\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t437\tKanto/1-56. Pokémon Mansion.mp3\t100\t100\nMAP\t438\tKanto/1-56. Pokémon Mansion.mp3\t100\t100\nMAP\t439\tKanto/1-56. Pokémon Mansion.mp3\t100\t100\nMAP\t440\tKanto/1-56. Pokémon Mansion.mp3\t100\t100\nMAP\t306\tKanto/1-34. Mt. Moon.mp3\t100\t100\nMAP\t307\tKanto/1-34. Mt. Moon.mp3\t100\t100\nMAP\t308\tKanto/1-34. Mt. Moon.mp3\t100\t100\nMAP\t305\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t277\tKanto/1-08. Professor Oak's Laboratory.mp3\t100\t100\nMAP\t276\tKanto/1-06. Pallet Town.mp3\t100\t100\nMAP\t297\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t296\tKanto/1-15. Pewter City.mp3\t100\t100\nMAP\t299\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t280\tKanto/1-13. Road to Viridian City - Leaving Pallet Town.mp3\t100\t100\nMAP\t289\tKanto/1-13. Road to Viridian City - Leaving Pallet Town.mp3\t100\t100\nMAP\t319\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t320\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t303\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t304\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t322\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t327\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t325\tKanto/1-15. Pewter City.mp3\t100\t100\nMAP\t326\tKanto/1-13. Road to Viridian City - Leaving Pallet Town.mp3\t100\t100\nMAP\t329\tKanto/1-15. Pewter City.mp3\t100\t100\nMAP\t393\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t395\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t394\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t396\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t392\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t398\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t399\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t391\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t397\tKanto/1-48. Road to Fuchsia City - Leaving Lavender Town.mp3\t100\t100\nMAP\t403\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t405\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t421\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t422\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t412\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t413\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t414\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t415\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t416\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t417\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t418\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t419\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t420\tKanto/1-47. Silph Co..mp3\t100\t100\nMAP\t339\tKanto/1-36. S.S. Anne.mp3\t100\t100\nMAP\t340\tKanto/1-36. S.S. Anne.mp3\t100\t100\nMAP\t342\tKanto/1-36. S.S. Anne.mp3\t100\t100\nMAP\t341\tKanto/1-36. S.S. Anne.mp3\t100\t100\nMAP\t343\tKanto/1-36. S.S. Anne.mp3\t100\t100\nMAP\t331\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t330\tKanto/1-35. Vermilion City.mp3\t100\t100\nMAP\t333\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t282\tKanto/1-21. Pokémon Center.mp3\t100\t100\nMAP\t281\tKanto/1-15. Pewter City.mp3\t100\t100\nMAP\t295\tKanto/1-17. Viridian Forest.mp3\t100\t100\nMAP\t284\tKanto/1-25. Pokémon Gym.mp3\t100\t100\nMAP\t294\tKanto/1-34. Mt. Moon.mp3\t100\t100\nMAP\t344\tKanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3\t100\t100\nMAP\t345\tKanto/1-34. Mt. Moon.mp3\t100\t100\nMAP\t346\tKanto/1-34. Mt. Moon.mp3\t100\t100\n".encode("utf-8")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def stable_json(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")


def identity(st):
    return [st.st_dev, st.st_ino]


def show_exists(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


@contextmanager
def childdir(fd, name, *, private=False):
    following = os.open(name, DIR, dir_fd=fd)
    try:
        st = os.fstat(following)
        need(stat.S_ISDIR(st.st_mode), "pasta de teste inválida")
        if private:
            need(st.st_uid == os.getuid() and st.st_mode & 0o077 == 0,
                 "área de prova original não é privada")
        yield following
    finally:
        os.close(following)


@contextmanager
def descend(fd, path, *, private=False):
    with ExitStack() as stack:
        for part in path.split("/"):
            need(bool(part) and part not in {".", ".."}, "caminho inválido")
            fd = stack.enter_context(childdir(fd, part, private=private))
        yield fd


def read_file(fd, rel, limit, *, expected_size=None, private=False):
    parts = rel.split("/")
    with descend(fd, "/".join(parts[:-1])) if len(parts) > 1 else fdcontext(fd) as base:
        f = os.open(parts[-1], RD, dir_fd=base)
        with os.fdopen(f, "rb") as stream:
            st = os.fstat(stream.fileno())
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= limit,
                 "arquivo de prova inválido: " + rel)
            if private:
                need(st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, "arquivo de prova não é privado")
            if expected_size is not None:
                need(st.st_size == expected_size, "tamanho alterado: " + rel)
            data = stream.read(st.st_size + 1)
            post = os.fstat(stream.fileno())
            final = os.stat(parts[-1], dir_fd=base, follow_symlinks=False)
            need(len(data) == st.st_size and st.st_size == post.st_size and
                 identity(st) == identity(final) and st.st_mtime_ns == post.st_mtime_ns,
                 "arquivo mudou durante a leitura: " + rel)
            return data


@contextmanager
def fdcontext(fd):
    yield fd


def read_json(fd, rel, limit=4096, *, private=False, canonical=True):
    raw = read_file(fd, rel, limit, private=private)
    value = json.loads(raw)
    need(type(value) is dict and (not canonical or stable_json(value) == raw), "recibo inválido: " + rel)
    return value, raw


def check_target(session_fd, candidate_fd, compile_fd, download_fd, nonce, scope,
                 source_doc, owner):
    with descend(session_fd, "candidate-private/workshop-export-candidate-" + nonce, private=True) as j:
        journal, _ = read_json(j, "state.json", private=True)
    need(journal.keys() == {"schema","source","download","inventory","workshop","next","current"} and
         journal["schema"] == 1 and journal["current"] is None and journal["next"] == 29041 and
         journal["source"] == identity(os.fstat(compile_fd)) and
         journal["download"] == identity(os.fstat(download_fd)) and
         journal["workshop"] == identity(os.fstat(candidate_fd)) and
         HEX.fullmatch(str(journal["inventory"])), "não é a mesma exportação de teste 6814 concluída")

    ready, _ = read_json(candidate_fd, READY)
    need(ready == {"schema":1, "scope_digest":scope, "nonce":nonce}, "recibo READY diferente")
    out, output_raw = read_json(compile_fd, OUTPUT, 1_048_576)
    need(out.get("schema") == 2 and out.get("nonce") == nonce and
         out.get("scope_digest") == scope and out.get("counts") == [42,2,2,1,20] and
         out.get("before_outputs_sha256") == digest(stable_json(owner["before_outputs"])),
         "recibo da compilação não pertence ao mesmo teste")
    stamp, _ = read_json(candidate_fd, STAMP)
    need(stamp.keys() == {"schema","channel","nonce","scope_digest","output_digest","files","manual_play_verified"} and
         stamp["schema"] == 1 and stamp["channel"] == VERIFY_CHANNEL and stamp["nonce"] == nonce and
         stamp["scope_digest"] == scope and stamp["output_digest"] == digest(output_raw) and
         stamp["manual_play_verified"] is False and type(stamp["files"]) is dict and
         stamp["files"].keys() == FIXED, "carimbo de exportação divergente")
    for path, tag in stamp["files"].items():
        need(type(tag) is str and HEX.fullmatch(tag) and digest(read_file(candidate_fd, path, 64_000_000)) == tag,
             "arquivo usado no perfil de teste mudou: " + path)
    cfg, _ = read_json(candidate_fd, "mkxp.json")
    need(cfg.get("dataPathApp") == "Android Verificacao " + nonce and
         cfg.get("windowTitle") == "Blue MapID - teste Android", "perfil de save não é o descartável")

    for path, limit in (("Game.exe", 32_000_000), (REMAP, 65_536)):
        pair = source_doc.get("files", {}).get(path, {})
        need(pair.keys() == {"size","sha256"} and type(pair["size"]) is int and
             type(pair["sha256"]) is str and HEX.fullmatch(pair["sha256"]), "arquivo sem prova de origem: " + path)
        raw = read_file(candidate_fd, path, limit, expected_size=pair["size"])
        need(digest(raw) == pair["sha256"], "arquivo original do teste mudou: " + path)
        if path == REMAP:
            doc = json.loads(raw)
            need(doc.get("maps") == MAPPING and doc.get("lab_only") is True and
                 doc.get("content_stage") == "K06_CELADON_SERVICES_CI", "os 182 mapas de Kanto não correspondem")

    for forbidden in ("Data/blue-compile-request.txt","Data/blue-mapid-android-integrated-build-request.txt"):
        with childdir(candidate_fd, "Data") as data:
            need(not show_exists(data, forbidden.rsplit("/", 1)[1]), "esta pasta ainda está compilando")


def tracks_match(candidate_fd):
    for name, (size, blob) in TRACKS.items():
        rel = "Audio/BGM/Kanto/" + name
        raw = read_file(candidate_fd, rel, 32_000_000, expected_size=size)
        got = hashlib.sha1(f"blob {size}\0".encode("ascii"))
        got.update(raw)
        need(got.hexdigest() == blob, "trilha existente mudou: " + name)


def update_manifest(data_fd, action, confirm):
    exists = show_exists(data_fd, MANIFEST_NAME)
    if exists:
        need(read_file(data_fd, MANIFEST_NAME, 65_536) == MANIFEST,
             "já existe outro manifesto; ele não será alterado")
    if action == "verificar":
        confirm()
        return "Patch já aplicado." if exists else "Cópia verificada; pronta para aplicar."
    if action == "desfazer":
        if not exists:
            return "Nada a desfazer."
        before = os.stat(MANIFEST_NAME, dir_fd=data_fd, follow_symlinks=False)
        need(read_file(data_fd, MANIFEST_NAME, 65_536) == MANIFEST and
             identity(before) == identity(os.stat(MANIFEST_NAME, dir_fd=data_fd, follow_symlinks=False)),
             "manifesto mudou durante a verificação")
        confirm()
        os.unlink(MANIFEST_NAME, dir_fd=data_fd)
        return "Removido somente o manifesto deste teste."
    if exists:
        return "Patch já aplicado."
    confirm()
    raw_fd = os.open(MANIFEST_NAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=data_fd)
    created = os.fstat(raw_fd)
    try:
        with os.fdopen(raw_fd, "wb") as dest:
            dest.write(MANIFEST)
            dest.flush()
            os.fsync(dest.fileno())
        need(read_file(data_fd, MANIFEST_NAME, 65_536) == MANIFEST, "leitura final do manifesto mudou")
        confirm()
    except BaseException:
        try:
            if identity(created) == identity(os.stat(MANIFEST_NAME, dir_fd=data_fd, follow_symlinks=False)):
                os.unlink(MANIFEST_NAME, dir_fd=data_fd)
        except FileNotFoundError:
            pass
        raise
    return "Música de campo de Kanto preparada: 93 locais, 17 faixas já instaladas."


def execute(home_fd, download_fd, action):
    with descend(home_fd, CACHE + "/" + REV, private=True) as revision:
        active, _ = read_json(revision, "active.json", private=True)
        session = active.get("session")
        need(active.keys() == {"schema","revision","session"} and active["schema"] == 1 and
             active["revision"] == REV and type(session) is str and re.fullmatch(r"session-[0-9a-f]{32}", session) and
             digest(session.encode("ascii")) == SESSION_FINGERPRINT, "sessão privada original do teste 6814 ausente")
        with childdir(revision, session, private=True) as session_fd:
            lease, _ = read_json(session_fd, ".blue-mapid-termux-workshop.json",
                                 private=True, canonical=False)
            need(lease == {"schema":1,"channel":CHANNEL,"revision":REV,"session":session},
                 "prova de origem da oficina mudou")
            with childdir(session_fd, "scratch", private=True) as scratch:
                owned = [name for name in os.listdir(scratch) if re.fullmatch(COMPILE+r"[0-9a-f]{32}", name) and
                         digest(name[len(COMPILE):].encode("ascii")) == NONCE_FINGERPRINT]
                need(len(owned) == 1, "oficina exata 6814 não encontrada")
                nonce = owned[0][len(COMPILE):]
                with childdir(scratch, owned[0], private=True) as private:
                    source, source_raw = read_json(private, SOURCE, 12_000_000)
                    owner, _ = read_json(private, OWNER, 1_048_576)
                scope = digest(source_raw)
                need(source.get("schema") == 2 and source.get("channel") == CHANNEL and source.get("revision") == REV and
                     owner.get("schema") == 2 and owner.get("channel") == CHANNEL and
                     owner.get("nonce") == nonce and owner.get("scope_digest") == scope,
                     "a oficina privada não autentica a mesma versão")
            with (childdir(download_fd, COMPILE+nonce) as compile_fd,
                  childdir(download_fd, PREFIX+nonce) as candidate_fd,
                  childdir(candidate_fd, "Data") as data_fd):
                check_target(session_fd, candidate_fd, compile_fd, download_fd, nonce, scope, source, owner)
                if action != "desfazer":
                    tracks_match(candidate_fd)

                def confirm():
                    for root, name, bound in ((download_fd,PREFIX+nonce,candidate_fd),
                                               (candidate_fd,"Data",data_fd)):
                        need(identity(os.stat(name, dir_fd=root, follow_symlinks=False)) == identity(os.fstat(bound)),
                             "a pasta do teste mudou durante a operação")

                return update_manifest(data_fd, action, confirm)


def main():
    parser = argparse.ArgumentParser(description="Patch local reversível, só para MapID Teste Flash 6814.")
    parser.add_argument("action", choices=("verificar","aplicar","desfazer"))
    args = parser.parse_args()
    home = Path.home().resolve(strict=True)
    need(re.fullmatch(r"/data/(?:data|user/[0-9]+|user_de/[0-9]+)/com\.termux/files/home", str(home)),
         "execute no Termux; nenhuma pasta de outro aplicativo foi aberta")
    download = Path("/storage/emulated/0/Download")
    need(download.resolve(strict=True) == download, "Downloads não é a pasta esperada")
    home_fd = os.open(home, DIR)
    try:
        download_fd = os.open(download, DIR)
        try:
            msg = execute(home_fd, download_fd, args.action)
        finally:
            os.close(download_fd)
    finally:
        os.close(home_fd)
    print(msg)
    print("Somente o perfil MapID Teste Flash 6814. Não use D99 nem importe o save antigo.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print("Patch 6814 recusado: " + str(error))
        raise SystemExit(1)
