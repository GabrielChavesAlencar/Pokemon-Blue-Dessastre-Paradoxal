# frozen_string_literal: true
# L5-R13: eight optional route trainers for the disposable Paldea map.
module PaldeaRouteTrainerR18QA
  AUDIO=["Blue_Paldea_SV2024_1_39.ogg","Blue_Paldea_SV2024_1_40.ogg"].freeze
  PINS={
    "Graphics/Characters/NPC_SV_Janitor.png"=>"752d2b9c8b140693fc1247dfaa2f1686b730ef150c3f57f2d0cb11c46fb5aa88",
    "Graphics/Characters/NPC_SV_Model.png"=>"402a0bd7f7db870a26839a195886dccfefbaf93e560906a20228f6c872c9a77e",
    "Graphics/Characters/NPC_SV_Office_Worker_Man.png"=>"c40a511f241a2a4213ad9b3c22be82574f1a0815767bc24ef4233144060631c8",
    "Graphics/Trainers/PALDEAN_SV_JANITOR.png"=>"0455ce0f5ca853932094fd063c159c74e376fedd434feddc7eab54f777e6db80",
    "Graphics/Trainers/PALDEAN_SV_MODEL.png"=>"932783ca564c5e5f1142c0c06a23a26b88ad9123355a28c3de7e3882fa418ac4",
    "Graphics/Trainers/PALDEAN_SV_OFFICE_WORKER_MAN.png"=>"8698133116e9d2e3017c3c946f9849eb66a6f0d0520ae466028b43b419efc915",
    "Graphics/Characters/PALDEA_QA_L5_HIKER_F.png"=>"8b8ac2325029b5286a9a2f323657a1bc90d87c70c5fb63be0094b17aeb2bdf77",
    "Graphics/Trainers/PALDEA_QA_L5_HIKER_F.png"=>"5d3a51a65e0e14aa086d13ed42e5fd507ef37418ab86a406458d526403c2bd37",
    "Graphics/Characters/BluePaldeaAuthor_StudentBoy.png"=>"734f92065fbd8324896def001899eeaddcb5d2e6054ed731dcbf9e47be82752e",
    "Graphics/Trainers/PALDEA_QA_L5_STUDENT_M.png"=>"462b74176496b994f6dac05feb8f58d2a6eb5684e13c2f44c312d0711f9ebf52",
    "Graphics/Characters/PALDEA_QA_L5_MUSICIAN.png"=>"c4d5c39b0e3e04555693f4171ad842dc7bffccfa38ddf39622f74a0ebc8ba198",
    "Graphics/Trainers/PALDEA_QA_L5_MUSICIAN.png"=>"d813ed9f685b82a0e94219816b1667d20d3b5c0e4f7f855cdd67f9a53670a915",
    "Graphics/Characters/NPC_SV_Black_Belt.png"=>"5855e1715d212c3ba6e708adba428ac27e06cbac6ca0692ed6aa2d71c2d79e98",
    "Graphics/Trainers/PALDEAN_SV_BLACK_BELT.png"=>"d4571e0bcab8cc57389c58b5247c7630133871cf72e157277d13c19b2a8ba442",
    "Graphics/Characters/NPC_SV_Dragon_Tamer.png"=>"ca9f0559d40d83fe02b5654a37e6aaf032d3e7560c507cc04ee6235c872a8690",
    "Graphics/Trainers/PALDEAN_SV_DRAGON_TAMER.png"=>"0bc9e80584a3bc7a82eaa0c58d4a533fa52da9f6ffcf35c8287ff965fde1638c",
    "Audio/BGM/Blue_Paldea_SV2024_1_39.ogg"=>"0dc8b74a595657bcc3e6cbd4ba8bcbdff2aa34717edfeb864221ab8aa1cbd106",
    "Audio/BGM/Blue_Paldea_SV2024_1_40.ogg"=>"c96a1bdcaac4c8e54a6325ce0914eb84c8f0a6d0d94d671554e71726c248cc3d",
    "Graphics/Characters/NPC_SV_Waitress.png"=>"7bbe1e0c5950ac89dd3e0d6feba4c0a6699553302c285f5ae616990c0561c39c",
    "Graphics/Trainers/PALDEAN_SV_WAITRESS.png"=>"42c364b47db5185fd075844dd91a84cb94cff68403d592520a53f12a5e288b5c",
    "Graphics/Characters/NPC_SV_Artist.png"=>"ecbc0c9e57c9b56b629b9c75a2e36757e463b32aba7b439622a76a674996a030",
    "Graphics/Trainers/PALDEAN_SV_ARTIST.png"=>"754f58adb017fbab7e944fcd43c6d450ebea50461a55e5e0011d77ed7843277e",
    "Graphics/Characters/BluePaldeaAuthor_MedaliWaiter.png"=>"a309e143a1d990ebba84b935e555f727fbc23f645f857fd20797a073bdf37088",
    "Graphics/Characters/NPC_SV_Schoolkid_Girl.png"=>"1ee2337888e1bfeda78c83e8e559bda3ffff3eb52322fc6b4947368856319c4c",
    "Graphics/Trainers/PALDEAN_SV_SCHOOLKID_GIRL.png"=>"e407d5c993b5103bd1ee364e2d1d9b93591cb5bb3cd444be77fdae5094d2cafa",
    "Graphics/Characters/NPC_SV_Youngster.png"=>"c305d0fc6f0779af199d2771136d628f9a256c45fd4336caba01c066cffc05be",
    "Graphics/Trainers/PALDEAN_SV_YOUNGSTER.png"=>"2904d9708b34cc8666ff1f8b5b5f6d0f851484d814c59127e1a77de923b61637",
    "Graphics/Trainers/PALDEA_QA_ROUTE_JAN.png"=>"e72838cb32f24809c601626a1da38cdeed01592fe9270ec8d4fb0f6e310262b3"
  }.freeze
  R20_IDS=[268,269,270,271,272,273,274,275,276,277,278,279,280,281,282,283,284,285,286,287,288,289,290,291,292,293,294,295,296,297,298,299,300,301,302,303,304,305,306,307,308,309,310,311,312,313,314,315,316,317,318,319,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338,339,340,341,342,343,344,345,346,348,349,350,351,352].freeze
  R24_EXACT_IDS=[304,305,306,307,308,309,310,311,312,313,314,315,316,317,318,319,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338,339,340,341,342,343,344,345,346,348,349,350,351,352].freeze
  R20_ART_PINS={
    :PALDEAN_SV_OFFICE_WORKER_WOMAN=>{"Graphics/Characters/NPC_SV_Office_Woman.png"=>"9e35df1fb08e2bc30853fa9a1bdaaa3516f3fd2ebbc466d2105a7248c80fd5e2","Graphics/Trainers/PALDEAN_SV_OFFICE_WORKER_WOMAN.png"=>"8185570f03c4d5f87187ab484561e477606033815e8bae755d15bb0e1ae61b0d"}.freeze,
    :PALDEAN_SV_BACKPACKER=>{"Graphics/Characters/NPC_SV_Backpacker.png"=>"79f405e61a2d72ffa39167653b9b699d71a5a32847774da94a14c6ad1c51010f","Graphics/Trainers/PALDEAN_SV_BACKPACKER.png"=>"b294e4ec726b0f253bc940d05090e4d8afbf651bfb7dab47b46dc97824f64267"}.freeze,
    :PALDEA_QA_L5_COOK=>{"Graphics/Characters/BluePaldeaAuthor_Cook.png"=>"93dc5ce6a646574a709cecde7d59c4488525d7c358870a082f6b8dab24f15e05","Graphics/Trainers/PALDEA_QA_L5_COOK.png"=>"cc22f1cf8f9616d8436e57cc0339f36ae65d3152281e159fa6a9971e2785aa07"}.freeze,
    :PALDEAN_SV_COURIER=>{"Graphics/Characters/NPC_SV_Courier.png"=>"ef9bcb7561f04a0abec207e73dd126e276cbed7c15c2c2e791c558443adff801","Graphics/Trainers/PALDEAN_SV_COURIER.png"=>"74bf413ee13182751a38bfb86299e8ec10b475658d8c298bc92c0bfdd839d528"}.freeze,
    :PALDEA_QA_L5_POKEMANIAC=>{"Graphics/Characters/BluePaldeaAuthor_PokeManiac.png"=>"dba187867114d3203aa587172e103c5904678d560d5c8f9fb8a1b739e34f4d1c","Graphics/Trainers/PALDEA_QA_L5_POKEMANIAC.png"=>"927574452fc4b5deeb034981387774d59fc5363db5ddc5f10e38d0dcb4420a8e"}.freeze,
    :PALDEAN_SV_SCIENTIST=>{"Graphics/Characters/NPC_SV_Scientist.png"=>"b6045e969f7088f65a07d2a6f546f21f162d3891f276737e1fa0b758f4cf04de","Graphics/Trainers/PALDEAN_SV_SCIENTIST.png"=>"252ac16c4740c7317df645e047a9ddc11ce574fb11d680bf52d3958ffb02e1ad"}.freeze,
    :PALDEAN_SV_WORKER=>{"Graphics/Characters/NPC_SV_Worker.png"=>"52aa4d575f50a10399d133673ebb0798d456219da72f84f438a99bb6a6be7742","Graphics/Trainers/PALDEAN_SV_WORKER.png"=>"15a4b5ce8835dda4cfc980b03780c7946936ce874575ab0bc936b315e595cff1"}.freeze,
  }.freeze
  # R27: Isabella shifted 1 cell away from the tree, kept on the upper terrace.
  # R27: Gregorio shifted 1 cell off the sealed escarpment rim, same sandy south side.
  # R28: Cristian is on the first east grass verge after the southern Levincia crossing.
  # R29: north of Los Platos, Carlota then Luka on the same right-hand dry verge.
  # R31: Desiree on the dry east bank and Ester on the grass shoulder, North Province 3.
  # R34: three same-landmark Sul 2 adaptations (two tiles each): riverbank Carlos and Alex, orchard trail Angel.
  R20_TERRAIN={269=>8024,270=>8024,273=>8025,274=>8025,277=>8024,278=>8024,282=>8025,283=>8023,284=>8022,286=>8026,287=>8026,288=>8038,290=>8036,291=>8034,292=>8040,293=>8040,294=>8040,295=>8040,296=>8040,297=>8040,298=>8040,299=>8040,300=>8040,301=>8021,302=>8025,303=>8013,304=>8014,305=>8023,306=>8020,307=>8034,308=>8034,309=>8034,310=>8034,311=>8018,312=>8018,313=>8018,314=>8018,315=>8018,316=>8018,317=>8018,318=>8018,319=>8018,320=>8018,321=>8024,322=>8024,323=>8024,324=>8017,325=>8017,326=>8021,327=>8034,328=>8022,329=>8012,330=>8012,331=>8026,332=>8026,333=>8013,334=>8013,335=>8013,336=>8023,337=>8023,338=>8023,339=>8023,340=>8021,341=>8023,342=>8023,343=>8018,344=>8018,345=>8038,346=>8023,348=>8036,349=>8020,350=>8012,351=>8024,352=>8026}.freeze
  def self.r20_map_ready?(id)
    case id
    when 8012
      defined?(PaldeaOpenPortoSul8012QA) &&
        PaldeaOpenPortoSul8012QA.instance_variable_get(:@enabled) == true
    when 8017
      defined?(PaldeaFreeWalkSulSix8017QA) &&
        PaldeaFreeWalkSulSix8017QA.instance_variable_get(:@verified)[8017] == true
    when 8024
      defined?(PaldeaFreeWalkNorteOne8024QA) &&
        PaldeaFreeWalkNorteOne8024QA.instance_variable_get(:@verified)[8024] == true
    when 8025
      defined?(PaldeaFreeWalkCaph8025QA) &&
        PaldeaFreeWalkCaph8025QA.instance_variable_get(:@verified)[8025] == true
    when 8022
      defined?(PaldeaOpenSurroundings8022QA) &&
        PaldeaOpenSurroundings8022QA.instance_variable_get(:@enabled) == true
    when 8023
      defined?(PaldeaOpenSurroundings8023QA) &&
        PaldeaOpenSurroundings8023QA.instance_variable_get(:@enabled) == true
    when 8026
      defined?(PaldeaFreeWalkRuchbah8026QA) &&
        PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@verified)[8026] == true
    when 8038
      defined?(PaldeaFreeWalkNavi8038QA) &&
        PaldeaFreeWalkNavi8038QA.instance_variable_get(:@verified)[8038] == true
    when 8013
      defined?(PaldeaOpenSouthernGroundQA) &&
        PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled) == true
    when 8021
      defined?(PaldeaOpenEast8021QA) &&
        PaldeaOpenEast8021QA.instance_variable_get(:@enabled) == true
    when 8034
      defined?(PaldeaFreeWalkCascarrafaAsadoQA) &&
        PaldeaFreeWalkCascarrafaAsadoQA.instance_variable_get(:@verified)[8034] == true
    when 8036
      defined?(PaldeaFreeWalkLagoGlaseadoQA) &&
        PaldeaFreeWalkLagoGlaseadoQA.instance_variable_get(:@verified)[8036] == true
    when 8040
      defined?(PaldeaFreeWalkLagoGlaseadoQA) &&
        PaldeaFreeWalkLagoGlaseadoQA.instance_variable_get(:@verified)[8040] == true
    when 8014
      defined?(PaldeaOpenSouthernGroundQA) &&
        PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled) == true
    when 8018
      defined?(PaldeaFreeWalkWestOneQA) &&
        Game.singleton_class.ancestors.include?(PaldeaFreeWalkWestOneQA::LoadCached)
    when 8020
      defined?(PaldeaFreeWalkWestTwoThreeQA) &&
        PaldeaFreeWalkWestTwoThreeQA.instance_variable_get(:@verified)[8020] == true
    else
      false
    end
  end
  ROWS={
    8012=>[[329,217749,"Carlota",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,18,35,18,4,[[:BOUNSWEET,0,5,1,%i[SPLASH PLAYNICE].freeze].freeze].freeze].freeze,[330,217776,"Youngster Luka",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",34,15,33,15,4,[[:CHEWTLE,0,5,0,%i[TACKLE WATERGUN].freeze].freeze].freeze].freeze,[350,218075,"Iker",:PALDEAN_SV_COURIER,"NPC_SV_Courier",27,11,27,12,2,[[:ROOKIDEE,0,6,0,%i[LEER PECK POWERTRIP].freeze].freeze].freeze].freeze].freeze,
    8026=>[[286,219504,"Stefan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",9,12,9,13,2,[[:GRIMMSNARL,0,45,0,%i[SUCKERPUNCH TORMENT DARKPULSE NASTYPLOT].freeze].freeze].freeze].freeze,[287,219505,"Jordi",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",17,21,17,22,2,[[:LARVESTA,0,45,0,%i[BUGBITE SCREECH LEECHLIFE BUGBUZZ].freeze].freeze,[:EELEKTRIK,0,45,0,%i[BIND ACID DISCHARGE THUNDERBOLT].freeze].freeze].freeze].freeze,[331,218455,"Desiree",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",27,24,27,23,8,[[:GOTHITELLE,0,44,1,%i[HYPNOSIS FAKETEARS PSYCHUP PSYCHIC].freeze].freeze].freeze].freeze,[332,218456,"Ester",:PALDEAN_SV_OFFICE_WORKER_WOMAN,"NPC_SV_Office_Woman",29,21,28,21,4,[[:MEDICHAM,0,45,0,%i[HIGHJUMPKICK PSYCHUP ACUPRESSURE POWERTRICK].freeze].freeze].freeze].freeze,[352,218457,"Tatiana",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",44,17,43,17,4,[[:WIGGLYTUFF,0,50,1,%i[DOUBLEEDGE BODYSLAM CHARM PLAYROUGH].freeze].freeze,[:KRICKETUNE,0,50,0,%i[BUGBUZZ SWORDSDANCE GIGAIMPACT GIGADRAIN].freeze].freeze,[:GRUMPIG,0,50,0,%i[PSYCHIC PSYSHOCK HYPERVOICE CALMMIND].freeze].freeze].freeze].freeze].freeze,
    8038=>[[288,220082,"Malak",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",45,25,44,25,4,[[:MIMIKYU,0,26,0,%i[SHADOWSNEAK DOUBLETEAM BABYDOLLEYES MIMIC].freeze].freeze].freeze].freeze,[345,220272,"Pol",:PALDEAN_SV_COURIER,"NPC_SV_Courier",31,19,31,20,2,[[:PELIPPER,0,27,0,%i[PROTECT SOAK WINGATTACK WATERPULSE].freeze].freeze].freeze].freeze].freeze,
    8021=>[[268,218829,"Xavier",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",65,23,64,23,4,[[:KIRLIA,0,23,0,%i[REFLECT PSYBEAM DISARMINGVOICE].freeze].freeze,[:NOIBAT,0,23,0,%i[ABSORB WINGATTACK].freeze].freeze,[:ZANGOOSE,0,23,0,%i[METALCLAW HONECLAWS SLASH POWERTRIP].freeze].freeze].freeze].freeze,[275,219638,"Valentin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",23,20,23,21,2,[[:BRAMBLIN,0,19,0,%i[ABSORB RAPIDSPIN BULLETSEED INFESTATION].freeze].freeze].freeze].freeze,[276,219639,"Mercedes",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",23,6,22,6,4,[[:RELLOR,0,18,0,%i[SANDATTACK STRUGGLEBUG ROLLOUT MUDSHOT].freeze].freeze].freeze].freeze,[280,220872,"Javier",:PALDEAN_SV_WORKER,"NPC_SV_Worker",11,17,11,18,2,[[:ROTOM,0,21,2,%i[THUNDERSHOCK CONFUSERAY CHARGE ELECTROBALL].freeze].freeze].freeze].freeze,[301,218715,"Eleonor",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",60,32,59,32,4,[[:SLOWPOKE,0,17,0,%i[WATERGUN YAWN CONFUSION DISABLE].freeze].freeze].freeze].freeze,[326,218507,"Isabella",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",66,40,67,40,6,[[:PSYDUCK,0,17,0,%i[CONFUSION FURYSWIPES WATERPULSE DISABLE].freeze].freeze].freeze].freeze,[340,218501,"Salvador",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",51,33,52,33,6,[[:MAREANIE,0,17,0,%i[PECK WIDEGUARD BITE VENOSHOCK].freeze].freeze].freeze].freeze].freeze,
    8024=>[[269,218869,"Victoria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",52,31,51,31,4,[[:TSAREENA,0,51,1,%i[STOMP TEETERDANCE AROMATICMIST LEAFSTORM].freeze].freeze].freeze].freeze,[270,218871,"Yanira",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",34,35,33,35,4,[[:KROOKODILE,0,47,0,%i[CRUNCH SANDSTORM FOULPLAY EARTHQUAKE].freeze].freeze].freeze].freeze,[277,219992,"Naia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",25,56,24,56,4,[[:LURANTIS,0,50,0,%i[SLASH XSCISSOR SYNTHESIS LEAFBLADE].freeze].freeze].freeze].freeze,[278,220254,"Aleix",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",38,55,37,55,4,[[:LOKIX,0,49,0,%i[THROATCHOP SUCKERPUNCH FIRSTIMPRESSION BOUNCE].freeze].freeze,[:TALONFLAME,0,49,0,%i[ACROBATICS AGILITY AERIALACE TAILWIND].freeze].freeze].freeze].freeze,[321,218866,"Gema",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",60,34,59,34,4,[[:DRAGALGE,0,56,0,%i[HYPERBEAM DRAGONPULSE].freeze,:NORMALGEM].freeze].freeze].freeze,[322,218870,"Guillermo",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",44,36,43,36,4,[[:PUPITAR,0,50,0,%i[EARTHQUAKE STONEEDGE THRASH SANDSTORM].freeze].freeze,[:SLOWBRO,0,50,0,%i[SLACKOFF PSYCHIC PSYCHUP RAINDANCE].freeze].freeze,[:EELEKTROSS,0,50,0,%i[GASTROACID DISCHARGE COIL WILDCHARGE].freeze].freeze].freeze].freeze,[323,218872,"Backpacker Julio",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",33,46,32,46,4,[[:FLAREON,0,48,0,%i[FIREFANG FIRESPIN LAVAPLUME SCARYFACE].freeze].freeze].freeze].freeze,[351,218867,"Paloma",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",52,15,52,14,8,[[:NOIVERN,0,56,0,%i[DRAGONCLAW AERIALACE].freeze,:YACHEBERRY].freeze].freeze].freeze].freeze,
    8025=>[[273,219501,"Blanca",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",23,19,22,19,4,[[:BRUXISH,0,51,0,%i[AQUATAIL SCREECH PSYCHICFANGS WAVECRASH].freeze].freeze,[:FLORGES,0,51,1,%i[DISARMINGVOICE GRASSYTERRAIN MISTYTERRAIN MOONBLAST].freeze].freeze].freeze].freeze,[274,219502,"Ali",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",15,15,14,15,4,[[:BELLIBOLT,0,51,0,%i[WEATHERBALL ELECTRICTERRAIN SUCKERPUNCH ZAPCANNON].freeze].freeze].freeze].freeze,[282,218634,"Ana Maria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",28,13,27,13,4,[[:GENGAR,0,52,0,%i[NIGHTSHADE SUCKERPUNCH DARKPULSE SHADOWBALL].freeze].freeze,[:BRONZONG,0,52,2,%i[HEAVYSLAM IRONDEFENSE METALSOUND FUTURESIGHT].freeze].freeze].freeze].freeze,[302,219500,"Lola",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",8,21,8,20,8,[[:ARBOLIVA,0,50,0,%i[SEEDBOMB ENERGYBALL LEECHSEED TERRAINPULSE].freeze].freeze].freeze].freeze].freeze,
    8013=>[[201,217949,"Alba",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",32,33,32,32,8,[[:PICHU,0,9,0,%i[TAILWHIP THUNDERSHOCK PLAYNICE SWEETKISS].freeze].freeze].freeze].freeze,[204,218026,"Aday",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",51,30,51,31,2,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze].freeze].freeze,[242,217953,"Raul",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",26,20,26,21,2,[[:MASCHIFF,0,11,0,%i[SCARYFACE LICK SNARL HONECLAWS].freeze].freeze].freeze].freeze,[243,217978,"Alessandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",35,25,35,26,2,[[:SHROOMISH,0,10,0,%i[TACKLE ABSORB STUNSPORE LEECHSEED].freeze].freeze].freeze].freeze,[244,218044,"Noa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,35,54,34,8,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze,[:DRIFLOON,0,8,0,%i[FOCUSENERGY GUST ASTONISH].freeze].freeze].freeze].freeze,[245,218051,"Roi",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",39,43,39,42,8,[[:KRICKETOT,0,8,0,%i[TACKLE GROWL STRUGGLEBUG].freeze].freeze].freeze].freeze,[248,218605,"Manuel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,30,37,30,6,[[:SPEWPA,0,9,0,%i[PROTECT HARDEN].freeze].freeze].freeze].freeze,[260,217943,"David",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",25,35,25,34,8,[[:PHANPY,0,9,0,%i[TACKLE GROWL DEFENSECURL FLAIL].freeze].freeze].freeze].freeze,[303,219839,"Angelines",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",6,37,6,36,8,[[:COMBEE,0,11,0,%i[GUST SWEETSCENT BUGBITE STRUGGLEBUG].freeze].freeze,[:SMOLIV,0,11,0,%i[SWEETSCENT ABSORB GROWTH RAZORLEAF].freeze].freeze].freeze].freeze,[333,218062,"Carlos",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",42,46,41,46,4,[[:TADBULB,0,11,0,%i[TACKLE MUDSLAP THUNDERSHOCK WATERGUN].freeze].freeze].freeze].freeze,[334,218067,"Alex",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",61,37,61,38,2,[[:GROWLITHE,0,12,1,%i[EMBER HOWL BITE FLAMEWHEEL].freeze].freeze,[:SABLEYE,0,12,0,%i[LEER ASTONISH SHADOWSNEAK FAKEOUT].freeze].freeze].freeze].freeze,[335,219451,"Angel",:PALDEAN_SV_COURIER,"NPC_SV_Courier",31,39,31,38,8,[[:PSYDUCK,0,14,0,%i[WATERGUN CONFUSION FURYSWIPES WATERPULSE].freeze].freeze,[:MASCHIFF,0,14,0,%i[LICK SNARL HONECLAWS BITE].freeze].freeze,[:MUDBRAY,0,14,0,%i[ROCKSMASH IRONDEFENSE DOUBLEKICK BULLDOZE].freeze,:ORANBERRY].freeze].freeze].freeze].freeze,
    8014=>[[202,218741,"Laura",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",43,13,42,13,4,[[:VIVILLON,5,12,0,%i[STUNSPORE SLEEPPOWDER STRUGGLEBUG LIGHTSCREEN].freeze].freeze].freeze].freeze,[205,218432,"Cristina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,21,53,21,4,[[:GASTLY,0,13,0,%i[LICK HYPNOSIS MEANLOOK PAYBACK].freeze].freeze,[:MURKROW,0,13,0,%i[PECK ASTONISH GUST HAZE].freeze].freeze].freeze].freeze,[206,219002,"Nora",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",51,22,51,21,8,[[:LUVDISC,0,14,1,%i[CHARM WATERGUN AGILITY WISH].freeze].freeze].freeze].freeze,[207,218858,"Amaia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",60,20,60,19,8,[[:HAPPINY,0,13,1,%i[COPYCAT DEFENSECURL SWEETKISS DISARMINGVOICE].freeze].freeze].freeze].freeze,[240,217867,"Martina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",11,36,10,36,4,[[:ARROKUDA,0,11,0,%i[PECK AQUAJET FURYATTACK].freeze].freeze].freeze].freeze,[241,217881,"Alicia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",24,28,23,28,4,[[:IGGLYBUFF,0,11,1,%i[SING COPYCAT DEFENSECURL SWEETKISS].freeze].freeze].freeze].freeze,[247,218402,"Miguel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",16,29,15,29,4,[[:CRABRAWLER,0,12,0,%i[VISEGRIP ROCKSMASH LEER].freeze].freeze].freeze].freeze,[249,218712,"Benjamin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",33,22,32,22,4,[[:SUNKERN,0,12,0,%i[TACKLE GROWTH ABSORB MEGADRAIN].freeze].freeze,[:BONSLY,0,12,0,%i[COPYCAT FLAIL ROCKTHROW BLOCK].freeze].freeze].freeze].freeze,[250,218730,"Noelia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",43,23,42,23,4,[[:TOXEL,0,13,0,%i[FLAIL BELCH NUZZLE TEARFULLOOK].freeze].freeze].freeze].freeze,[251,218965,"Clara",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,8,35,8,4,[[:HOPPIP,0,17,0,%i[STUNSPORE SLEEPPOWDER BULLETSEED SYNTHESIS].freeze].freeze,[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze,[:BARBOACH,0,17,0,%i[MUDSLAP REST SNORE WATERPULSE].freeze].freeze].freeze].freeze,[252,218986,"Rayan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,31,57,31,4,[[:DIGLETT,0,15,0,%i[SANDATTACK GROWL ASTONISH MUDSLAP].freeze].freeze,[:LUXIO,0,15,0,%i[LEER THUNDERSHOCK CHARGE BITE].freeze].freeze].freeze].freeze,[263,218713,"Adrian",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",39,5,38,5,4,[[:LITLEO,0,15,1,%i[EMBER WORKUP HEADBUTT NOBLEROAR].freeze].freeze].freeze].freeze,[264,218725,"Andrea",:PALDEAN_SV_MODEL,"NPC_SV_Model",37,22,36,22,4,[[:FLABEBE,0,12,1,%i[VINEWHIP TACKLE FAIRYWIND SAFEGUARD].freeze].freeze].freeze].freeze,[271,219006,"Irene",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",30,8,29,8,4,[[:FIDOUGH,0,14,0,%i[LICK TAILWHIP COVET BITE].freeze].freeze].freeze].freeze,[281,217885,"Arnau",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",26,35,25,35,4,[[:LARVITAR,0,12,0,%i[ROCKTHROW PAYBACK BITE SCARYFACE].freeze].freeze].freeze].freeze,[304,217891,"Severino",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",29,25,28,25,4,[[:JIGGLYPUFF,0,17,1,%i[STOCKPILE SPITUP SWALLOW ROUND].freeze].freeze,[:SKIDDO,0,17,0,%i[RAZORLEAF TACKLE TAILWHIP GROWTH].freeze,:LEFTOVERS].freeze].freeze].freeze].freeze,
    8036=>[[203,220258,"Jan",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",30,55,30,54,8,[[:RAICHU,0,53,0,%i[TAILWHIP DOUBLETEAM LIGHTSCREEN THUNDERBOLT].freeze].freeze].freeze].freeze,[228,218698,"Leandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",46,50,45,50,4,[[:MISMAGIUS,0,53,0,%i[MAGICALLEAF POWERGEM PHANTOMFORCE MYSTICALFIRE].freeze].freeze].freeze].freeze,[290,218254,"Valentina",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",52,55,52,54,8,[[:ARBOLIVA,0,53,0,%i[ENERGYBALL LEECHSEED TERRAINPULSE PETALBLIZZARD].freeze].freeze].freeze].freeze,[348,220257,"Ricardo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",55,50,55,51,2,[[:TSAREENA,0,53,1,%i[STOMP TEETERDANCE AROMATICMIST LEAFSTORM].freeze].freeze,[:FLORGES,0,53,1,%i[DISARMINGVOICE GRASSYTERRAIN MISTYTERRAIN MOONBLAST].freeze].freeze].freeze].freeze].freeze,
    8020=>[[208,220193,"Ander",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",55,31,56,31,6,[[:BERGMITE,0,30,0,%i[BITE ICEFANG IRONDEFENSE RECOVER].freeze].freeze].freeze].freeze,[253,219368,"Coral",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",27,42,28,42,6,[[:DEDENNE,0,29,0,%i[CHARGE THUNDERSHOCK CHARM PARABOLICCHARGE].freeze].freeze].freeze].freeze,[265,219365,"Tomas",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",17,33,18,33,6,[[:SWALOT,0,29,0,%i[AMNESIA ACIDSPRAY ENCORE TOXIC].freeze].freeze].freeze].freeze,[266,219366,"Salma",:PALDEAN_SV_MODEL,"NPC_SV_Model",8,34,8,33,8,[[:ZORUA,0,29,0,%i[SCARYFACE TAUNT KNOCKOFF FAKETEARS].freeze].freeze,[:DRIFBLIM,0,29,0,%i[SHADOWBALL SPITUP SWALLOW STOCKPILE].freeze].freeze].freeze].freeze,[267,219698,"Elsa",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",33,36,33,35,8,[[:PERSIAN,0,29,0,%i[PAYDAY BITE TAUNT ASSURANCE].freeze].freeze].freeze].freeze,[289,220195,"Alfonso",:PALDEAN_SV_COURIER,"NPC_SV_Courier",65,21,64,21,4,[[:ALTARIA,0,35,0,%i[DRAGONBREATH SAFEGUARD SING COTTONGUARD].freeze].freeze,[:GOGOAT,0,35,0,%i[TAKEDOWN BULLDOZE SEEDBOMB BULKUP].freeze].freeze,[:DREDNAW,0,35,0,%i[CRUNCH RAZORSHELL ROCKPOLISH TAKEDOWN].freeze].freeze].freeze].freeze,[306,220194,"Daniel",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",53,23,52,23,4,[[:SNEASEL,0,32,0,%i[QUICKATTACK METALCLAW ICYWIND FURYSWIPES].freeze].freeze,[:ZANGOOSE,0,32,0,%i[SLASH POWERTRIP CRUSHCLAW FALSESWIPE].freeze].freeze].freeze].freeze,[349,219433,"Isaac",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",46,41,46,40,8,[[:MAGNETON,0,30,2,%i[GYROBALL SPARK SCREECH MAGNETRISE].freeze].freeze].freeze].freeze].freeze,
    8018=>[[211,218132,"Yasmin",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",50,33,49,33,4,[[:TEDDIURSA,0,16,0,%i[FLING BABYDOLLEYES FURYSWIPES PAYBACK].freeze].freeze,[:TINKATINK,0,16,1,%i[BABYDOLLEYES METALCLAW COVET ROCKSMASH].freeze].freeze].freeze].freeze,[212,218134,"Nuria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",63,35,62,35,4,[[:DUNSPARCE,0,16,0,%i[MUDSLAP ROLLOUT GLARE SCREECH].freeze].freeze].freeze].freeze,[213,218411,"Jon",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",35,34,34,34,4,[[:MEDITITE,0,15,0,%i[WORKUP DETECT ENDURE FEINT].freeze].freeze].freeze].freeze,[214,218893,"Tristan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",50,67,51,67,6,[[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze].freeze].freeze,[215,219556,"Alejandra",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",23,29,24,29,6,[[:DREEPY,0,16,0,%i[BITE QUICKATTACK ASTONISH INFESTATION].freeze].freeze].freeze].freeze,[221,219696,"Leo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",51,72,52,72,6,[[:PINCURCHIN,0,17,0,%i[THUNDERSHOCK WATERGUN CHARGE FURYATTACK].freeze].freeze].freeze].freeze,[231,220179,"Isabel",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",20,27,20,26,8,[[:SINISTEA,0,15,2,%i[WITHDRAW ASTONISH AROMATICMIST MEGADRAIN].freeze].freeze].freeze].freeze,[261,218126,"Candina",:PALDEAN_SV_MODEL,"NPC_SV_Model",37,46,37,47,2,[[:OINKOLOGNE,1,20,1,%i[ZENHEADBUTT IRONHEAD PLAYROUGH BULLETSEED].freeze].freeze,[:LUXIO,0,20,0,%i[THUNDERFANG FIREFANG ICEFANG PSYCHICFANGS].freeze].freeze].freeze].freeze,[272,219481,"Nicolas",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",48,71,49,71,6,[[:DITTO,0,17,2,%i[TRANSFORM].freeze].freeze].freeze].freeze,[311,218133,"Alfredo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",76,19,76,20,2,[[:MAGIKARP,0,16,0,%i[SPLASH TACKLE].freeze].freeze,[:ARROKUDA,0,16,0,%i[PECK AQUAJET FURYATTACK BITE].freeze].freeze].freeze].freeze,[312,218638,"Elena",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",90,52,89,52,4,[[:MAREEP,0,14,0,%i[GROWL THUNDERWAVE THUNDERSHOCK COTTONSPORE].freeze].freeze].freeze].freeze,[313,218746,"Backpacker Mateo",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",42,42,42,41,8,[[:EEVEE,0,15,0,%i[COVET SANDATTACK QUICKATTACK BABYDOLLEYES].freeze].freeze].freeze].freeze,[314,218895,"Neizan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",64,57,64,58,2,[[:VENONAT,0,14,0,%i[DISABLE SUPERSONIC CONFUSION POISONPOWDER].freeze].freeze].freeze].freeze,[315,219303,"Esteban",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",76,53,76,54,2,[[:RIOLU,0,14,0,%i[ENDURE FEINT METALCLAW COUNTER].freeze].freeze].freeze].freeze,[316,219373,"Felipe",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",95,2,95,3,2,[[:GULPIN,0,17,0,%i[POISONGAS SLUDGE AMNESIA ACIDSPRAY].freeze].freeze,[:MAGNEMITE,0,17,2,%i[SUPERSONIC THUNDERWAVE ELECTROBALL GYROBALL].freeze].freeze].freeze].freeze,[317,219375,"Backpacker Kevin",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",96,10,96,11,2,[[:GIRAFARIG,0,17,0,%i[GUARDSWAP CONFUSION ASSURANCE STOMP].freeze].freeze].freeze].freeze,[318,219390,"Aroa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",69,55,69,56,2,[[:SHUPPET,0,14,0,%i[ASTONISH SCREECH NIGHTSHADE SPITE].freeze].freeze].freeze].freeze,[319,219391,"Yeray",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",73,59,73,60,2,[[:FLETCHLING,0,14,0,%i[GROWL PECK QUICKATTACK EMBER].freeze].freeze].freeze].freeze,[320,220181,"Youngster Hernan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",11,32,12,32,6,[[:STUNKY,0,15,0,%i[SMOKESCREEN ACIDSPRAY FURYSWIPES FOCUSENERGY].freeze].freeze].freeze].freeze,[343,218673,"Maya",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",15,29,16,29,6,[[:FOMANTIS,0,14,0,%i[FURYCUTTER LEAFAGE GROWTH INGRAIN].freeze].freeze].freeze].freeze,[344,218668,"Maren",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",43,70,43,69,8,[[:PIKACHU,0,17,0,%i[THUNDERWAVE DOUBLETEAM ELECTROBALL FEINT].freeze].freeze,[:MISDREAVUS,0,17,0,%i[GROWL CONFUSION ASTONISH CONFUSERAY].freeze].freeze].freeze].freeze].freeze,
    8022=>[[216,219589,"Beatriz",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",28,41,27,41,4,[[:ALOMOMOLA,0,20,0,%i[AQUARING AQUAJET HELPINGHAND WIDEGUARD].freeze].freeze].freeze].freeze,[279,220870,"Rebeca",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",18,31,17,31,4,[[:SKRELP,0,26,0,%i[WATERGUN TAILWHIP DOUBLETEAM POISONTAIL].freeze].freeze,[:SWABLU,0,26,0,%i[FURYATTACK ROUND DRAGONBREATH SAFEGUARD].freeze].freeze,[:GOOMY,0,26,0,%i[DRAGONBREATH PROTECT FLAIL WATERPULSE].freeze].freeze].freeze].freeze,[284,218856,"Ramon",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",25,31,24,31,4,[[:RUFFLET,0,23,0,%i[PECK HONECLAWS WINGATTACK TAILWIND].freeze].freeze,[:DREDNAW,0,23,0,%i[CRUNCH ROCKPOLISH RAZORSHELL HEADBUTT].freeze].freeze].freeze].freeze,[328,219319,"Cristian",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",42,20,41,20,4,[[:KLEFKI,0,22,0,%i[FAIRYWIND TORMENT FAIRYLOCK METALSOUND].freeze].freeze].freeze].freeze].freeze,
    8040=>[[217,219405,"Marcos",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",56,29,57,29,6,[[:PAWMOT,0,35,0,%i[SPARK ARMTHRUST THUNDERWAVE SLAM].freeze].freeze].freeze].freeze,[229,219989,"Abraham",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",59,40,59,41,2,[[:CACTURNE,0,36,0,%i[INGRAIN PAYBACK SPIKES SUCKERPUNCH].freeze].freeze,[:WUGTRIO,0,36,0,%i[WATERPULSE HEADBUTT TRIPLEDIVE DIG].freeze].freeze].freeze].freeze,[230,220079,"Denis",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,42,59,42,6,[[:MORGREM,0,35,0,%i[SWAGGER SUCKERPUNCH TORMENT DARKPULSE].freeze].freeze,[:KILOWATTREL,0,35,0,%i[SPARK UPROAR ROOST DUALWINGBEAT].freeze].freeze].freeze].freeze,[292,219243,"Elisabet",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",30,20,30,21,2,[[:ALTARIA,0,37,0,%i[DRAGONBREATH SAFEGUARD SING COTTONGUARD].freeze].freeze].freeze].freeze,[293,219402,"Hiker Manuela",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",53,14,52,14,4,[[:CAMERUPT,0,41,0,%i[EARTHPOWER CURSE TAKEDOWN YAWN].freeze].freeze,[:DEDENNE,0,41,0,%i[DAZZLINGGLEAM DISCHARGE CHARM DRAININGKISS].freeze].freeze,[:VELUZA,0,42,0,%i[AQUAJET AQUACUTTER NIGHTSLASH PSYCHOCUT].freeze].freeze].freeze].freeze,[294,219407,"Martin",:PALDEAN_SV_COURIER,"NPC_SV_Courier",76,29,75,29,4,[[:TAUROS,1,37,0,%i[HEADBUTT SCARYFACE ZENHEADBUTT RAGINGBULL].freeze].freeze].freeze].freeze,[295,219705,"Teo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",68,44,68,45,2,[[:TAUROS,2,36,0,%i[HEADBUTT SCARYFACE ZENHEADBUTT RAGINGBULL].freeze].freeze].freeze].freeze,[296,219716,"Anna",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",71,29,71,28,8,[[:DRAGONAIR,0,37,0,%i[DRAGONTAIL AGILITY SLAM AQUATAIL].freeze].freeze].freeze].freeze,[297,220156,"Tania",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",48,40,48,39,8,[[:LUMINEON,0,35,0,%i[WATERPULSE ATTRACT SAFEGUARD AQUARING].freeze].freeze,[:FROSLASS,0,35,1,%i[DRAININGKISS ICYWIND FROSTBREATH CONFUSERAY].freeze].freeze].freeze].freeze,[298,220168,"Luisa",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",36,42,36,43,2,[[:ARCTIBAX,0,35,0,%i[DRAGONBREATH FOCUSENERGY BITE ICEFANG].freeze].freeze].freeze].freeze,[299,220170,"Silvia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",43,38,43,37,8,[[:TOEDSCRUEL,0,35,0,%i[SCREECH MUDSHOT HEX SEEDBOMB].freeze].freeze].freeze].freeze,[300,220621,"Roger",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",42,42,42,41,8,[[:PRIMEAPE,0,35,0,%i[CROSSCHOP ASSURANCE THRASH RAGEFIST].freeze].freeze].freeze].freeze].freeze,
    8017=>[[220,218490,"Rocio",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",31,9,32,9,6,[[:BRAMBLEGHAST,0,41,0,%i[MEGADRAIN DISABLE PHANTOMFORCE GIGADRAIN].freeze].freeze].freeze].freeze,[324,218471,"Eric",:PALDEAN_SV_WORKER,"NPC_SV_Worker",47,36,46,36,4,[[:RAICHU,0,43,0,%i[THUNDERBOLT ELECTRICTERRAIN FOCUSBLAST PLAYROUGH].freeze].freeze,[:LUXRAY,0,43,0,%i[THUNDERFANG ICEFANG LIGHTSCREEN THUNDER].freeze].freeze,[:EELEKTROSS,0,44,0,%i[THUNDERBOLT FLAMETHROWER LIQUIDATION ROCKTOMB].freeze].freeze].freeze].freeze,[325,218491,"Paul",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",19,3,19,2,8,[[:EISCUE,0,42,0,%i[HEADBUTT AMNESIA FREEZEDRY SNOWSCAPE].freeze].freeze].freeze].freeze].freeze,
    8019=>[[222,218889,"Yassin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",28,28,28,29,2,[[:SANDYGAST,0,23,0,%i[ASTONISH SANDTOMB MEGADRAIN SANDATTACK].freeze].freeze,[:MASQUERAIN,0,23,0,%i[SOAK GUST SCARYFACE AIRCUTTER].freeze].freeze].freeze].freeze,[223,220161,"Fatima",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",51,20,51,21,2,[[:GIRAFARIG,0,24,0,%i[ASSURANCE STOMP PSYBEAM AGILITY].freeze].freeze].freeze].freeze,[246,218252,"Abril",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",53,4,53,5,2,[[:SEVIPER,0,24,0,%i[SCREECH GLARE POISONFANG VENOSHOCK].freeze].freeze].freeze].freeze,[254,220293,"Virginia",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",58,13,59,13,6,[[:GABITE,0,24,0,%i[TACKLE DRAGONBREATH SANDTOMB BULLDOZE].freeze].freeze].freeze].freeze,[262,218700,"Aina",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",25,18,25,17,8,[[:KIRLIA,0,23,0,%i[DRAININGKISS TELEPORT PSYBEAM LIFEDEW].freeze].freeze].freeze].freeze,[285,218888,"Joaquin",:PALDEAN_SV_COURIER,"NPC_SV_Courier",21,27,22,27,6,[[:RUFFLET,0,23,0,%i[PECK HONECLAWS WINGATTACK TAILWIND].freeze].freeze].freeze].freeze].freeze,
    8023=>[[224,218912,"Lidia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",48,34,49,34,6,[[:KRICKETUNE,0,25,0,%i[GROWL ABSORB SING FOCUSENERGY].freeze].freeze].freeze].freeze,[283,218847,"Eva",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",50,54,50,55,2,[[:FLAPPLE,0,24,0,%i[LEECHSEED PROTECT DRAGONBREATH DRAGONDANCE].freeze].freeze].freeze].freeze,[305,218890,"Lorenzo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",17,41,16,41,4,[[:FINNEON,0,25,0,%i[WATERGUN RAINDANCE GUST WATERPULSE].freeze].freeze,[:QWILFISH,0,25,0,%i[FELLSTINGER MINIMIZE SPIKES BRINE].freeze].freeze].freeze].freeze,[336,218939,"Veronica",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",31,22,31,21,8,[[:GREEDENT,0,25,0,%i[STOCKPILE SPITUP SWALLOW BODYSLAM].freeze].freeze,[:GUMSHOOS,0,25,0,%i[PAYBACK WORKUP BITE MUDSLAP].freeze].freeze].freeze].freeze,[337,218914,"Judith",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",41,25,40,25,4,[[:FINIZEN,0,24,0,%i[FOCUSENERGY AQUAJET DOUBLEHIT DIVE].freeze].freeze].freeze].freeze,[338,218938,"Backpacker Lander",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",34,38,34,39,2,[[:IMPIDIMP,0,24,0,%i[METRONOME].freeze].freeze].freeze].freeze,[339,220643,"Marta",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",39,4,38,4,4,[[:APPLETUN,0,26,0,%i[LEECHSEED PROTECT BULLETSEED RECOVER].freeze].freeze].freeze].freeze,[341,218765,"Oliver",:PALDEAN_SV_WORKER,"NPC_SV_Worker",72,24,72,25,2,[[:VAROOM,0,23,0,%i[ASSURANCE SLUDGE GYROBALL HEADBUTT].freeze].freeze].freeze].freeze,[342,219430,"Dario",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",79,23,79,24,2,[[:GYARADOS,0,23,0,%i[ICEFANG BRINE SCARYFACE WATERFALL].freeze].freeze].freeze].freeze,[346,218924,"Efren",:PALDEAN_SV_WORKER,"NPC_SV_Worker",86,29,86,28,8,[[:STONJOURNER,0,23,0,%i[BLOCK ROCKPOLISH ROCKTOMB GRAVITY].freeze].freeze].freeze].freeze].freeze,
    8034=>[[225,218674,"Belen",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,37,37,37,6,[[:CAPSAKID,0,24,0,%i[RAZORLEAF SUNNYDAY BULLETSEED HEADBUTT].freeze].freeze,[:ORICORIO,2,24,1,%i[AIRCUTTER BATONPASS FEATHERDANCE ACROBATICS].freeze].freeze].freeze].freeze,[226,218758,"Ismael",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",60,26,59,26,4,[[:CLAUNCHER,0,23,0,%i[VISEGRIP FLAIL AQUAJET SMACKDOWN].freeze].freeze].freeze].freeze,[227,219175,"Claudia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",51,30,52,30,6,[[:DEERLING,2,22,0,%i[DOUBLEKICK LEECHSEED BULLETSEED TAKEDOWN].freeze].freeze,[:WIGGLYTUFF,0,22,1,%i[DOUBLEEDGE BODYSLAM CHARM PLAYROUGH].freeze].freeze].freeze].freeze,[291,219128,"Fabio",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",14,22,14,21,8,[[:HAWLUCHA,0,21,0,%i[DETECT AERIALACE ENCORE FEATHERDANCE].freeze].freeze].freeze].freeze,[307,218757,"Renardo",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",33,29,34,29,6,[[:GRIMER,0,23,0,%i[DISABLE SLUDGE MUDSHOT MINIMIZE].freeze].freeze].freeze].freeze,[308,218762,"Youngster Beltran",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",16,33,16,32,8,[[:BUIZEL,0,20,0,%i[SOAK QUICKATTACK WATERGUN BITE].freeze].freeze].freeze].freeze,[309,219003,"Luis",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",69,13,68,13,4,[[:BASCULIN,0,20,0,%i[FLAIL AQUAJET BITE SCARYFACE].freeze].freeze,[:PAWNIARD,0,20,0,%i[FURYCUTTER METALCLAW TORMENT SCARYFACE].freeze].freeze].freeze].freeze,[310,220868,"Elias",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",42,33,42,32,8,[[:BRELOOM,0,26,0,%i[MEGADRAIN HEADBUTT FEINT COUNTER].freeze].freeze,[:HERACROSS,0,27,0,%i[CLOSECOMBAT AERIALACE SWORDSDANCE ROCKTOMB].freeze,:FOCUSSASH].freeze].freeze].freeze,[327,219697,"Gregorio",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",39,15,39,16,2,[[:DRATINI,0,22,0,%i[TWISTER THUNDERWAVE DRAGONTAIL AGILITY].freeze].freeze].freeze].freeze].freeze,
  }.freeze
  VISUAL_OPEN_APPROACH={
    349=>[8020, 46, 41, 46, 40].freeze,
    350=>[8012, 27, 11, 27, 12].freeze,
    351=>[8024, 52, 15, 52, 14].freeze,
    352=>[8026, 44, 17, 43, 17].freeze,
    348=>[8036, 55, 50, 55, 51].freeze,
    345=>[8038, 31, 19, 31, 20].freeze,
    346=>[8023, 86, 29, 86, 28].freeze,
    343=>[8018, 15, 29, 16, 29].freeze,
    344=>[8018, 43, 70, 43, 69].freeze,
    340=>[8021, 51, 33, 52, 33].freeze,
    341=>[8023, 72, 24, 72, 25].freeze,
    342=>[8023, 79, 23, 79, 24].freeze,
    336=>[8023, 31, 22, 31, 21].freeze,
    337=>[8023, 41, 25, 40, 25].freeze,
    338=>[8023, 34, 38, 34, 39].freeze,
    339=>[8023, 39, 4, 38, 4].freeze,
    333=>[8013, 42, 46, 41, 46].freeze,
    334=>[8013, 61, 37, 61, 38].freeze,
    335=>[8013, 31, 39, 31, 38].freeze,
    331=>[8026, 27, 24, 27, 23].freeze,
    332=>[8026, 29, 21, 28, 21].freeze,
    329=>[8012, 36, 18, 35, 18].freeze,
    330=>[8012, 34, 15, 33, 15].freeze,
    328=>[8022, 42, 20, 41, 20].freeze,
    326=>[8021, 66, 40, 67, 40].freeze,
    327=>[8034, 39, 15, 39, 16].freeze,
    319=>[8018, 73, 59, 73, 60].freeze,
    320=>[8018, 11, 32, 12, 32].freeze,
    321=>[8024, 60, 34, 59, 34].freeze,
    322=>[8024, 44, 36, 43, 36].freeze,
    323=>[8024, 33, 46, 32, 46].freeze,
    324=>[8017, 47, 36, 46, 36].freeze,
    325=>[8017, 19, 3, 19, 2].freeze,
    304=>[8014, 29, 25, 28, 25].freeze,
    305=>[8023, 17, 41, 16, 41].freeze,
    306=>[8020, 53, 23, 52, 23].freeze,
    307=>[8034, 33, 29, 34, 29].freeze,
    308=>[8034, 16, 33, 16, 32].freeze,
    309=>[8034, 69, 13, 68, 13].freeze,
    310=>[8034, 42, 33, 42, 32].freeze,
    311=>[8018, 76, 19, 76, 20].freeze,
    312=>[8018, 90, 52, 89, 52].freeze,
    313=>[8018, 42, 42, 42, 41].freeze,
    314=>[8018, 64, 57, 64, 58].freeze,
    315=>[8018, 76, 53, 76, 54].freeze,
    316=>[8018, 95, 2, 95, 3].freeze,
    317=>[8018, 96, 10, 96, 11].freeze,
    318=>[8018, 69, 55, 69, 56].freeze,
    290=>[8036, 52, 55, 52, 54].freeze,
    291=>[8034, 14, 22, 14, 21].freeze,
    292=>[8040, 30, 20, 30, 21].freeze,
    293=>[8040, 53, 14, 52, 14].freeze,
    294=>[8040, 76, 29, 75, 29].freeze,
    295=>[8040, 68, 44, 68, 45].freeze,
    296=>[8040, 71, 29, 71, 28].freeze,
    297=>[8040, 48, 40, 48, 39].freeze,
    298=>[8040, 36, 42, 36, 43].freeze,
    299=>[8040, 43, 38, 43, 37].freeze,
    300=>[8040, 42, 42, 42, 41].freeze,
    301=>[8021, 60, 32, 59, 32].freeze,
    302=>[8025, 8, 21, 8, 20].freeze,
    303=>[8013, 6, 37, 6, 36].freeze,
    281=>[8014, 26, 35, 25, 35].freeze,
    282=>[8025, 28, 13, 27, 13].freeze,
    283=>[8023, 50, 54, 50, 55].freeze,
    284=>[8022, 25, 31, 24, 31].freeze,
    285=>[8019, 21, 27, 22, 27].freeze,
    286=>[8026, 9, 12, 9, 13].freeze,
    287=>[8026, 17, 21, 17, 22].freeze,
    288=>[8038, 45, 25, 44, 25].freeze,
    289=>[8020, 65, 21, 64, 21].freeze,
    268=>[8021, 65, 23, 64, 23].freeze,
    269=>[8024, 52, 31, 51, 31].freeze,
    270=>[8024, 34, 35, 33, 35].freeze,
    271=>[8014, 30, 8, 29, 8].freeze,
    272=>[8018, 48, 71, 49, 71].freeze,
    273=>[8025, 23, 19, 22, 19].freeze,
    274=>[8025, 15, 15, 14, 15].freeze,
    275=>[8021, 23, 20, 23, 21].freeze,
    276=>[8021, 23, 6, 22, 6].freeze,
    277=>[8024, 25, 56, 24, 56].freeze,
    278=>[8024, 38, 55, 37, 55].freeze,
    279=>[8022, 18, 31, 17, 31].freeze,
    280=>[8021, 11, 17, 11, 18].freeze,
    260=>[8013, 25, 35, 25, 34].freeze,
    261=>[8018, 37, 46, 37, 47].freeze,
    262=>[8019, 25, 18, 25, 17].freeze,
    263=>[8014, 39, 5, 38, 5].freeze,
    264=>[8014, 37, 22, 36, 22].freeze,
    265=>[8020, 17, 33, 18, 33].freeze,
    266=>[8020, 8, 34, 8, 33].freeze,
    267=>[8020, 33, 36, 33, 35].freeze,
    240=>[8014, 11, 36, 10, 36].freeze,
    241=>[8014, 24, 28, 23, 28].freeze,
    242=>[8013, 26, 20, 26, 21].freeze,
    243=>[8013, 35, 25, 35, 26].freeze,
    244=>[8013, 54, 35, 54, 34].freeze,
    245=>[8013, 39, 43, 39, 42].freeze,
    246=>[8019, 53, 4, 53, 5].freeze,
    247=>[8014, 16, 29, 15, 29].freeze,
    248=>[8013, 36, 30, 37, 30].freeze,
    249=>[8014, 33, 22, 32, 22].freeze,
    250=>[8014, 43, 23, 42, 23].freeze,
    251=>[8014, 36, 8, 35, 8].freeze,
    252=>[8014, 58, 31, 57, 31].freeze,
    253=>[8020, 27, 42, 28, 42].freeze,
    254=>[8019, 58, 13, 59, 13].freeze,
  }.freeze
  DX={2=>0,4=>-1,6=>1,8=>0}.freeze
  DY={2=>1,4=>0,6=>0,8=>-1}.freeze
  KEY=:paldea_route_trainer_pilot_qa

  # Fix only the battle labels whose class is already present in the compiled class name.
  R36_DISPLAY_NAMES={
    [8023,338,218938,:PALDEAN_SV_BACKPACKER].freeze=>"Lander".freeze,
    [8034,308,218762,:PALDEAN_SV_YOUNGSTER].freeze=>"Beltran".freeze,
    [8018,313,218746,:PALDEAN_SV_BACKPACKER].freeze=>"Mateo".freeze,
    [8018,317,219375,:PALDEAN_SV_BACKPACKER].freeze=>"Kevin".freeze,
    [8018,320,220181,:PALDEAN_SV_YOUNGSTER].freeze=>"Hernan".freeze,
    [8024,323,218872,:PALDEAN_SV_BACKPACKER].freeze=>"Julio".freeze,
  }.freeze
  def self.legacy_name(row); "Paldea: Trainer #{row[1]} #{row[2]} [QA]"; end
  def self.name(row); "#{legacy_name(row)} trainer(1)"; end
  LEGACY=%w[PaldeaRouteTrainerPilotQA PaldeaRouteTrainerR13QA PaldeaRouteTrainerR14QA PaldeaRouteTrainerR15QA PaldeaRouteTrainerR16QA PaldeaRouteTrainerR17QA].freeze
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.guard?(type)
    t=Thread.current[KEY]
    t && $game_map.equal?(t[0]) && $game_temp.equal?(t[1]) && t[2]==type
  end
  module ExactRoster
    def cue(win)
      if scope && PaldeaRouteTrainerR18QA.guard?(scope[:trainer].trainer_type)
        return PaldeaIntegrated.audio(PaldeaRouteTrainerR18QA::AUDIO[win ? 1 : 0],win)
      end
      super
    end
    def owner?(type)
      PaldeaRouteTrainerR18QA.guard?(type) || super
    end
  end

  def self.register_jan
    type=:PALDEA_QA_ROUTE_JAN
    return false if GameData::TrainerType.exists?(type)
    GameData::TrainerType.register({id:type,real_name:"Garçom",gender:0,base_money:30,skill_level:100,flags:[]})
    GameData::TrainerType.exists?(type)
  end
  def self.page(row,completed)
    p=RPG::Event::Page.new
    p.graphic.character_name=row[4]
    p.graphic.direction=row[9]
    p.walk_anime=true
    p.through=false
    p.trigger=completed ? 0 : 2
    if completed
      p.condition.self_switch_valid=true
      p.condition.self_switch_ch="A"
      p.list=[RPG::EventCommand.new(355,0,['pbMessage("Boa luta! Até a próxima.")']),RPG::EventCommand.new(0,0,[])]
    else
      p.list=[RPG::EventCommand.new(355,0,['PaldeaRouteTrainerR18QA.fight(@event_id,get_character(0))']),RPG::EventCommand.new(0,0,[])]
    end
    p
  end
  def self.install_event(id,map,tileset)
    return false unless ROWS[id] && @ready && clone? && PaldeaIntegrated.approved?(id)
    ROWS[id].each{|row| install_one(id,map,tileset,row)}
  end
  # Reviewed PDF: only matched eID, source pin, map and coordinate pair.
  # The NPC remains a blocking event (through=false), even on 385 ground.
  ATLAS_OPEN_SEATS={
    201=>[8013, 217949, 32, 33, 32, 32, :PALDEAN_SV_WAITRESS, "NPC_SV_Waitress", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    211=>[8018, 218132, 50, 33, 49, 33, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    212=>[8018, 218134, 63, 35, 62, 35, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    213=>[8018, 218411, 35, 34, 34, 34, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    214=>[8018, 218893, 50, 67, 51, 67, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    215=>[8018, 219556, 23, 29, 24, 29, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    216=>[8022, 219589, 28, 41, 27, 41, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    220=>[8017, 218490, 31, 9, 32, 9, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    221=>[8018, 219696, 51, 72, 52, 72, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    224=>[8023, 218912, 48, 34, 49, 34, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    242=>[8013, 217953, 26, 20, 26, 21, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    243=>[8013, 217978, 35, 25, 35, 26, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    244=>[8013, 218044, 54, 35, 54, 34, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    245=>[8013, 218051, 39, 43, 39, 42, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    248=>[8013, 218605, 36, 30, 37, 30, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    253=>[8020, 219368, 27, 42, 28, 42, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    260=>[8013, 217943, 25, 35, 25, 34, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    261=>[8018, 218126, 37, 46, 37, 47, :PALDEAN_SV_MODEL, "NPC_SV_Model", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    265=>[8020, 219365, 17, 33, 18, 33, :PALDEAN_SV_JANITOR, "NPC_SV_Janitor", 6, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    266=>[8020, 219366, 8, 34, 8, 33, :PALDEAN_SV_MODEL, "NPC_SV_Model", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    267=>[8020, 219698, 33, 36, 33, 35, :PALDEAN_SV_WAITRESS, "NPC_SV_Waitress", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    268=>[8021, 218829, 65, 23, 64, 23, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    269=>[8024, 218869, 52, 31, 51, 31, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    270=>[8024, 218871, 34, 35, 33, 35, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    272=>[8018, 219481, 48, 71, 49, 71, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    273=>[8025, 219501, 23, 19, 22, 19, :PALDEAN_SV_ARTIST, "NPC_SV_Artist", 4, :PaldeaAtlasRedMaskP27Map8025QA].freeze,
    274=>[8025, 219502, 15, 15, 14, 15, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasRedMaskP27Map8025QA].freeze,
    275=>[8021, 219638, 23, 20, 23, 21, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    276=>[8021, 219639, 23, 6, 22, 6, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    277=>[8024, 219992, 25, 56, 24, 56, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    278=>[8024, 220254, 38, 55, 37, 55, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    279=>[8022, 220870, 18, 31, 17, 31, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    280=>[8021, 220872, 11, 17, 11, 18, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    282=>[8025, 218634, 28, 13, 27, 13, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasRedMaskP27Map8025QA].freeze,
    283=>[8023, 218847, 50, 54, 50, 55, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    284=>[8022, 218856, 25, 31, 24, 31, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    286=>[8026, 219504, 9, 12, 9, 13, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    287=>[8026, 219505, 17, 21, 17, 22, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    288=>[8038, 220082, 45, 25, 44, 25, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasEightMapsFromFinalPdfQA].freeze,
    289=>[8020, 220195, 65, 21, 64, 21, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 4, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    290=>[8036, 218254, 52, 55, 52, 54, :PALDEA_QA_L5_COOK, "BluePaldeaAuthor_Cook", 8, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    292=>[8040, 219243, 30, 20, 30, 21, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    293=>[8040, 219402, 53, 14, 52, 14, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    294=>[8040, 219407, 76, 29, 75, 29, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    295=>[8040, 219705, 68, 44, 68, 45, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    296=>[8040, 219716, 71, 29, 71, 28, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    297=>[8040, 220156, 48, 40, 48, 39, :PALDEAN_SV_ARTIST, "NPC_SV_Artist", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    298=>[8040, 220168, 36, 42, 36, 43, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    299=>[8040, 220170, 43, 38, 43, 37, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    300=>[8040, 220621, 42, 42, 42, 41, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    301=>[8021, 218715, 60, 32, 59, 32, :PALDEA_QA_L5_COOK, "BluePaldeaAuthor_Cook", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    302=>[8025, 219500, 8, 21, 8, 20, :PALDEA_QA_L5_COOK, "BluePaldeaAuthor_Cook", 8, :PaldeaAtlasRedMaskP27Map8025QA].freeze,
    303=>[8013, 219839, 6, 37, 6, 36, :PALDEA_QA_L5_COOK, "BluePaldeaAuthor_Cook", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    305=>[8023, 218890, 17, 41, 16, 41, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    306=>[8020, 220194, 53, 23, 52, 23, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 4, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    311=>[8018, 218133, 76, 19, 76, 20, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    312=>[8018, 218638, 90, 52, 89, 52, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    313=>[8018, 218746, 42, 42, 42, 41, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    314=>[8018, 218895, 64, 57, 64, 58, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    315=>[8018, 219303, 76, 53, 76, 54, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    316=>[8018, 219373, 95, 2, 95, 3, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    317=>[8018, 219375, 96, 10, 96, 11, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    318=>[8018, 219390, 69, 55, 69, 56, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    319=>[8018, 219391, 73, 59, 73, 60, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    320=>[8018, 220181, 11, 32, 12, 32, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    321=>[8024, 218866, 60, 34, 59, 34, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    322=>[8024, 218870, 44, 36, 43, 36, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    323=>[8024, 218872, 33, 46, 32, 46, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 4, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    324=>[8017, 218471, 47, 36, 46, 36, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    325=>[8017, 218491, 19, 3, 19, 2, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    326=>[8021, 218507, 66, 40, 67, 40, :PALDEAN_SV_WAITRESS, "NPC_SV_Waitress", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    328=>[8022, 219319, 42, 20, 41, 20, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    329=>[8012, 217749, 36, 18, 35, 18, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    330=>[8012, 217776, 34, 15, 33, 15, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    331=>[8026, 218455, 27, 24, 27, 23, :PALDEAN_SV_ARTIST, "NPC_SV_Artist", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    332=>[8026, 218456, 29, 21, 28, 21, :PALDEAN_SV_OFFICE_WORKER_WOMAN, "NPC_SV_Office_Woman", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    333=>[8013, 218062, 42, 46, 41, 46, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    334=>[8013, 218067, 61, 37, 61, 38, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    335=>[8013, 219451, 31, 39, 31, 38, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    336=>[8023, 218939, 31, 22, 31, 21, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    337=>[8023, 218914, 41, 25, 40, 25, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    338=>[8023, 218938, 34, 38, 34, 39, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    339=>[8023, 220643, 39, 4, 38, 4, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    340=>[8021, 218501, 51, 33, 52, 33, :PALDEAN_SV_JANITOR, "NPC_SV_Janitor", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    341=>[8023, 218765, 72, 24, 72, 25, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    342=>[8023, 219430, 79, 23, 79, 24, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    343=>[8018, 218673, 15, 29, 16, 29, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    344=>[8018, 218668, 43, 70, 43, 69, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    345=>[8038, 220272, 31, 19, 31, 20, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 2, :PaldeaAtlasEightMapsFromFinalPdfQA].freeze,
    346=>[8023, 218924, 86, 29, 86, 28, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    348=>[8036, 220257, 55, 50, 55, 51, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    349=>[8020, 219433, 46, 41, 46, 40, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    350=>[8012, 218075, 27, 11, 27, 12, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    351=>[8024, 218867, 52, 15, 52, 14, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 8, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    352=>[8026, 218457, 44, 17, 43, 17, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
  }.freeze
  def self.atlas_open_seat?(id,map,tileset,row)
    eid,source,_,type,sprite,x,y,sx,sy,dir=row
    pin=ATLAS_OPEN_SEATS[eid]
    return false unless pin && pin[0,9]==[id,source,x,y,sx,sy,type,sprite,dir] &&
      (x-sx).abs+(y-sy).abs==1 && x+DX.fetch(dir,0)==sx && y+DY.fetch(dir,0)==sy &&
      Object.const_defined?(pin[9],false)
    atlas=Object.const_get(pin[9],false)
    return false unless atlas.instance_variable_get(:@enabled)==true
    return false unless map.data[x,y,0]==385 && map.data[sx,sy,0]==385 &&
      (1..2).all?{|layer|map.data[x,y,layer]==0 && map.data[sx,sy,layer]==0}
    (tileset.passages[385]&15)==0 && tileset.priorities[385]==0 &&
      tileset.terrain_tags[385]==0
  end
  def self.install_one(id,map,tileset,row)
    eid,_,_,_,_,x,y,sx,sy=row
    return reject(id,"geometry") unless [x,y,sx,sy].all?{|n|n>=0} && x<map.width && sx<map.width && y<map.height && sy<map.height
    if R20_IDS.include?(eid)
      return reject(id,"r20 art or roster not verified") unless @r20_ready[eid]
      return reject(id,"r20 collision module not verified") if R20_TERRAIN[eid] && !r20_map_ready?(id)
    end
    approved=VISUAL_OPEN_APPROACH[eid]==[id,x,y,sx,sy]
    # Approved 384 for the approach is opened by the pinned collision mask later in setup.
    # If the map came from a newer File D, exclusive dry cells can already be 385.
    standing=(map.data[x,y,0]==384 || approved && map.data[x,y,0]==385 || atlas_open_seat?(id,map,tileset,row))
    approach=(map.data[sx,sy,0]==385 || approved && map.data[sx,sy,0]==384)
    return reject(id,"geometry") unless standing && approach &&
      (1..2).all?{|l|map.data[x,y,l]==0 && map.data[sx,sy,l]==0} &&
      (tileset.passages[384]&15)==15 && (tileset.passages[385]&15)==0 &&
      tileset.terrain_tags[385]==0
    return reject(id,"collision") if map.events.key?(eid) ||
      map.events.values.any?{|e|[x,y]==[e.x,e.y] || [sx,sy]==[e.x,e.y]}
    map.events[eid]=build_event(row)
    Paldea02.note("L5_R18_BOUND map=#{id} event=#{eid} source=#{row[1]} pos=#{x},#{y} stance=#{sx},#{sy}")
    true
  end
  def self.build_event(row)
    ev=RPG::Event.new(row[5],row[6])
    ev.id=row[0]
    ev.name=name(row)
    ev.pages=[page(row,false),page(row,true)]
    ev
  end

  def self.replace_manual!(live,raw,row)
    eid=row[0]
    return false if $game_self_switches[[live.map_id,eid,"A"]]
    current=live.events[eid]
    previous=raw.events[eid]
    return false unless current.is_a?(Game_Event) && previous.is_a?(RPG::Event) &&
      current.instance_variable_get(:@event).equal?(previous) && current.id==eid &&
      previous.name==legacy_name(row) && current.name==legacy_name(row) &&
      current.trigger==0 && [current.x,current.y]==[row[5],row[6]] &&
      current.tempSwitches=={} && !current.starting &&
      !current.instance_variable_get(:@erased) && !current.instance_variable_get(:@move_route_forcing)
    replacement=build_event(row)
    # A restored page can have engine-added fields. Compare the event contract,
    # not incidental Marshal metadata written by the runtime.
    return false unless previous.id==eid && [previous.x,previous.y]==[row[5],row[6]] &&
      previous.pages.size==2
    before,after=previous.pages
    return false unless [before.trigger,after.trigger]==[0,0] &&
      !before.through && !after.through &&
      !before.condition.self_switch_valid && after.condition.self_switch_valid &&
      after.condition.self_switch_ch=="A"
    return false unless [before,after].all?{|p|
      p.graphic.character_name==row[4] && p.graphic.direction==row[9] &&
      p.list.map(&:code)==[355,0]}
    old_cmd=before.list[0].parameters
    return false unless LEGACY.any?{|klass| old_cmd==["#{klass}.fight(@event_id,get_character(0))"]} &&
      after.list[0].parameters==replacement.pages[1].list[0].parameters
    rebound=Game_Event.new(live.map_id,replacement,live)
    return false unless rebound.id==eid && rebound.trigger==2 && rebound.name==name(row)
    raw.events[eid]=replacement
    live.events[eid]=rebound
    live.need_refresh=true
    Paldea02.note("L5_R18_SIGHT_MIGRATED map=#{live.map_id} event=#{eid} source=#{row[1]}")
    true
  end

  def self.reject(id,reason)
    Paldea02.note("L5_R18_BLOCKED map=#{id} reason=#{reason}")
    false
  end
  def self.fight(id,event)
    map=$game_map
    p=$game_player
    temp=$game_temp
    row=map && ROWS.fetch(map.map_id,[]).find{|r| r[0]==id}
    return false unless @ready && clone? && row && p && temp && event && $game_self_switches
    eid,source,title,type,_,x,y,sx,sy,_,roster=row
    if R20_IDS.include?(eid)
      return false unless @r20_ready[eid]
      return false if R20_TERRAIN[eid] && !r20_map_ready?(map.map_id)
    end
    return false unless id==eid && map.events[id].equal?(event) &&
      [name(row),legacy_name(row)].include?(event.name) && event.x==x && event.y==y &&
      (p.x-x).abs+(p.y-y).abs==1 && map.data[p.x,p.y,0]==385
    seen=event.trigger==2 && event.name==name(row) && [p.x,p.y]==[sx,sy] &&
      pbEventFacesPlayer?(event,p,1)
    spoken=p.x+DX.fetch(p.direction,0)==x && p.y+DY.fetch(p.direction,0)==y
    return false unless seen || spoken
    key=[map.map_id,id,"A"]
    return false if $game_self_switches[key] || Thread.current[KEY] || temp.in_battle ||
      temp.player_transferring || !temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
    # The sixth value is optional; inherited five-value records still hold no item.
    expected=roster.map{|species,form,level,gender,moves,held|
      [species,form,level,gender,moves,held]}
    party=expected.map{|species,form,level,gender,moves,held|
      {species:species,form:form,level:level,gender:gender,moves:moves.dup,item:held,no_tera:true}}
    # Keep the historical title/IDs for cached QA events; only the battle label changes.
    display_title=(map.map_id==8012 && eid==330 && source==217776 && type==:PALDEAN_SV_YOUNGSTER) ? "Luka" : title
    # Preserve row/event identity and the existing diagnostic label. Change only the trainer's real_name.
    real_name=R36_DISPLAY_NAMES.fetch([map.map_id,eid,source,type],display_title)
    record=GameData::Trainer.new({id:[type,title,0],trainer_type:type,real_name:real_name,version:0,
      items:[],pokemon:party}).to_trainer
    actual=record.party.map{|foe| [foe.species,foe.form,foe.level,foe.gender,foe.moves.map(&:id),foe.item_id]}
    return reject(map.map_id,"roster or held item") unless actual==expected
    begin
      Thread.current[KEY]=[map,temp,type]
      if seen
        Paldea02.note("L5_R18_SIGHT_START source=#{source} map=#{map.map_id} player=#{p.x},#{p.y}")
        pbExclaim(event)
        pbTurnTowardEvent(p,event)
      end
      setBattleRule("single")
      %w[canLose cannotRun noPartner].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      Paldea02.note("L5_R18_BATTLE source=#{source} type=#{type} name=#{display_title} party=#{roster.map{|r| r[0,4].join(":")}.join(",")}")
      outcome=PaldeaIntegrated.with_audio(AUDIO) do
        PaldeaAndroidGymDuel.play(record) { TrainerBattle.start_core(record) }
      end
      Paldea02.note("L5_R18_RESULT source=#{source} native=#{outcome.inspect}")
      return false unless outcome==1 && $game_map.equal?(map) && $game_temp.equal?(temp) &&
        map.events[id].equal?(event) && !temp.player_transferring && !$game_self_switches[key]
      $game_self_switches[key]=true
      map.need_refresh=true
      true
    ensure
      temp.clear_battle_rules
      Thread.current[KEY]=nil
    end
  end
  # Game.load_map can restore a serialized Game_Map without calling Game_Map#setup.
  # Only add missing QA events; existing events and their switches stay untouched.
  module ReloadMissing
    def load_map(*args,**kwargs,&block)
      result=super
      PaldeaRouteTrainerR18QA.refresh_cached!($map_factory)
      result
    end
  end

  def self.refresh_cached!(factory)
    return false unless @ready && clone? && factory.is_a?(PokemonMapFactory)
    factory.maps.each do |live|
      next unless live.is_a?(Game_Map)
      rows=ROWS[live.map_id]
      next unless rows && PaldeaIntegrated.approved?(live.map_id) && live.events.is_a?(Hash)
      raw=live.instance_variable_get(:@map)
      next unless raw.is_a?(RPG::Map) && raw.events.is_a?(Hash)
      rows.each do |row|
        eid=row[0]
        if live.events.key?(eid) || raw.events.key?(eid)
          replace_manual!(live,raw,row)
          next
        end
        slots=[[row[5],row[6]],[row[7],row[8]]]
        next if live.events.values.any?{|ev| slots.include?([ev.x,ev.y])}
        # Validate using the live map's effective passage and terrain tables.
        next unless install_one(live.map_id,raw,live,row)
        added=raw.events[eid]
        begin
          rebound=Game_Event.new(live.map_id,added,live)
          raise "Unexpected event identity" unless rebound.id==eid && rebound.name==name(row) &&
            [rebound.x,rebound.y]==slots.first
          live.events[eid]=rebound
        rescue StandardError
          raw.events.delete(eid) if raw.events[eid].equal?(added) && !live.events.key?(eid)
          raise
        end
        live.need_refresh=true
        Paldea02.note("L5_R18_CONTINUE_BOUND map=#{live.map_id} event=#{eid}")
      end
    end
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("L5_R18_CONTINUE_SKIPPED",e)
    false
  end

  def self.register_extra
    return false if GameData::TrainerType.exists?(:PALDEA_QA_L5_STUDENT_M)
    return false if GameData::TrainerType.exists?(:PALDEA_QA_L5_HIKER_F)
    return false if GameData::TrainerType.exists?(:PALDEA_QA_L5_MUSICIAN)
    GameData::TrainerType.register({id: :PALDEA_QA_L5_STUDENT_M,real_name:"Estudante",gender:0,base_money:30,skill_level:100,flags:[]})
    GameData::TrainerType.register({id: :PALDEA_QA_L5_HIKER_F,real_name:"Montanhista",gender:1,base_money:30,skill_level:100,flags:[]})
    GameData::TrainerType.register({id: :PALDEA_QA_L5_MUSICIAN,real_name:"Musicista",gender:2,base_money:30,skill_level:100,flags:[]})
    true
  end

  def self.register_r21_pokemaniac
    type=:PALDEA_QA_L5_POKEMANIAC
    return false if GameData::TrainerType.exists?(type)
    GameData::TrainerType.register({id:type,real_name:"Poké Maniac",gender:0,base_money:30,skill_level:100,flags:[]})
    GameData::TrainerType.exists?(type)
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("L5_R21_CLASS_REFUSED_POKEMANIAC",e)
    false
  end

  def self.register_r23_cook
    type=:PALDEA_QA_L5_COOK
    return false if GameData::TrainerType.exists?(type)
    GameData::TrainerType.register({id:type,real_name:"Chef",gender:1,base_money:30,skill_level:100,flags:[]})
    GameData::TrainerType.exists?(type)
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("L5_R23_CLASS_REFUSED_COOK",e)
    false
  end

  def self.bind!
    return false unless clone? && defined?(PaldeaAndroidGymDuel) && defined?(PaldeaIntegrated)
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,pin|PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,32_000_000)}
    return false unless register_jan && register_extra
    valid_row=proc{|r| GameData::TrainerType.exists?(r[3]) &&
      r[10].all?{|s,f,l,g,m,held| GameData::Species.exists?(s) &&
        m.all?{|move|GameData::Move.exists?(move)} && (!held || GameData::Item.exists?(held))}}
    configured=ROWS.values.flatten(1)
    return false unless configured.reject{|r| R20_IDS.include?(r[0])}.all?{|r| valid_row.call(r)}
    @r20_ready={}
    r20_art={}
    R20_ART_PINS.each do |type,files|
      begin
        files.each{|path,pin|PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,32_000_000)}
        r20_art[type]=true
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("L5_R20_ART_REFUSED_#{type}",e)
        r20_art[type]=false
      end
    end
    r21_pokemaniac_ready=r20_art[:PALDEA_QA_L5_POKEMANIAC] && register_r21_pokemaniac
    r20_art[:PALDEA_QA_L5_POKEMANIAC]=r21_pokemaniac_ready
    r23_cook_ready=r20_art[:PALDEA_QA_L5_COOK] && register_r23_cook
    r20_art[:PALDEA_QA_L5_COOK]=r23_cook_ready
    configured.each do |r|
      next unless R20_IDS.include?(r[0])
      exact_forms=!R24_EXACT_IDS.include?(r[0]) || r[10].all? do |s,f,l,g,m,held|
        found=GameData::Species.get_species_form(s,f)
        found && found.species==s && found.form==f && l.is_a?(Integer) && l.between?(1,100) &&
          [0,1,2].include?(g) && (1..4).include?(m.length)
      end
      @r20_ready[r[0]]=exact_forms && valid_row.call(r) && r20_art.fetch(r[3],true)
    end
    PaldeaAndroidGymDuel.singleton_class.prepend(ExactRoster) unless PaldeaAndroidGymDuel.singleton_class.ancestors.include?(ExactRoster)
    @ready=true
    Game.singleton_class.prepend(ReloadMissing) unless Game.singleton_class.ancestors.include?(ReloadMissing)
    EventHandlers.add(:on_game_map_setup,:paldea_route_trainer_l5_r18,
      proc{|id,map,tileset|PaldeaRouteTrainerR18QA.install_event(id,map,tileset)})
    Paldea02.note("L5_R54RICARDO_READY fifty core; #{@r20_ready.values.count(true)} optional row pins ready")
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    Paldea02.fail_at("L5_R18_DISABLED",e)
    false
  end
end
# Serialized QA events from the prior builds can still call the old module name.
PaldeaRouteTrainerPilotQA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerPilotQA)
PaldeaRouteTrainerR13QA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerR13QA)
PaldeaRouteTrainerR14QA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerR14QA)
PaldeaRouteTrainerR15QA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerR15QA)
PaldeaRouteTrainerR16QA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerR16QA)
PaldeaRouteTrainerR17QA=PaldeaRouteTrainerR18QA unless defined?(PaldeaRouteTrainerR17QA)
PaldeaRouteTrainerR18QA.bind!

