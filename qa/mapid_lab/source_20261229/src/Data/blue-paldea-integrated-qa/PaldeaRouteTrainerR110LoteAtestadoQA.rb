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
  R20_IDS=[664,665,268,269,270,271,272,273,274,275,276,277,278,279,280,281,282,283,284,285,286,287,288,289,290,291,292,293,294,295,296,297,298,299,300,301,302,303,304,305,306,307,308,309,310,311,312,313,314,315,316,317,318,319,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338,339,340,341,342,343,344,345,346,348,349,350,351,352,353,400,401,501,502,503,504,402,403,505,506,507,354,355,356,357,358,359,405,508,509,510,404,406,407,511,513,514,500,408,409,360,362,410,361,411,412,413,363,521,522,523,524,650,651,520,525,527,528,529,526,374,414,415,375,416,417,418,376,419,420,421,530,377,378,422,423,424,425,426,427,428,430,431,432,433,434,435,550,551,552,553,554,555,556,557,559,560,561,562,563,564,565,566,569,570,571,572,574,575,567,568,531,532,533,534,652,653,654,655,656,657,658,659,660,661,662,663,438,439,440,436,441,442,443,558,573,666,445,446,667,668,669,670,437,444,535].freeze
  R24_EXACT_IDS=[664,665,304,305,306,307,308,309,310,311,312,313,314,315,316,317,318,319,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338,339,340,341,342,343,344,345,346,348,349,350,351,352,353,400,401,501,502,503,504,402,403,505,506,507,354,355,356,357,358,359,405,508,509,510,404,406,407,511,513,514,500,408,409,360,362,410,361,411,412,413,363,521,522,523,524,650,651,520,525,527,528,529,526,374,414,415,375,416,417,418,376,419,420,421,530,377,378,422,423,424,425,426,427,428,430,431,432,433,434,435,550,551,552,553,554,555,556,557,559,560,561,562,563,564,565,566,569,570,571,572,574,575,567,568,531,532,533,534,652,653,654,655,656,657,658,659,660,661,662,663,438,439,440,436,441,442,443,558,573,666,445,446,667,668,669,670,437,444,535].freeze
  R20_ART_PINS={
    :PALDEA_QA_L5_CABBIE=>{"Graphics/Characters/PALDEA_QA_L5_CABBIE.png"=>"6359e9fbc667d7690736cab9aaca260e4342a0196065240be11b202e969e94c5","Graphics/Trainers/PALDEA_QA_L5_CABBIE.png"=>"6b2bcdae19dc14b529f0e86806aa26f60c449827d67082c3601dc3406937c3db"}.freeze,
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
  R20_TERRAIN={269=>8024,270=>8024,273=>8025,274=>8025,277=>8024,278=>8024,282=>8025,283=>8023,284=>8022,286=>8026,287=>8026,288=>8038,290=>8036,291=>8034,292=>8040,293=>8040,294=>8040,295=>8040,296=>8040,297=>8040,298=>8040,299=>8040,300=>8040,301=>8021,302=>8025,303=>8013,304=>8014,305=>8023,306=>8020,307=>8034,308=>8034,309=>8034,310=>8034,311=>8018,312=>8018,313=>8018,314=>8018,315=>8018,316=>8018,317=>8018,318=>8018,319=>8018,320=>8018,321=>8024,322=>8024,323=>8024,324=>8017,325=>8017,326=>8021,327=>8034,328=>8022,329=>8012,330=>8012,331=>8026,332=>8026,333=>8013,334=>8013,335=>8013,336=>8023,337=>8023,338=>8023,339=>8023,340=>8021,341=>8023,342=>8023,343=>8018,344=>8018,345=>8038,346=>8023,348=>8036,349=>8020,350=>8012,351=>8024,352=>8026,353=>8012}.freeze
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
    8101=>[[664,219710,"Mihai",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",44,21,44,22,2,[[ :HARIYAMA,0,38,1,%i[BELLYDRUM DETECT SEISMICTOSS FOCUSPUNCH].freeze].freeze].freeze].freeze,[665,219852,"Triana",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",26,14,26,15,2,[[ :GOTHORITA,0,38,1,%i[PSYSHOCK HYPNOSIS FAKETEARS PSYCHUP].freeze].freeze].freeze].freeze].freeze,
    8012=>[[329,217749,"Carlota",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,18,35,18,4,[[:BOUNSWEET,0,5,1,%i[SPLASH PLAYNICE].freeze].freeze].freeze].freeze,[330,217776,"Youngster Luka",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",34,15,33,15,4,[[:CHEWTLE,0,5,0,%i[TACKLE WATERGUN].freeze].freeze].freeze].freeze,[350,218075,"Iker",:PALDEAN_SV_COURIER,"NPC_SV_Courier",27,11,27,12,2,[[:ROOKIDEE,0,6,0,%i[LEER PECK POWERTRIP].freeze].freeze].freeze].freeze,[353,217738,"Zahira",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",40,37,39,37,4,[[:LECHONK,0,5,0,%i[TACKLE TAILWHIP DISARMINGVOICE].freeze].freeze].freeze].freeze,[354,217729,"Youngster Elian",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",32,42,31,42,4,[[ :TAROUNTULA,0,5,0,%i[TACKLE STRINGSHOT STRUGGLEBUG].freeze].freeze].freeze].freeze,[355,218091,"Axel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",70,36,69,36,4,[[ :SQUAWKABILLY,0,7,0,%i[GROWL PECK MIMIC QUICKATTACK].freeze].freeze].freeze].freeze,[356,218081,"Alejandro",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",63,32,64,32,6,[[ :ROCKRUFF,0,11,0,%i[TACKLE LEER SANDATTACK DOUBLETEAM].freeze].freeze,[ :LECHONK,0,12,0,%i[TAILWHIP DISARMINGVOICE ECHOEDVOICE MUDSHOT].freeze].freeze,[ :MAKUHITA,0,12,0,%i[FOCUSENERGY SANDATTACK ARMTHRUST FAKEOUT].freeze].freeze].freeze].freeze,[357,217759,"Pere",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",26,24,25,24,4,[[ :AZURILL,0,4,0,%i[TAILWHIP WATERGUN SPLASH HELPINGHAND].freeze].freeze,[ :HOUNDOUR,0,5,0,%i[LEER EMBER HOWL].freeze].freeze].freeze].freeze,[358,217771,"Ruben",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",27,16,28,16,6,[[ :GULPIN,0,5,0,%i[POUND YAWN].freeze].freeze].freeze].freeze,[359,217778,"Alberto",:PALDEAN_SV_WORKER,"NPC_SV_Worker",44,11,44,10,8,[[ :SHINX,0,7,0,%i[TACKLE LEER THUNDERSHOCK].freeze].freeze].freeze].freeze,[360,217762,"Hiker Lucia",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",20,17,20,16,8,[[ :ROLYCOLY,0,7,0,%i[TACKLE SMOKESCREEN RAPIDSPIN].freeze].freeze].freeze].freeze,[361,217786,"Hiker Paula",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",22,9,22,10,2,[[ :SLAKOTH,0,7,0,%i[SCRATCH YAWN ENCORE].freeze].freeze].freeze].freeze].freeze,
    8026=>[[286,219504,"Stefan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",9,12,9,13,2,[[:GRIMMSNARL,0,45,0,%i[SUCKERPUNCH TORMENT DARKPULSE NASTYPLOT].freeze].freeze].freeze].freeze,[287,219505,"Jordi",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",17,21,17,22,2,[[:LARVESTA,0,45,0,%i[BUGBITE SCREECH LEECHLIFE BUGBUZZ].freeze].freeze,[:EELEKTRIK,0,45,0,%i[BIND ACID DISCHARGE THUNDERBOLT].freeze].freeze].freeze].freeze,[331,218455,"Desiree",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",27,24,27,23,8,[[:GOTHITELLE,0,44,1,%i[HYPNOSIS FAKETEARS PSYCHUP PSYCHIC].freeze].freeze].freeze].freeze,[332,218456,"Ester",:PALDEAN_SV_OFFICE_WORKER_WOMAN,"NPC_SV_Office_Woman",29,21,28,21,4,[[:MEDICHAM,0,45,0,%i[HIGHJUMPKICK PSYCHUP ACUPRESSURE POWERTRICK].freeze].freeze].freeze].freeze,[352,218457,"Tatiana",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",44,17,43,17,4,[[:WIGGLYTUFF,0,50,1,%i[DOUBLEEDGE BODYSLAM CHARM PLAYROUGH].freeze].freeze,[:KRICKETUNE,0,50,0,%i[BUGBUZZ SWORDSDANCE GIGAIMPACT GIGADRAIN].freeze].freeze,[:GRUMPIG,0,50,0,%i[PSYCHIC PSYSHOCK HYPERVOICE CALMMIND].freeze].freeze].freeze].freeze,[405,218458,"Jimena",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",22,7,22,6,8,[[ :SCOVILLAIN,0,46,0,%i[ZENHEADBUTT WORRYSEED CRUNCH SEEDBOMB].freeze].freeze,[ :HATTERENE,0,46,1,%i[HEALPULSE DAZZLINGGLEAM CALMMIND PSYCHIC].freeze].freeze].freeze].freeze].freeze,
    8038=>[[288,220082,"Malak",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",45,25,44,25,4,[[:MIMIKYU,0,26,0,%i[SHADOWSNEAK DOUBLETEAM BABYDOLLEYES MIMIC].freeze].freeze].freeze].freeze,[345,220272,"Pol",:PALDEAN_SV_COURIER,"NPC_SV_Courier",31,19,31,20,2,[[:PELIPPER,0,27,0,%i[PROTECT SOAK WINGATTACK WATERPULSE].freeze].freeze].freeze].freeze,[410,219388,"Unai",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",57,14,58,14,6,[[ :JUMPLUFF,0,32,0,%i[BULLETSEED LEECHSEED MEGADRAIN ACROBATICS].freeze].freeze,[ :PUPITAR,0,32,0,%i[STOMPINGTANTRUM SCREECH SMACKDOWN CRUNCH].freeze].freeze,[ :UMBREON,0,32,0,%i[CRUNCH TAUNT QUICKATTACK DOUBLEEDGE].freeze].freeze].freeze].freeze].freeze,
    8021=>[[268,218829,"Xavier",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",65,23,64,23,4,[[:KIRLIA,0,23,0,%i[REFLECT PSYBEAM DISARMINGVOICE].freeze].freeze,[:NOIBAT,0,23,0,%i[ABSORB WINGATTACK].freeze].freeze,[:ZANGOOSE,0,23,0,%i[METALCLAW HONECLAWS SLASH POWERTRIP].freeze].freeze].freeze].freeze,[275,219638,"Valentin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",23,20,23,21,2,[[:BRAMBLIN,0,19,0,%i[ABSORB RAPIDSPIN BULLETSEED INFESTATION].freeze].freeze].freeze].freeze,[276,219639,"Mercedes",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",23,6,22,6,4,[[:RELLOR,0,18,0,%i[SANDATTACK STRUGGLEBUG ROLLOUT MUDSHOT].freeze].freeze].freeze].freeze,[280,220872,"Javier",:PALDEAN_SV_WORKER,"NPC_SV_Worker",11,17,11,18,2,[[:ROTOM,0,21,2,%i[THUNDERSHOCK CONFUSERAY CHARGE ELECTROBALL].freeze].freeze].freeze].freeze,[301,218715,"Eleonor",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",60,32,59,32,4,[[:SLOWPOKE,0,17,0,%i[WATERGUN YAWN CONFUSION DISABLE].freeze].freeze].freeze].freeze,[326,218507,"Isabella",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",66,40,67,40,6,[[:PSYDUCK,0,17,0,%i[CONFUSION FURYSWIPES WATERPULSE DISABLE].freeze].freeze].freeze].freeze,[340,218501,"Salvador",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",51,33,52,33,6,[[:MAREANIE,0,17,0,%i[PECK WIDEGUARD BITE VENOSHOCK].freeze].freeze].freeze].freeze,[501,218959,"Mario",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",21,30,21,31,2,[[ :MURKROW,0,23,0,%i[GUST HAZE WINGATTACK NIGHTSHADE].freeze].freeze,[ :CROAGUNK,0,24,0,%i[FLATTER LOWKICK VENOSHOCK SUCKERPUNCH].freeze].freeze,[ :HOUNDOOM,0,24,0,%i[FIREFANG CRUNCH SNARL SCARYFACE].freeze].freeze].freeze].freeze,[503,220447,"Jorge",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",21,7,22,7,6,[[ :KOMALA,0,18,0,%i[SPITUP SWALLOW RAPIDSPIN YAWN].freeze].freeze].freeze].freeze,[504,218706,"Laia",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",77,25,76,25,4,[[ :APPLIN,0,20,0,%i[ASTONISH WITHDRAW].freeze].freeze].freeze].freeze,[525,218767,"Pablo",:PALDEA_QA_L5_CABBIE,"PALDEA_QA_L5_CABBIE",73,35,73,36,2,[[ :SQUAWKABILLY,0,18,0,%i[QUICKATTACK TORMENT AERIALACE FURYATTACK].freeze].freeze].freeze].freeze,[528,218702,"Saul",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",79,28,78,28,4,[[ :RIOLU,0,20,0,%i[COUNTER].freeze].freeze].freeze].freeze,[529,218705,"Felix",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",78,31,77,31,4,[[ :SUNFLORA,0,20,0,%i[MEGADRAIN LEECHSEED RAZORLEAF WORRYSEED].freeze].freeze].freeze].freeze,[530,219641,"Abel",:PALDEAN_SV_WORKER,"NPC_SV_Worker",29,12,29,13,2,[[ :GREEDENT,0,22,nil,%i[STOCKPILE SPITUP SWALLOW BODYSLAM].freeze].freeze].freeze].freeze].freeze,
    8024=>[[269,218869,"Victoria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",52,31,51,31,4,[[:TSAREENA,0,51,1,%i[STOMP TEETERDANCE AROMATICMIST LEAFSTORM].freeze].freeze].freeze].freeze,[270,218871,"Yanira",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",34,35,33,35,4,[[:KROOKODILE,0,47,0,%i[CRUNCH SANDSTORM FOULPLAY EARTHQUAKE].freeze].freeze].freeze].freeze,[277,219992,"Naia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",25,56,24,56,4,[[:LURANTIS,0,50,0,%i[SLASH XSCISSOR SYNTHESIS LEAFBLADE].freeze].freeze].freeze].freeze,[278,220254,"Aleix",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",38,55,37,55,4,[[:LOKIX,0,49,0,%i[THROATCHOP SUCKERPUNCH FIRSTIMPRESSION BOUNCE].freeze].freeze,[:TALONFLAME,0,49,0,%i[ACROBATICS AGILITY AERIALACE TAILWIND].freeze].freeze].freeze].freeze,[321,218866,"Gema",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",60,34,59,34,4,[[:DRAGALGE,0,56,0,%i[HYPERBEAM DRAGONPULSE].freeze,:NORMALGEM].freeze].freeze].freeze,[322,218870,"Guillermo",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",44,36,43,36,4,[[:PUPITAR,0,50,0,%i[EARTHQUAKE STONEEDGE THRASH SANDSTORM].freeze].freeze,[:SLOWBRO,0,50,0,%i[SLACKOFF PSYCHIC PSYCHUP RAINDANCE].freeze].freeze,[:EELEKTROSS,0,50,0,%i[GASTROACID DISCHARGE COIL WILDCHARGE].freeze].freeze].freeze].freeze,[323,218872,"Backpacker Julio",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",33,46,32,46,4,[[:FLAREON,0,48,0,%i[FIREFANG FIRESPIN LAVAPLUME SCARYFACE].freeze].freeze].freeze].freeze,[351,218867,"Paloma",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",52,15,52,14,8,[[:NOIVERN,0,56,0,%i[DRAGONCLAW AERIALACE].freeze,:YACHEBERRY].freeze].freeze].freeze,[374,220255,"Pedro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",40,57,40,58,2,[[ :ORANGURU,0,49,0,%i[NASTYPLOT ZENHEADBUTT TRICKROOM PSYCHIC].freeze].freeze,[ :GLALIE,0,49,0,%i[FROSTBREATH BITE ICEFANG SNOWSCAPE].freeze].freeze].freeze].freeze].freeze,
    8025=>[[273,219501,"Blanca",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",23,19,22,19,4,[[:BRUXISH,0,51,0,%i[AQUATAIL SCREECH PSYCHICFANGS WAVECRASH].freeze].freeze,[:FLORGES,0,51,1,%i[DISARMINGVOICE GRASSYTERRAIN MISTYTERRAIN MOONBLAST].freeze].freeze].freeze].freeze,[274,219502,"Ali",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",15,15,14,15,4,[[:BELLIBOLT,0,51,0,%i[WEATHERBALL ELECTRICTERRAIN SUCKERPUNCH ZAPCANNON].freeze].freeze].freeze].freeze,[282,218634,"Ana Maria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",28,13,27,13,4,[[:GENGAR,0,52,0,%i[NIGHTSHADE SUCKERPUNCH DARKPULSE SHADOWBALL].freeze].freeze,[:BRONZONG,0,52,2,%i[HEAVYSLAM IRONDEFENSE METALSOUND FUTURESIGHT].freeze].freeze].freeze].freeze,[302,219500,"Lola",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",8,21,8,20,8,[[:ARBOLIVA,0,50,0,%i[SEEDBOMB ENERGYBALL LEECHSEED TERRAINPULSE].freeze].freeze].freeze].freeze,[376,219351,"Fernando",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",32,24,31,24,4,[[ :TOXICROAK,0,53,0,%i[POISONJAB TOXIC NASTYPLOT SLUDGEBOMB].freeze].freeze,[ :TAUROS,1,53,0,%i[RAGINGBULL REST SWAGGER THRASH].freeze].freeze,[ :GALLADE,0,53,0,%i[PROTECT SWORDSDANCE PSYCHOCUT HEALPULSE].freeze].freeze].freeze].freeze].freeze,
    8013=>[[201,217949,"Alba",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",32,33,32,32,8,[[:PICHU,0,9,0,%i[TAILWHIP THUNDERSHOCK PLAYNICE SWEETKISS].freeze].freeze].freeze].freeze,[204,218026,"Aday",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",51,30,51,31,2,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze].freeze].freeze,[242,217953,"Raul",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",26,20,26,21,2,[[:MASCHIFF,0,11,0,%i[SCARYFACE LICK SNARL HONECLAWS].freeze].freeze].freeze].freeze,[243,217978,"Alessandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",35,25,35,26,2,[[:SHROOMISH,0,10,0,%i[TACKLE ABSORB STUNSPORE LEECHSEED].freeze].freeze].freeze].freeze,[244,218044,"Noa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,35,54,34,8,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze,[:DRIFLOON,0,8,0,%i[FOCUSENERGY GUST ASTONISH].freeze].freeze].freeze].freeze,[245,218051,"Roi",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",39,43,39,42,8,[[:KRICKETOT,0,8,0,%i[TACKLE GROWL STRUGGLEBUG].freeze].freeze].freeze].freeze,[248,218605,"Manuel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,30,37,30,6,[[:SPEWPA,0,9,0,%i[PROTECT HARDEN].freeze].freeze].freeze].freeze,[260,217943,"David",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",25,35,25,34,8,[[:PHANPY,0,9,0,%i[TACKLE GROWL DEFENSECURL FLAIL].freeze].freeze].freeze].freeze,[303,219839,"Angelines",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",6,37,6,36,8,[[:COMBEE,0,11,0,%i[GUST SWEETSCENT BUGBITE STRUGGLEBUG].freeze].freeze,[:SMOLIV,0,11,0,%i[SWEETSCENT ABSORB GROWTH RAZORLEAF].freeze].freeze].freeze].freeze,[333,218062,"Carlos",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",42,46,41,46,4,[[:TADBULB,0,11,0,%i[TACKLE MUDSLAP THUNDERSHOCK WATERGUN].freeze].freeze].freeze].freeze,[334,218067,"Alex",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",61,37,61,38,2,[[:GROWLITHE,0,12,1,%i[EMBER HOWL BITE FLAMEWHEEL].freeze].freeze,[:SABLEYE,0,12,0,%i[LEER ASTONISH SHADOWSNEAK FAKEOUT].freeze].freeze].freeze].freeze,[335,219451,"Angel",:PALDEAN_SV_COURIER,"NPC_SV_Courier",31,39,31,38,8,[[:PSYDUCK,0,14,0,%i[WATERGUN CONFUSION FURYSWIPES WATERPULSE].freeze].freeze,[:MASCHIFF,0,14,0,%i[LICK SNARL HONECLAWS BITE].freeze].freeze,[:MUDBRAY,0,14,0,%i[ROCKSMASH IRONDEFENSE DOUBLEKICK BULLDOZE].freeze,:ORANBERRY].freeze].freeze].freeze,[509,217972,"Simon",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",46,19,46,20,2,[[ :GIBLE,0,12,0,%i[TACKLE SANDTOMB SANDATTACK DRAGONBREATH].freeze].freeze].freeze].freeze,[510,218604,"Sergio",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",50,38,50,37,8,[[ :WOOPER,1,8,0,%i[TAILWHIP MUDSHOT TACKLE POISONTAIL].freeze].freeze].freeze].freeze].freeze,
    8014=>[[202,218741,"Laura",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",43,13,42,13,4,[[:VIVILLON,5,12,0,%i[STUNSPORE SLEEPPOWDER STRUGGLEBUG LIGHTSCREEN].freeze].freeze].freeze].freeze,[205,218432,"Cristina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,21,53,21,4,[[:GASTLY,0,13,0,%i[LICK HYPNOSIS MEANLOOK PAYBACK].freeze].freeze,[:MURKROW,0,13,0,%i[PECK ASTONISH GUST HAZE].freeze].freeze].freeze].freeze,[206,219002,"Nora",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",51,22,51,21,8,[[:LUVDISC,0,14,1,%i[CHARM WATERGUN AGILITY WISH].freeze].freeze].freeze].freeze,[207,218858,"Amaia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",60,20,60,19,8,[[:HAPPINY,0,13,1,%i[COPYCAT DEFENSECURL SWEETKISS DISARMINGVOICE].freeze].freeze].freeze].freeze,[240,217867,"Martina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",11,36,10,36,4,[[:ARROKUDA,0,11,0,%i[PECK AQUAJET FURYATTACK].freeze].freeze].freeze].freeze,[241,217881,"Alicia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",24,28,23,28,4,[[:IGGLYBUFF,0,11,1,%i[SING COPYCAT DEFENSECURL SWEETKISS].freeze].freeze].freeze].freeze,[247,218402,"Miguel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",16,29,15,29,4,[[:CRABRAWLER,0,12,0,%i[VISEGRIP ROCKSMASH LEER].freeze].freeze].freeze].freeze,[249,218712,"Benjamin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",33,22,32,22,4,[[:SUNKERN,0,12,0,%i[TACKLE GROWTH ABSORB MEGADRAIN].freeze].freeze,[:BONSLY,0,12,0,%i[COPYCAT FLAIL ROCKTHROW BLOCK].freeze].freeze].freeze].freeze,[250,218730,"Noelia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",43,23,42,23,4,[[:TOXEL,0,13,0,%i[FLAIL BELCH NUZZLE TEARFULLOOK].freeze].freeze].freeze].freeze,[251,218965,"Clara",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,8,35,8,4,[[:HOPPIP,0,17,0,%i[STUNSPORE SLEEPPOWDER BULLETSEED SYNTHESIS].freeze].freeze,[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze,[:BARBOACH,0,17,0,%i[MUDSLAP REST SNORE WATERPULSE].freeze].freeze].freeze].freeze,[252,218986,"Rayan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,31,57,31,4,[[:DIGLETT,0,15,0,%i[SANDATTACK GROWL ASTONISH MUDSLAP].freeze].freeze,[:LUXIO,0,15,0,%i[LEER THUNDERSHOCK CHARGE BITE].freeze].freeze].freeze].freeze,[263,218713,"Adrian",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",39,5,38,5,4,[[:LITLEO,0,15,1,%i[EMBER WORKUP HEADBUTT NOBLEROAR].freeze].freeze].freeze].freeze,[264,218725,"Andrea",:PALDEAN_SV_MODEL,"NPC_SV_Model",37,22,36,22,4,[[:FLABEBE,0,12,1,%i[VINEWHIP TACKLE FAIRYWIND SAFEGUARD].freeze].freeze].freeze].freeze,[271,219006,"Irene",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",30,8,29,8,4,[[:FIDOUGH,0,14,0,%i[LICK TAILWHIP COVET BITE].freeze].freeze].freeze].freeze,[281,217885,"Arnau",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",26,35,25,35,4,[[:LARVITAR,0,12,0,%i[ROCKTHROW PAYBACK BITE SCARYFACE].freeze].freeze].freeze].freeze,[304,217891,"Severino",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",29,25,28,25,4,[[:JIGGLYPUFF,0,17,1,%i[STOCKPILE SPITUP SWALLOW ROUND].freeze].freeze,[:SKIDDO,0,17,0,%i[RAZORLEAF TACKLE TAILWHIP GROWTH].freeze,:LEFTOVERS].freeze].freeze].freeze,[508,217880,"Backpacker Samuel",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",18,35,18,34,8,[[ :STARLY,0,11,0,%i[TACKLE GROWL QUICKATTACK WINGATTACK].freeze].freeze].freeze].freeze].freeze,
    8036=>[[203,220258,"Jan",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",30,55,30,54,8,[[:RAICHU,0,53,0,%i[TAILWHIP DOUBLETEAM LIGHTSCREEN THUNDERBOLT].freeze].freeze].freeze].freeze,[228,218698,"Leandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",46,50,45,50,4,[[:MISMAGIUS,0,53,0,%i[MAGICALLEAF POWERGEM PHANTOMFORCE MYSTICALFIRE].freeze].freeze].freeze].freeze,[290,218254,"Valentina",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",52,55,52,54,8,[[:ARBOLIVA,0,53,0,%i[ENERGYBALL LEECHSEED TERRAINPULSE PETALBLIZZARD].freeze].freeze].freeze].freeze,[348,220257,"Ricardo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",55,50,55,51,2,[[:TSAREENA,0,53,1,%i[STOMP TEETERDANCE AROMATICMIST LEAFSTORM].freeze].freeze,[:FLORGES,0,53,1,%i[DISARMINGVOICE GRASSYTERRAIN MISTYTERRAIN MOONBLAST].freeze].freeze].freeze].freeze,[413,220256,"Maria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",70,49,70,48,8,[[ :URSARING,0,53,0,%i[SCARYFACE REST SNORE HIGHHORSEPOWER].freeze].freeze,[ :AMPHAROS,0,53,0,%i[POWERGEM DISCHARGE COTTONGUARD DAZZLINGGLEAM].freeze].freeze].freeze].freeze,[377,220532,"Vicente",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",67,48,68,48,6,[[ :GENGAR,0,56,0,%i[SUCKERPUNCH DARKPULSE SHADOWBALL DESTINYBOND].freeze].freeze,[ :BARRASKEWDA,0,56,0,%i[FOCUSENERGY CRUNCH LIQUIDATION DOUBLEEDGE].freeze].freeze,[ :BRAVIARY,0,56,0,%i[CRUSHCLAW AERIALACE BULKUP SHADOWCLAW].freeze].freeze].freeze].freeze,[378,220260,"Ivan",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",76,46,76,47,2,[[ :FLOATZEL,0,53,0,%i[WHIRLPOOL LIQUIDATION AQUATAIL AGILITY].freeze].freeze].freeze].freeze,[432,218246,"Luna",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",69,21,70,21,6,[[ :GARGANACL,0,53,0,%i[ROCKSLIDE STEALTHROCK HEAVYSLAM EARTHQUAKE].freeze].freeze].freeze].freeze,[433,219508,"Dolores",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",55,18,56,18,6,[[ :CHANSEY,0,53,1,%i[DOUBLEEDGE SOFTBOILED LASTRESORT HEALINGWISH].freeze].freeze].freeze].freeze].freeze,
    8020=>[[208,220193,"Ander",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",55,31,56,31,6,[[:BERGMITE,0,30,0,%i[BITE ICEFANG IRONDEFENSE RECOVER].freeze].freeze].freeze].freeze,[253,219368,"Coral",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",27,42,28,42,6,[[:DEDENNE,0,29,0,%i[CHARGE THUNDERSHOCK CHARM PARABOLICCHARGE].freeze].freeze].freeze].freeze,[265,219365,"Tomas",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",17,33,18,33,6,[[:SWALOT,0,29,0,%i[AMNESIA ACIDSPRAY ENCORE TOXIC].freeze].freeze].freeze].freeze,[266,219366,"Salma",:PALDEAN_SV_MODEL,"NPC_SV_Model",8,34,8,33,8,[[:ZORUA,0,29,0,%i[SCARYFACE TAUNT KNOCKOFF FAKETEARS].freeze].freeze,[:DRIFBLIM,0,29,0,%i[SHADOWBALL SPITUP SWALLOW STOCKPILE].freeze].freeze].freeze].freeze,[267,219698,"Elsa",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",33,36,33,35,8,[[:PERSIAN,0,29,0,%i[PAYDAY BITE TAUNT ASSURANCE].freeze].freeze].freeze].freeze,[289,220195,"Alfonso",:PALDEAN_SV_COURIER,"NPC_SV_Courier",65,21,64,21,4,[[:ALTARIA,0,35,0,%i[DRAGONBREATH SAFEGUARD SING COTTONGUARD].freeze].freeze,[:GOGOAT,0,35,0,%i[TAKEDOWN BULLDOZE SEEDBOMB BULKUP].freeze].freeze,[:DREDNAW,0,35,0,%i[CRUNCH RAZORSHELL ROCKPOLISH TAKEDOWN].freeze].freeze].freeze].freeze,[306,220194,"Daniel",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",53,23,52,23,4,[[:SNEASEL,0,32,0,%i[QUICKATTACK METALCLAW ICYWIND FURYSWIPES].freeze].freeze,[:ZANGOOSE,0,32,0,%i[SLASH POWERTRIP CRUSHCLAW FALSESWIPE].freeze].freeze].freeze].freeze,[349,219433,"Isaac",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",46,41,46,40,8,[[:MAGNETON,0,30,2,%i[GYROBALL SPARK SCREECH MAGNETRISE].freeze].freeze].freeze].freeze,[400,218748,"Andre",:PALDEAN_SV_COURIER,"NPC_SV_Courier",78,35,78,34,8,[[ :CORVIKNIGHT,0,38,0,%i[PLUCK TAUNT SCARYFACE DRILLPECK].freeze].freeze].freeze].freeze,[401,219700,"Mar",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",71,35,71,34,8,[[ :MUDSDALE,0,32,0,%i[STOMP STRENGTH COUNTER HIGHHORSEPOWER].freeze].freeze].freeze].freeze,[408,219369,"Sheila",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",35,47,35,46,8,[[ :PAWMO,0,30,0,%i[DIG BITE SPARK THUNDERWAVE].freeze].freeze].freeze].freeze,[409,219699,"Emilio",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",50,13,51,13,6,[[ :TAUROS,1,29,0,%i[DOUBLEKICK ASSURANCE HEADBUTT SCARYFACE].freeze].freeze].freeze].freeze].freeze,
    8018=>[[211,218132,"Yasmin",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",50,33,49,33,4,[[:TEDDIURSA,0,16,0,%i[FLING BABYDOLLEYES FURYSWIPES PAYBACK].freeze].freeze,[:TINKATINK,0,16,1,%i[BABYDOLLEYES METALCLAW COVET ROCKSMASH].freeze].freeze].freeze].freeze,[212,218134,"Nuria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",63,35,62,35,4,[[:DUNSPARCE,0,16,0,%i[MUDSLAP ROLLOUT GLARE SCREECH].freeze].freeze].freeze].freeze,[213,218411,"Jon",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",35,34,34,34,4,[[:MEDITITE,0,15,0,%i[WORKUP DETECT ENDURE FEINT].freeze].freeze].freeze].freeze,[214,218893,"Tristan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",50,67,51,67,6,[[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze].freeze].freeze,[215,219556,"Alejandra",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",23,29,24,29,6,[[:DREEPY,0,16,0,%i[BITE QUICKATTACK ASTONISH INFESTATION].freeze].freeze].freeze].freeze,[221,219696,"Leo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",51,72,52,72,6,[[:PINCURCHIN,0,17,0,%i[THUNDERSHOCK WATERGUN CHARGE FURYATTACK].freeze].freeze].freeze].freeze,[231,220179,"Isabel",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",20,27,20,26,8,[[:SINISTEA,0,15,2,%i[WITHDRAW ASTONISH AROMATICMIST MEGADRAIN].freeze].freeze].freeze].freeze,[261,218126,"Candina",:PALDEAN_SV_MODEL,"NPC_SV_Model",37,46,37,47,2,[[:OINKOLOGNE,1,20,1,%i[ZENHEADBUTT IRONHEAD PLAYROUGH BULLETSEED].freeze].freeze,[:LUXIO,0,20,0,%i[THUNDERFANG FIREFANG ICEFANG PSYCHICFANGS].freeze].freeze].freeze].freeze,[272,219481,"Nicolas",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",48,71,49,71,6,[[:DITTO,0,17,2,%i[TRANSFORM].freeze].freeze].freeze].freeze,[311,218133,"Alfredo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",76,19,76,20,2,[[:MAGIKARP,0,16,0,%i[SPLASH TACKLE].freeze].freeze,[:ARROKUDA,0,16,0,%i[PECK AQUAJET FURYATTACK BITE].freeze].freeze].freeze].freeze,[312,218638,"Elena",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",90,52,89,52,4,[[:MAREEP,0,14,0,%i[GROWL THUNDERWAVE THUNDERSHOCK COTTONSPORE].freeze].freeze].freeze].freeze,[313,218746,"Backpacker Mateo",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",42,42,42,41,8,[[:EEVEE,0,15,0,%i[COVET SANDATTACK QUICKATTACK BABYDOLLEYES].freeze].freeze].freeze].freeze,[314,218895,"Neizan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",64,57,64,58,2,[[:VENONAT,0,14,0,%i[DISABLE SUPERSONIC CONFUSION POISONPOWDER].freeze].freeze].freeze].freeze,[315,219303,"Esteban",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",76,53,76,54,2,[[:RIOLU,0,14,0,%i[ENDURE FEINT METALCLAW COUNTER].freeze].freeze].freeze].freeze,[316,219373,"Felipe",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",95,2,95,3,2,[[:GULPIN,0,17,0,%i[POISONGAS SLUDGE AMNESIA ACIDSPRAY].freeze].freeze,[:MAGNEMITE,0,17,2,%i[SUPERSONIC THUNDERWAVE ELECTROBALL GYROBALL].freeze].freeze].freeze].freeze,[317,219375,"Backpacker Kevin",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",96,10,96,11,2,[[:GIRAFARIG,0,17,0,%i[GUARDSWAP CONFUSION ASSURANCE STOMP].freeze].freeze].freeze].freeze,[318,219390,"Aroa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",69,55,69,56,2,[[:SHUPPET,0,14,0,%i[ASTONISH SCREECH NIGHTSHADE SPITE].freeze].freeze].freeze].freeze,[319,219391,"Yeray",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",73,59,73,60,2,[[:FLETCHLING,0,14,0,%i[GROWL PECK QUICKATTACK EMBER].freeze].freeze].freeze].freeze,[320,220181,"Youngster Hernan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",11,32,12,32,6,[[:STUNKY,0,15,0,%i[SMOKESCREEN ACIDSPRAY FURYSWIPES FOCUSENERGY].freeze].freeze].freeze].freeze,[343,218673,"Maya",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",15,29,16,29,6,[[:FOMANTIS,0,14,0,%i[FURYCUTTER LEAFAGE GROWTH INGRAIN].freeze].freeze].freeze].freeze,[344,218668,"Maren",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",43,70,43,69,8,[[:PIKACHU,0,17,0,%i[THUNDERWAVE DOUBLETEAM ELECTROBALL FEINT].freeze].freeze,[:MISDREAVUS,0,17,0,%i[GROWL CONFUSION ASTONISH CONFUSERAY].freeze].freeze].freeze].freeze,[414,218135,"Adam",:PALDEAN_SV_COURIER,"NPC_SV_Courier",60,18,61,18,6,[[ :CUFANT,0,16,0,%i[GROWL ROLLOUT ROCKSMASH BULLDOZE].freeze].freeze].freeze].freeze,[415,217934,"Mireia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",36,40,37,40,6,[[ :MEOWTH,0,15,0,%i[FAKEOUT FEINT SCRATCH PAYDAY].freeze].freeze].freeze].freeze,[416,217931,"Enrique",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",34,37,33,37,4,[[ :PINECO,0,15,0,%i[PROTECT SELFDESTRUCT BUGBITE TAKEDOWN].freeze].freeze,[ :NYMBLE,0,15,0,%i[ASTONISH ASSURANCE DOUBLEKICK SCREECH].freeze].freeze].freeze].freeze,[417,217935,"Asier",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",43,36,43,37,2,[[ :FOONGUS,0,14,0,%i[ASTONISH GROWTH STUNSPORE MEGADRAIN].freeze].freeze].freeze].freeze,[418,218098,"Oriol",:PALDEA_QA_L5_CABBIE,"PALDEA_QA_L5_CABBIE",54,76,55,76,6,[[ :CORVISQUIRE,0,20,0,%i[HONECLAWS POWERTRIP FURYATTACK PLUCK].freeze].freeze,[ :SQUAWKABILLY,0,20,0,%i[TORMENT AERIALACE FURYATTACK TAUNT].freeze].freeze].freeze].freeze].freeze,
    8022=>[[216,219589,"Beatriz",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",28,41,27,41,4,[[:ALOMOMOLA,0,20,0,%i[AQUARING AQUAJET HELPINGHAND WIDEGUARD].freeze].freeze].freeze].freeze,[279,220870,"Rebeca",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",18,31,17,31,4,[[:SKRELP,0,26,0,%i[WATERGUN TAILWHIP DOUBLETEAM POISONTAIL].freeze].freeze,[:SWABLU,0,26,0,%i[FURYATTACK ROUND DRAGONBREATH SAFEGUARD].freeze].freeze,[:GOOMY,0,26,0,%i[DRAGONBREATH PROTECT FLAIL WATERPULSE].freeze].freeze].freeze].freeze,[284,218856,"Ramon",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",25,31,24,31,4,[[:RUFFLET,0,23,0,%i[PECK HONECLAWS WINGATTACK TAILWIND].freeze].freeze,[:DREDNAW,0,23,0,%i[CRUNCH ROCKPOLISH RAZORSHELL HEADBUTT].freeze].freeze].freeze].freeze,[328,219319,"Cristian",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",42,20,41,20,4,[[:KLEFKI,0,22,0,%i[FAIRYWIND TORMENT FAIRYLOCK METALSOUND].freeze].freeze].freeze].freeze,[511,219644,"Lina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",44,32,44,31,8,[[ :CUBCHOO,0,21,0,%i[PLAYNICE BRINE FROSTBREATH SLASH].freeze].freeze].freeze].freeze,[527,218970,"Arturo",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",36,36,36,35,8,[[ :SANDILE,0,21,0,%i[SCARYFACE BITE TORMENT DIG].freeze].freeze].freeze].freeze,[526,219643,"Omar",:PALDEA_QA_L5_CABBIE,"PALDEA_QA_L5_CABBIE",32,44,32,43,8,[[ :VAROOM,0,20,0,%i[TAUNT ASSURANCE SLUDGE GYROBALL].freeze].freeze].freeze].freeze,[535,218854,"Rosario",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,26,36,27,2,[[ :ORICORIO,0,24,1,%i[AIRCUTTER BATONPASS FEATHERDANCE ACROBATICS].freeze].freeze,[ :HOUNDOOM,0,24,0,%i[NASTYPLOT ROAR BITE INCINERATE].freeze].freeze].freeze].freeze].freeze,
    8040=>[[217,219405,"Marcos",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",56,29,57,29,6,[[:PAWMOT,0,35,0,%i[SPARK ARMTHRUST THUNDERWAVE SLAM].freeze].freeze].freeze].freeze,[229,219989,"Abraham",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",59,40,59,41,2,[[:CACTURNE,0,36,0,%i[INGRAIN PAYBACK SPIKES SUCKERPUNCH].freeze].freeze,[:WUGTRIO,0,36,0,%i[WATERPULSE HEADBUTT TRIPLEDIVE DIG].freeze].freeze].freeze].freeze,[230,220079,"Denis",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,42,59,42,6,[[:MORGREM,0,35,0,%i[SWAGGER SUCKERPUNCH TORMENT DARKPULSE].freeze].freeze,[:KILOWATTREL,0,35,0,%i[SPARK UPROAR ROOST DUALWINGBEAT].freeze].freeze].freeze].freeze,[292,219243,"Elisabet",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",30,20,30,21,2,[[:ALTARIA,0,37,0,%i[DRAGONBREATH SAFEGUARD SING COTTONGUARD].freeze].freeze].freeze].freeze,[293,219402,"Hiker Manuela",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",53,14,52,14,4,[[:CAMERUPT,0,41,0,%i[EARTHPOWER CURSE TAKEDOWN YAWN].freeze].freeze,[:DEDENNE,0,41,0,%i[DAZZLINGGLEAM DISCHARGE CHARM DRAININGKISS].freeze].freeze,[:VELUZA,0,42,0,%i[AQUAJET AQUACUTTER NIGHTSLASH PSYCHOCUT].freeze].freeze].freeze].freeze,[294,219407,"Martin",:PALDEAN_SV_COURIER,"NPC_SV_Courier",76,29,75,29,4,[[:TAUROS,1,37,0,%i[HEADBUTT SCARYFACE ZENHEADBUTT RAGINGBULL].freeze].freeze].freeze].freeze,[295,219705,"Teo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",68,44,68,45,2,[[:TAUROS,2,36,0,%i[HEADBUTT SCARYFACE ZENHEADBUTT RAGINGBULL].freeze].freeze].freeze].freeze,[296,219716,"Anna",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",71,29,71,28,8,[[:DRAGONAIR,0,37,0,%i[DRAGONTAIL AGILITY SLAM AQUATAIL].freeze].freeze].freeze].freeze,[297,220156,"Tania",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",48,40,48,39,8,[[:LUMINEON,0,35,0,%i[WATERPULSE ATTRACT SAFEGUARD AQUARING].freeze].freeze,[:FROSLASS,0,35,1,%i[DRAININGKISS ICYWIND FROSTBREATH CONFUSERAY].freeze].freeze].freeze].freeze,[298,220168,"Luisa",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",36,42,36,43,2,[[:ARCTIBAX,0,35,0,%i[DRAGONBREATH FOCUSENERGY BITE ICEFANG].freeze].freeze].freeze].freeze,[299,220170,"Silvia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",43,38,43,37,8,[[:TOEDSCRUEL,0,35,0,%i[SCREECH MUDSHOT HEX SEEDBOMB].freeze].freeze].freeze].freeze,[300,220621,"Roger",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",42,42,42,41,8,[[:PRIMEAPE,0,35,0,%i[CROSSCHOP ASSURANCE THRASH RAGEFIST].freeze].freeze].freeze].freeze,[402,219714,"Roberto",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",38,21,38,20,8,[[ :JOLTEON,0,36,0,%i[THUNDERWAVE DOUBLEKICK THUNDERFANG PINMISSILE].freeze].freeze].freeze].freeze,[403,219713,"Xabier",:PALDEAN_SV_COURIER,"NPC_SV_Courier",38,18,38,19,2,[[ :STARAPTOR,0,36,0,%i[ENDEAVOR WHIRLWIND AERIALACE TAKEDOWN].freeze].freeze].freeze].freeze,[404,219712,"Edgar",:PALDEAN_SV_COURIER,"NPC_SV_Courier",53,27,54,27,6,[[ :DELIBIRD,0,35,0,%i[PRESENT DRILLPECK].freeze].freeze].freeze].freeze,[406,219240,"Sebastian",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",44,13,43,13,4,[[ :LUCARIO,0,36,0,%i[CALMMIND METALSOUND QUICKGUARD BONERUSH].freeze].freeze].freeze].freeze,[407,219990,"Jana",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",78,35,77,35,4,[[ :ESPEON,0,36,0,%i[SWIFT PSYBEAM MORNINGSUN POWERSWAP].freeze].freeze,[ :UMBREON,0,36,0,%i[CONFUSERAY ASSURANCE MOONLIGHT GUARDSWAP].freeze].freeze].freeze].freeze,[411,219991,"Max",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",70,39,70,40,2,[[ :SKUNTANK,0,36,0,%i[SCREECH TOXIC SUCKERPUNCH MEMENTO].freeze].freeze,[ :GRAFAIAI,0,36,0,%i[FLATTER SLASH UTURN POISONJAB].freeze].freeze].freeze].freeze,[412,219403,"Eduardo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",57,17,58,17,6,[[ :POLTEAGEIST,0,36,2,%i[PROTECT SUCKERPUNCH SWEETSCENT GIGADRAIN].freeze].freeze,[ :DUDUNSPARCE,0,36,0,%i[DRILLRUN YAWN HYPERDRILL ROOST].freeze].freeze].freeze].freeze,[420,219715,"Ignacio",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",27,13,26,13,4,[[ :MAGNEZONE,0,41,2,%i[SCREECH MAGNETRISE FLASHCANNON DISCHARGE].freeze].freeze,[ :MUK,0,41,0,%i[SLUDGEBOMB SLUDGEWAVE SCREECH GUNKSHOT].freeze].freeze,[ :HYPNO,0,42,0,%i[PSYCHUP ZENHEADBUTT SWAGGER PSYCHIC].freeze,:LIFEORB].freeze].freeze].freeze,[421,220044,"Valeria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",39,20,39,19,8,[[ :ZOROARK,0,36,0,%i[TAUNT KNOCKOFF FAKETEARS AGILITY].freeze].freeze,[ :MISMAGIUS,0,36,0,%i[MAGICALLEAF POWERGEM PHANTOMFORCE MYSTICALFIRE].freeze].freeze,[ :TAUROS,3,36,0,%i[HEADBUTT SCARYFACE ZENHEADBUTT RAGINGBULL].freeze].freeze].freeze].freeze,[422,219235,"Markel",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",41,14,41,13,8,[[ :MABOSSTIFF,0,37,0,%i[ROAR HEADBUTT PAYBACK CRUNCH].freeze].freeze,[ :VAPOREON,0,37,0,%i[HAZE WATERPULSE AURORABEAM AQUARING].freeze].freeze,[ :WEAVILE,0,37,0,%i[METALCLAW ICYWIND FURYSWIPES HONECLAWS].freeze].freeze].freeze].freeze,[423,219404,"Nancy",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",78,28,78,29,2,[[ :SANDACONDA,0,37,0,%i[HEADBUTT GLARE DIG SANDSTORM].freeze].freeze].freeze].freeze,[424,219983,"Julia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",76,30,75,30,4,[[ :TOXTRICITY,0,37,0,%i[SCREECH SWAGGER TOXIC DISCHARGE].freeze].freeze].freeze].freeze,[425,219987,"Alma",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",77,37,76,37,4,[[ :BANETTE,0,37,0,%i[HEX CURSE SHADOWBALL ROLEPLAY].freeze].freeze,[ :GLACEON,0,37,0,%i[ICESHARD BITE ICEFANG SNOWSCAPE].freeze].freeze].freeze].freeze,[426,219406,"Carolina",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",59,37,59,38,2,[[ :FLORGES,4,42,1,%i[DISARMINGVOICE GRASSYTERRAIN MISTYTERRAIN MOONBLAST].freeze].freeze,[ :BRUXISH,0,42,0,%i[CRUNCH AQUATAIL SCREECH PSYCHICFANGS].freeze].freeze,[ :GRIMMSNARL,0,42,0,%i[SUCKERPUNCH TORMENT DARKPULSE NASTYPLOT].freeze].freeze].freeze].freeze,[427,219717,"Mark",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",49,44,50,44,6,[[ :ARCANINE,0,42,1,%i[LEER FLAMEWHEEL TAKEDOWN FLAMETHROWER].freeze].freeze,[ :COALOSSAL,0,42,0,%i[ROCKPOLISH ANCIENTPOWER INCINERATE STEALTHROCK].freeze].freeze,[ :COPPERAJAH,0,42,0,%i[IRONHEAD BULLDOZE STRENGTH IRONDEFENSE].freeze].freeze].freeze].freeze,[428,219854,"Sayid",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",47,49,48,49,6,[[ :MEDICHAM,0,35,0,%i[ZENHEADBUTT HIGHJUMPKICK PSYCHUP ACUPRESSURE].freeze].freeze].freeze].freeze].freeze,
    8017=>[[220,218490,"Rocio",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",31,9,32,9,6,[[:BRAMBLEGHAST,0,41,0,%i[MEGADRAIN DISABLE PHANTOMFORCE GIGADRAIN].freeze].freeze].freeze].freeze,[324,218471,"Eric",:PALDEAN_SV_WORKER,"NPC_SV_Worker",47,36,46,36,4,[[:RAICHU,0,43,0,%i[THUNDERBOLT ELECTRICTERRAIN FOCUSBLAST PLAYROUGH].freeze].freeze,[:LUXRAY,0,43,0,%i[THUNDERFANG ICEFANG LIGHTSCREEN THUNDER].freeze].freeze,[:EELEKTROSS,0,44,0,%i[THUNDERBOLT FLAMETHROWER LIQUIDATION ROCKTOMB].freeze].freeze].freeze].freeze,[325,218491,"Paul",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",19,3,19,2,8,[[:EISCUE,0,42,0,%i[HEADBUTT AMNESIA FREEZEDRY SNOWSCAPE].freeze].freeze].freeze].freeze,[513,218485,"Izan",:PALDEAN_SV_COURIER,"NPC_SV_Courier",17,32,17,33,2,[[ :REVAVROOM,0,39,0,%i[SCREECH IRONHEAD SWAGGER POISONJAB].freeze].freeze].freeze].freeze,[514,218482,"Backpacker Pau",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",13,2,14,2,6,[[ :GOGOAT,0,38,0,%i[TAKEDOWN BULLDOZE SEEDBOMB BULKUP].freeze].freeze].freeze].freeze,[500,218479,"Jacobo",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",15,16,16,16,6,[[ :PASSIMIAN,0,36,0,%i[SCARYFACE TAKEDOWN FLING BULKUP].freeze].freeze,[ :PRIMEAPE,0,38,0,%i[CROSSCHOP ASSURANCE THRASH RAGEFIST].freeze].freeze].freeze].freeze,[524,218483,"Andres",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",17,14,18,14,6,[[ :SAWSBUCK,0,41,0,%i[TAKEDOWN ZENHEADBUTT ENERGYBALL CHARM].freeze].freeze,[ :PYROAR,0,41,0,%i[FIREFANG ENDEAVOR ECHOEDVOICE FLAMETHROWER].freeze].freeze,[ :GOLDUCK,0,41,0,%i[SOAK PSYCHUP AMNESIA HYDROPUMP].freeze].freeze].freeze].freeze].freeze,
    8019=>[[222,218889,"Yassin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",28,28,28,29,2,[[:SANDYGAST,0,23,0,%i[ASTONISH SANDTOMB MEGADRAIN SANDATTACK].freeze].freeze,[:MASQUERAIN,0,23,0,%i[SOAK GUST SCARYFACE AIRCUTTER].freeze].freeze].freeze].freeze,[223,220161,"Fatima",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",51,20,51,21,2,[[:GIRAFARIG,0,24,0,%i[ASSURANCE STOMP PSYBEAM AGILITY].freeze].freeze].freeze].freeze,[246,218252,"Abril",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",53,4,53,5,2,[[:SEVIPER,0,24,0,%i[SCREECH GLARE POISONFANG VENOSHOCK].freeze].freeze].freeze].freeze,[254,220293,"Virginia",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",58,13,59,13,6,[[:GABITE,0,24,0,%i[TACKLE DRAGONBREATH SANDTOMB BULLDOZE].freeze].freeze].freeze].freeze,[262,218700,"Aina",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",25,18,25,17,8,[[:KIRLIA,0,23,0,%i[DRAININGKISS TELEPORT PSYBEAM LIFEDEW].freeze].freeze].freeze].freeze,[285,218888,"Joaquin",:PALDEAN_SV_COURIER,"NPC_SV_Courier",21,27,22,27,6,[[:RUFFLET,0,23,0,%i[PECK HONECLAWS WINGATTACK TAILWIND].freeze].freeze].freeze].freeze].freeze,
    8023=>[[224,218912,"Lidia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",48,34,49,34,6,[[:KRICKETUNE,0,25,0,%i[GROWL ABSORB SING FOCUSENERGY].freeze].freeze].freeze].freeze,[283,218847,"Eva",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",50,54,50,55,2,[[:FLAPPLE,0,24,0,%i[LEECHSEED PROTECT DRAGONBREATH DRAGONDANCE].freeze].freeze].freeze].freeze,[305,218890,"Lorenzo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",17,41,16,41,4,[[:FINNEON,0,25,0,%i[WATERGUN RAINDANCE GUST WATERPULSE].freeze].freeze,[:QWILFISH,0,25,0,%i[FELLSTINGER MINIMIZE SPIKES BRINE].freeze].freeze].freeze].freeze,[336,218939,"Veronica",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",31,22,31,21,8,[[:GREEDENT,0,25,0,%i[STOCKPILE SPITUP SWALLOW BODYSLAM].freeze].freeze,[:GUMSHOOS,0,25,0,%i[PAYBACK WORKUP BITE MUDSLAP].freeze].freeze].freeze].freeze,[337,218914,"Judith",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",41,25,40,25,4,[[:FINIZEN,0,24,0,%i[FOCUSENERGY AQUAJET DOUBLEHIT DIVE].freeze].freeze].freeze].freeze,[338,218938,"Backpacker Lander",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",34,38,34,39,2,[[:IMPIDIMP,0,24,0,%i[METRONOME].freeze].freeze].freeze].freeze,[339,220643,"Marta",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",39,4,38,4,4,[[:APPLETUN,0,26,0,%i[LEECHSEED PROTECT BULLETSEED RECOVER].freeze].freeze].freeze].freeze,[341,218765,"Oliver",:PALDEAN_SV_WORKER,"NPC_SV_Worker",72,24,72,25,2,[[:VAROOM,0,23,0,%i[ASSURANCE SLUDGE GYROBALL HEADBUTT].freeze].freeze].freeze].freeze,[342,219430,"Dario",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",79,23,79,24,2,[[:GYARADOS,0,23,0,%i[ICEFANG BRINE SCARYFACE WATERFALL].freeze].freeze].freeze].freeze,[346,218924,"Efren",:PALDEAN_SV_WORKER,"NPC_SV_Worker",86,29,86,28,8,[[:STONJOURNER,0,23,0,%i[BLOCK ROCKPOLISH ROCKTOMB GRAVITY].freeze].freeze].freeze].freeze,[502,219613,"Gerard",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",21,31,21,32,2,[[ :LYCANROC,1,25,0,%i[ROCKTHROW HOWL BITE ROCKTOMB].freeze].freeze,[ :SCYTHER,0,25,0,%i[WINGATTACK DOUBLETEAM DOUBLEHIT SLASH].freeze].freeze].freeze].freeze,[505,218764,"Lea",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",67,37,67,36,8,[[ :SNOVER,0,24,0,%i[LEAFAGE MIST ICESHARD RAZORLEAF].freeze].freeze].freeze].freeze,[506,218843,"Aitana",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",53,47,53,46,8,[[ :LILLIGANT,0,24,1,%i[MEGADRAIN AFTERYOU ABSORB MAGICALLEAF].freeze].freeze,[ :VESPIQUEN,0,24,1,%i[FELLSTINGER FURYSWIPES SWAGGER ROOST].freeze].freeze].freeze].freeze,[507,219428,"Hiker Angela",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",92,26,92,25,8,[[ :WOOPER,1,24,0,%i[TOXICSPIKES SLAM YAWN POISONJAB].freeze].freeze].freeze].freeze,[521,218766,"Ernesto",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",78,32,77,32,4,[[ :OINKOLOGNE,0,23,0,%i[MUDSHOT COVET DIG HEADBUTT].freeze].freeze,[ :OINKOLOGNE,1,23,1,%i[COVET DIG HEADBUTT YAWN].freeze].freeze].freeze].freeze,[522,218922,"Esther",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",79,18,79,19,2,[[ :SUNFLORA,0,29,0,%i[WORRYSEED GIGADRAIN BULLETSEED PETALDANCE].freeze].freeze,[ :DONPHAN,0,29,0,%i[SLAM ASSURANCE THUNDERFANG BULLDOZE].freeze].freeze,[ :MASQUERAIN,0,29,0,%i[GUST SCARYFACE AIRCUTTER STUNSPORE].freeze].freeze].freeze].freeze,[523,220456,"Celia",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",31,36,31,35,8,[[ :NACLSTACK,0,29,0,%i[SMACKDOWN ROCKPOLISH HEADBUTT IRONDEFENSE].freeze].freeze,[ :FLAREON,0,29,0,%i[FIREFANG QUICKATTACK BITE BODYSLAM].freeze].freeze,[ :HARIYAMA,0,29,1,%i[BULKUP ARMTHRUST FAKEOUT IRONHEAD].freeze].freeze].freeze].freeze,[520,219427,"Herminio",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",90,28,89,28,4,[[ :HARIYAMA,0,24,1,%i[FORCEPALM WHIRLWIND KNOCKOFF BULKUP].freeze].freeze].freeze].freeze].freeze,
    8034=>[[225,218674,"Belen",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,37,37,37,6,[[:CAPSAKID,0,24,0,%i[RAZORLEAF SUNNYDAY BULLETSEED HEADBUTT].freeze].freeze,[:ORICORIO,2,24,1,%i[AIRCUTTER BATONPASS FEATHERDANCE ACROBATICS].freeze].freeze].freeze].freeze,[226,218758,"Ismael",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",60,26,59,26,4,[[:CLAUNCHER,0,23,0,%i[VISEGRIP FLAIL AQUAJET SMACKDOWN].freeze].freeze].freeze].freeze,[227,219175,"Claudia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",51,30,52,30,6,[[:DEERLING,2,22,0,%i[DOUBLEKICK LEECHSEED BULLETSEED TAKEDOWN].freeze].freeze,[:WIGGLYTUFF,0,22,1,%i[DOUBLEEDGE BODYSLAM CHARM PLAYROUGH].freeze].freeze].freeze].freeze,[291,219128,"Fabio",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",14,22,14,21,8,[[:HAWLUCHA,0,21,0,%i[DETECT AERIALACE ENCORE FEATHERDANCE].freeze].freeze].freeze].freeze,[307,218757,"Renardo",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",33,29,34,29,6,[[:GRIMER,0,23,0,%i[DISABLE SLUDGE MUDSHOT MINIMIZE].freeze].freeze].freeze].freeze,[308,218762,"Youngster Beltran",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",16,33,16,32,8,[[:BUIZEL,0,20,0,%i[SOAK QUICKATTACK WATERGUN BITE].freeze].freeze].freeze].freeze,[309,219003,"Luis",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",69,13,68,13,4,[[:BASCULIN,0,20,0,%i[FLAIL AQUAJET BITE SCARYFACE].freeze].freeze,[:PAWNIARD,0,20,0,%i[FURYCUTTER METALCLAW TORMENT SCARYFACE].freeze].freeze].freeze].freeze,[310,220868,"Elias",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",42,33,42,32,8,[[:BRELOOM,0,26,0,%i[MEGADRAIN HEADBUTT FEINT COUNTER].freeze].freeze,[:HERACROSS,0,27,0,%i[CLOSECOMBAT AERIALACE SWORDSDANCE ROCKTOMB].freeze,:FOCUSSASH].freeze].freeze].freeze,[327,219697,"Gregorio",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",39,15,39,16,2,[[:DRATINI,0,22,0,%i[TWISTER THUNDERWAVE DRAGONTAIL AGILITY].freeze].freeze].freeze].freeze,[375,218709,"Raquel",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",59,18,60,18,6,[[ :SHELLOS,0,26,0,%i[RECOVER WATERPULSE ANCIENTPOWER BODYSLAM].freeze].freeze,[ :SEVIPER,0,26,0,%i[SCREECH GLARE POISONFANG VENOSHOCK].freeze].freeze,[ :NACLSTACK,0,26,0,%i[SMACKDOWN ROCKPOLISH HEADBUTT IRONDEFENSE].freeze].freeze].freeze].freeze].freeze,
    8033=>[[362,220539,"Jaxon",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",23,35,24,35,6,[[ :MEOWTH,0,14,0,%i[FAKEOUT FEINT SCRATCH PAYDAY].freeze].freeze].freeze].freeze,[363,220538,"Cabbie Paco",:PALDEA_QA_L5_CABBIE,"PALDEA_QA_L5_CABBIE",31,27,30,27,4,[[ :KROOKODILE,0,56,0,%i[SANDSTORM FOULPLAY EARTHQUAKE THRASH].freeze].freeze,[ :BRONZONG,0,56,2,%i[IRONDEFENSE METALSOUND FUTURESIGHT RAINDANCE].freeze].freeze,[ :CERULEDGE,0,56,0,%i[SWORDSDANCE ALLYSWITCH BITTERBLADE PSYCHOCUT].freeze].freeze].freeze].freeze].freeze,
    8039=>[[650,219702,"Sandra",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",32,18,33,18,6,[[ :BLISSEY,0,39,1,%i[TAKEDOWN HEALPULSE HELPINGHAND LIGHTSCREEN].freeze].freeze].freeze].freeze,[651,219703,"Leire",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",32,16,33,16,6,[[ :CRABOMINABLE,0,39,0,%i[SLAM AVALANCHE REVERSAL ICEHAMMER].freeze].freeze].freeze].freeze,[419,219701,"Helena",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",37,24,38,24,6,[[ :GASTRODON,1,39,0,%i[ANCIENTPOWER BODYSLAM MUDDYWATER EARTHPOWER].freeze].freeze,[ :GASTRODON,0,39,0,%i[ANCIENTPOWER BODYSLAM MUDDYWATER EARTHPOWER].freeze].freeze].freeze].freeze].freeze,
    8032=>[[652,218096,"Domingo",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",44,35,45,35,6,[[ :ELECTRODE,0,39,2,%i[ELECTROBALL SELFDESTRUCT LIGHTSCREEN MAGNETRISE].freeze].freeze].freeze].freeze,[653,218873,"Daniela",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",46,4,46,5,2,[[ :HIPPOWDON,0,44,0,%i[TAKEDOWN ROAR REST EARTHQUAKE].freeze].freeze,[ :LYCANROC,0,44,0,%i[ROCKTOMB ROAR ROCKSLIDE CRUNCH].freeze].freeze].freeze].freeze,[654,218874,"Joel",:PALDEAN_SV_COURIER,"NPC_SV_Courier",31,14,31,15,2,[[ :MUDSDALE,0,39,0,%i[STRENGTH COUNTER HIGHHORSEPOWER HEAVYSLAM].freeze].freeze].freeze].freeze,[655,218875,"Eloisa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",12,23,12,24,2,[[ :HATTREM,0,40,1,%i[PSYBEAM HEALPULSE DAZZLINGGLEAM CALMMIND].freeze].freeze,[ :GARDEVOIR,0,40,0,%i[PSYBEAM LIFEDEW WISH CALMMIND].freeze].freeze].freeze].freeze,[656,218876,"Alexis",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",11,21,11,22,2,[[ :RABSCA,0,39,0,%i[BUGBITE TAKEDOWN EXTRASENSORY LUNGE].freeze].freeze].freeze].freeze,[657,218877,"Aitor",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",16,10,16,11,2,[[ :LUXRAY,0,40,0,%i[SPARK ROAR VOLTSWITCH SCARYFACE].freeze].freeze].freeze].freeze,[658,218878,"Yolanda",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",17,31,17,32,2,[[ :KROKOROK,0,39,0,%i[SWAGGER CRUNCH SANDSTORM FOULPLAY].freeze].freeze,[ :LURANTIS,0,39,0,%i[SWEETSCENT SLASH XSCISSOR SYNTHESIS].freeze].freeze].freeze].freeze,[659,218879,"Adan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",17,29,17,30,2,[[ :VENOMOTH,0,39,0,%i[STUNSPORE BUGBUZZ SLEEPPOWDER LEECHLIFE].freeze].freeze,[ :FORRETRESS,0,39,0,%i[CURSE SPIKES PAYBACK EXPLOSION].freeze].freeze].freeze].freeze,[660,218880,"Tamara",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",22,11,22,12,2,[[ :SHELGON,0,40,0,%i[SCARYFACE CRUNCH DRAGONCLAW ZENHEADBUTT].freeze].freeze,[ :SLIGGOO,0,40,0,%i[FLAIL WATERPULSE RAINDANCE DRAGONPULSE].freeze].freeze,[ :HAXORUS,0,40,0,%i[DRAGONDANCE BREAKINGSWIPE FOCUSENERGY DRAGONPULSE].freeze].freeze].freeze].freeze].freeze,
    8092=>[[550,217985,"Matias",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",6,34,5,34,4,[[ :AXEW,0,20,0,%i[ASSURANCE TAUNT SLASH DRAGONCLAW].freeze].freeze].freeze].freeze,[551,218129,"Patricia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",40,15,39,15,4,[[ :SKWOVET,0,18,0,%i[STUFFCHEEKS STOCKPILE SPITUP SWALLOW].freeze].freeze].freeze].freeze,[552,218130,"Pascal",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",26,18,25,18,4,[[ :CACNEA,0,15,0,%i[ABSORB GROWTH LEECHSEED SANDATTACK].freeze].freeze].freeze].freeze,[553,218131,"Carla",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",12,30,12,31,2,[[ :NUMEL,0,20,0,%i[FOCUSENERGY BULLDOZE INCINERATE AMNESIA].freeze].freeze].freeze].freeze,[554,218754,"Marc",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",20,24,21,24,6,[[ :GREAVARD,0,20,0,%i[BITE ROAR HEADBUTT DIG].freeze].freeze].freeze].freeze,[555,218755,"Iago",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",34,31,33,31,4,[[ :FALINKS,0,19,2,%i[PROTECT ROCKSMASH FOCUSENERGY HEADBUTT].freeze].freeze].freeze].freeze,[556,218756,"Isona",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,17,35,17,4,[[ :PETILIL,0,18,1,%i[MEGADRAIN CHARM MAGICALLEAF SLEEPPOWDER].freeze].freeze,[ :SKIPLOOM,0,18,0,%i[POISONPOWDER STUNSPORE SLEEPPOWDER BULLETSEED].freeze].freeze].freeze].freeze,[557,218759,"Julen",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",15,28,16,28,6,[[ :TADBULB,0,23,0,%i[THUNDERSHOCK WATERGUN CHARGE SPARK].freeze,:SHUCABERRY].freeze,[ :EEVEE,0,23,0,%i[SANDATTACK QUICKATTACK BABYDOLLEYES SWIFT].freeze,:CHOPLEBERRY].freeze].freeze].freeze,[559,219187,"Armando",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",24,8,23,8,4,[[ :CROAGUNK,0,17,0,%i[ASTONISH TAUNT FLATTER LOWKICK].freeze].freeze].freeze].freeze].freeze,
    8093=>[[560,217993,"Rodrigo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",18,3,19,3,6,[[ :DROWZEE,0,20,0,%i[DISABLE CONFUSION HEADBUTT POISONGAS].freeze].freeze,[ :GIRAFARIG,0,20,0,%i[CONFUSION ASSURANCE STOMP PSYBEAM].freeze].freeze].freeze].freeze,[561,218235,"Roman",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",7,33,8,33,6,[[ :CHARCADET,0,21,0,%i[CLEARSMOG FIRESPIN WILLOWISP NIGHTSHADE].freeze].freeze,[ :HERACROSS,0,21,0,%i[FURYATTACK ENDURE AERIALACE HORNATTACK].freeze].freeze].freeze].freeze,[562,218522,"Marius",:PALDEAN_SV_WORKER,"NPC_SV_Worker",38,9,37,9,4,[[ :VOLTORB,0,17,2,%i[SPARK ROLLOUT SCREECH CHARGEBEAM].freeze].freeze,[ :MAGNEMITE,0,17,2,%i[SUPERSONIC THUNDERWAVE ELECTROBALL GYROBALL].freeze].freeze].freeze].freeze,[563,218525,"Ricard",:PALDEAN_SV_JANITOR,"NPC_SV_Janitor",22,7,21,7,4,[[ :GRIMER,0,17,0,%i[HARDEN MUDSLAP DISABLE SLUDGE].freeze].freeze].freeze].freeze,[564,218534,"Alain",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",19,12,18,12,4,[[ :BARBOACH,0,17,0,%i[MUDSLAP REST SNORE WATERPULSE].freeze].freeze].freeze].freeze,[565,218557,"Marina",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",15,14,16,14,6,[[ :TOEDSCOOL,0,17,0,%i[STUNSPORE SUPERSONIC TACKLE MEGADRAIN].freeze].freeze].freeze].freeze,[566,218558,"Lorena",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",17,9,18,9,6,[[ :HATENNA,0,17,1,%i[PLAYNICE LIFEDEW DISARMINGVOICE AROMATICMIST].freeze].freeze].freeze].freeze,[569,218573,"Adriana",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",27,34,27,33,8,[[ :SHELLDER,0,21,0,%i[ICESHARD LEER WHIRLPOOL SUPERSONIC].freeze].freeze,[ :NACLI,0,21,0,%i[SMACKDOWN ROCKPOLISH HEADBUTT IRONDEFENSE].freeze].freeze].freeze].freeze,[570,218865,"Federico",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",27,27,26,27,4,[[ :DEINO,0,18,0,%i[DRAGONBREATH BITE ROAR ASSURANCE].freeze].freeze].freeze].freeze,[571,218881,"Vega",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",11,34,11,33,8,[[ :FLAMIGO,0,21,0,%i[WINGATTACK FOCUSENERGY LOWKICK FEINT].freeze].freeze].freeze].freeze,[572,218925,"Iban",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",29,24,28,24,4,[[ :BAGON,0,19,0,%i[EMBER BITE DRAGONBREATH HEADBUTT].freeze].freeze].freeze].freeze,[574,219057,"Elia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",12,22,13,22,6,[[ :RALTS,0,18,0,%i[HYPNOSIS DRAININGKISS TELEPORT PSYBEAM].freeze].freeze].freeze].freeze,[575,219058,"Antoni",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",19,31,19,30,8,[[ :MANKEY,0,18,0,%i[FURYSWIPES LOWKICK SEISMICTOSS SWAGGER].freeze].freeze].freeze].freeze].freeze,
    8094=>[[567,218571,"Ainhoa",:PALDEAN_SV_MODEL,"NPC_SV_Model",22,24,23,24,6,[[ :SNOM,0,19,0,%i[STRUGGLEBUG POWDERSNOW].freeze].freeze].freeze].freeze,[568,218572,"Sofia",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",46,24,45,24,4,[[ :INDEEDEE,0,23,0,%i[ENCORE DISARMINGVOICE PSYBEAM HELPINGHAND].freeze].freeze,[ :GULPIN,0,23,0,%i[BODYSLAM ACIDSPRAY GIGADRAIN MUDSHOT].freeze].freeze,[ :AZUMARILL,0,24,0,%i[SURF SLAM PLAYROUGH AQUATAIL].freeze].freeze].freeze].freeze].freeze,
    8096=>[[558,218906,"Jaime",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",23,13,22,13,4,[[ :ORICORIO,3,23,1,%i[AIRCUTTER BATONPASS FEATHERDANCE ACROBATICS].freeze].freeze,[ :STARAVIA,0,23,0,%i[WINGATTACK DOUBLETEAM ENDEAVOR WHIRLWIND].freeze].freeze,[ :SLOWKING,0,25,0,%i[FIREPUNCH ICEPUNCH THUNDERPUNCH ZENHEADBUTT].freeze,:SITRUSBERRY].freeze].freeze].freeze].freeze,
    8097=>[[573,218982,"Nerea",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",24,14,23,14,4,[[ :SUDOWOODO,0,23,0,%i[ROCKTHROW BLOCK MIMIC ROCKTOMB].freeze].freeze,[ :SNEASEL,0,24,0,%i[ICEPUNCH ICYWIND TAUNT BRICKBREAK].freeze].freeze,[ :LYCANROC,2,25,0,%i[ACCELEROCK ROCKSLIDE DRILLRUN HOWL].freeze].freeze].freeze].freeze].freeze,
    8102=>[[661,218251,"Juan",:PALDEAN_SV_SCIENTIST,"NPC_SV_Scientist",6,22,7,22,6,[[ :FLAAFFY,0,24,0,%i[THUNDERWAVE COTTONSPORE CHARGE TAKEDOWN].freeze].freeze].freeze].freeze,[662,218716,"Aurora",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",27,21,27,22,2,[[ :CETODDLE,0,23,0,%i[ECHOEDVOICE ICESHARD REST TAKEDOWN].freeze].freeze].freeze].freeze,[663,218256,"Mikel",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",44,22,43,22,4,[[ :CHARCADET,0,29,0,%i[WILLOWISP NIGHTSHADE FLAMECHARGE INCINERATE].freeze].freeze,[ :SPIRITOMB,0,29,0,%i[SPITE PAYBACK NASTYPLOT HEX].freeze].freeze].freeze].freeze].freeze,
    8103=>[[666,219926,"Cristobal",:PALDEAN_SV_WORKER,"NPC_SV_Worker",12,8,12,9,2,[[ :HYPNO,0,27,0,%i[HEADBUTT POISONGAS PSYBEAM PSYCHUP].freeze].freeze].freeze].freeze].freeze,
    8110=>[[430,219707,"Sara",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",26,19,25,19,4,[[ :TOXTRICITY,1,35,0,%i[TAUNT SCREECH SWAGGER TOXIC].freeze].freeze].freeze].freeze].freeze,
    8111=>[[431,218249,"José",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",8,6,9,6,6,[[ :SPIDOPS,0,53,0,%i[GASTROACID CIRCLETHROW THROATCHOP SKITTERSMACK].freeze].freeze,[ :HONCHKROW,0,53,0,%i[QUASH SWAGGER NASTYPLOT FOULPLAY].freeze].freeze].freeze].freeze].freeze,
    8112=>[[434,219491,"Natalia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",12,13,12,12,8,[[ :DACHSBUN,0,54,0,%i[DOUBLEEDGE CHARM CRUNCH LASTRESORT].freeze].freeze].freeze].freeze,[435,220259,"Irma",:PALDEA_QA_L5_COOK,"BluePaldeaAuthor_Cook",33,12,34,12,6,[[ :BRELOOM,0,56,0,%i[BRICKBREAK SEEDBOMB DYNAMICPUNCH FOCUSPUNCH].freeze].freeze,[ :AMOONGUSS,0,56,0,%i[TOXIC RAGEPOWDER SOLARBEAM SPORE].freeze].freeze,[ :TOEDSCRUEL,0,56,0,%i[EARTHPOWER GIGADRAIN GROWTH HEX].freeze].freeze].freeze].freeze].freeze,
    8113=>[[436,219347,"Alexia",:PALDEAN_SV_MODEL,"NPC_SV_Model",10,9,11,9,6,[[ :SALAZZLE,0,56,1,%i[INCINERATE VENOSHOCK DRAGONPULSE FLAMETHROWER].freeze].freeze,[ :FROSMOTH,0,56,0,%i[BLIZZARD TAILWIND WIDEGUARD QUIVERDANCE].freeze].freeze,[ :GOTHITELLE,0,56,1,%i[PSYCHUP PSYCHIC FLATTER FUTURESIGHT].freeze].freeze,[ :TSAREENA,0,56,1,%i[TROPKICK LEAFSTORM ZENHEADBUTT LOWKICK].freeze].freeze].freeze].freeze].freeze,
    8114=>[[437,218868,"Diana",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",19,9,18,9,4,[[ :GOODRA,0,56,0,%i[DRAGONTAIL AQUATAIL].freeze,:DRAGONFANG].freeze].freeze].freeze].freeze,
    8116=>[[438,219167,"Estela",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",15,17,14,17,4,[[ :WHISCASH,0,31,0,%i[BELCH WATERPULSE AMNESIA AQUATAIL].freeze].freeze].freeze].freeze,[439,220321,"Nil",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",23,16,22,16,4,[[ :LEAFEON,0,38,0,%i[LEECHSEED MAGICALLEAF SYNTHESIS SUNNYDAY].freeze].freeze,[ :FARIGIRAF,0,38,0,%i[AGILITY DOUBLEHIT TWINBEAM CRUNCH].freeze].freeze].freeze].freeze,[440,219028,"Vidal",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",28,9,28,10,2,[[ :TOXICROAK,0,37,0,%i[SUCKERPUNCH SWAGGER POISONJAB TOXIC].freeze].freeze,[ :CLAWITZER,0,37,0,%i[SMACKDOWN HONECLAWS WATERPULSE SWORDSDANCE].freeze].freeze].freeze].freeze].freeze,
    8117=>[[441,219549,"Leticia",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",32,11,31,11,4,[[ :NOIBAT,0,53,0,%i[SCREECH ROOST TAILWIND HURRICANE].freeze].freeze,[ :HAXORUS,0,53,0,%i[DRAGONPULSE SWORDSDANCE OUTRAGE GUILLOTINE].freeze].freeze].freeze].freeze,[442,219551,"Yaiza",:PALDEAN_SV_MODEL,"NPC_SV_Model",10,14,11,14,6,[[ :CRYOGONAL,0,53,2,%i[REFLECT RECOVER ICEBEAM ACIDARMOR].freeze].freeze,[ :CLOYSTER,0,53,0,%i[SUPERSONIC LEER TACKLE RAZORSHELL].freeze].freeze,[ :FROSMOTH,0,53,0,%i[BLIZZARD TAILWIND WIDEGUARD QUIVERDANCE].freeze].freeze].freeze].freeze,[443,220869,"Aimar",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",15,22,16,22,6,[[ :SCIZOR,0,53,0,%i[IRONDEFENSE IRONHEAD XSCISSOR SWORDSDANCE].freeze].freeze,[ :SLOWKING,0,53,0,%i[PSYCHIC PSYCHUP RAINDANCE HEALPULSE].freeze].freeze].freeze].freeze].freeze,
    8118=>[[444,220261,"Oscar",:PALDEA_QA_L5_CABBIE,"PALDEA_QA_L5_CABBIE",23,4,23,5,2,[[ :COPPERAJAH,0,54,0,%i[DIG STRENGTH IRONHEAD PLAYROUGH].freeze].freeze].freeze].freeze].freeze,
    8119=>[[445,218094,"Ahmed",:PALDEAN_SV_COURIER,"NPC_SV_Courier",11,14,10,14,4,[[ :WINGULL,0,18,0,%i[WATERGUN QUICKATTACK SUPERSONIC WINGATTACK].freeze].freeze].freeze].freeze].freeze,
    8120=>[[446,218481,"Alan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",16,12,16,11,8,[[ :VELUZA,0,38,0,%i[SLASH AQUACUTTER FILLETAWAY NIGHTSLASH].freeze].freeze,[ :BEARTIC,0,38,0,%i[SWAGGER SNOWSCAPE THRASH REST].freeze].freeze].freeze].freeze].freeze,
    8130=>[[667,219144,"Naiara",:PALDEAN_SV_MODEL,"NPC_SV_Model",15,26,15,27,2,[[ :FINNEON,0,25,0,%i[WATERGUN RAINDANCE GUST WATERPULSE].freeze].freeze].freeze].freeze].freeze,
    8131=>[[668,218885,"Jaume",:PALDEA_QA_L5_POKEMANIAC,"BluePaldeaAuthor_PokeManiac",24,14,24,15,2,[[ :DRAGONAIR,0,45,0,%i[AGILITY SLAM AQUATAIL DRAGONRUSH].freeze].freeze].freeze].freeze].freeze,
    8132=>[[669,218643,"Yago",:PALDEAN_SV_OFFICE_WORKER_MAN,"NPC_SV_Office_Worker_Man",28,14,27,14,4,[[ :VELUZA,0,32,0,%i[FOCUSENERGY SLASH AQUACUTTER FILLETAWAY].freeze].freeze].freeze].freeze].freeze,
    8133=>[[670,219874,"Susana",:PALDEAN_SV_OFFICE_WORKER_WOMAN,"NPC_SV_Office_Woman",41,20,40,20,4,[[ :WUGTRIO,0,51,0,%i[TRIPLEDIVE DIG SUCKERPUNCH THROATCHOP].freeze].freeze].freeze].freeze].freeze,
    8140=>[[531,218947,"Jonathan",:PALDEAN_SV_BACKPACKER,"NPC_SV_Backpacker",10,10,10,11,2,[[ :DEERLING,3,22,0,%i[DOUBLEKICK LEECHSEED BULLETSEED TAKEDOWN].freeze].freeze,[ :STANTLER,0,22,0,%i[HYPNOSIS STOMP SANDATTACK TAKEDOWN].freeze].freeze].freeze].freeze,[532,218945,"Anas",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",21,12,20,12,4,[[ :LOKIX,0,26,0,%i[UTURN].freeze].freeze,[ :RUFFLET,0,26,0,%i[UTURN].freeze].freeze].freeze].freeze,[533,218834,"Monica",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",22,20,22,19,8,[[ :SHELLOS,1,20,0,%i[HARDEN RECOVER WATERPULSE ANCIENTPOWER].freeze].freeze].freeze].freeze].freeze,
    8141=>[[534,219660,"Petra",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",20,18,20,17,8,[[ :FLITTLE,0,21,0,%i[BABYDOLLEYES DISARMINGVOICE QUICKATTACK PSYBEAM].freeze].freeze,[ :AZUMARILL,0,21,0,%i[CHARM SLAM BOUNCE AQUATAIL].freeze].freeze].freeze].freeze].freeze,
  }.freeze
  VISUAL_OPEN_APPROACH={
    665=>[8101,26,14,26,15].freeze,
    664=>[8101,44,21,44,22].freeze,
    430=>[8110, 26, 19, 25, 19].freeze,
    431=>[8111, 8, 6, 9, 6].freeze,
    432=>[8036, 69, 21, 70, 21].freeze,
    433=>[8036, 55, 18, 56, 18].freeze,
    434=>[8112, 12, 13, 12, 12].freeze,
    435=>[8112, 33, 12, 34, 12].freeze,
    550=>[8092, 6, 34, 5, 34].freeze,
    551=>[8092, 40, 15, 39, 15].freeze,
    552=>[8092, 26, 18, 25, 18].freeze,
    553=>[8092, 12, 30, 12, 31].freeze,
    554=>[8092, 20, 24, 21, 24].freeze,
    555=>[8092, 34, 31, 33, 31].freeze,
    556=>[8092, 36, 17, 35, 17].freeze,
    557=>[8092, 15, 28, 16, 28].freeze,
    559=>[8092, 24, 8, 23, 8].freeze,
    560=>[8093, 18, 3, 19, 3].freeze,
    561=>[8093, 7, 33, 8, 33].freeze,
    562=>[8093, 38, 9, 37, 9].freeze,
    563=>[8093, 22, 7, 21, 7].freeze,
    564=>[8093, 19, 12, 18, 12].freeze,
    565=>[8093, 15, 14, 16, 14].freeze,
    566=>[8093, 17, 9, 18, 9].freeze,
    569=>[8093, 27, 34, 27, 33].freeze,
    570=>[8093, 27, 27, 26, 27].freeze,
    571=>[8093, 11, 34, 11, 33].freeze,
    572=>[8093, 29, 24, 28, 24].freeze,
    574=>[8093, 12, 22, 13, 22].freeze,
    575=>[8093, 19, 31, 19, 30].freeze,
    567=>[8094, 22, 24, 23, 24].freeze,
    568=>[8094, 46, 24, 45, 24].freeze,
    531=>[8140, 10, 10, 10, 11].freeze,
    532=>[8140, 21, 12, 20, 12].freeze,
    533=>[8140, 22, 20, 22, 19].freeze,
    534=>[8141, 20, 18, 20, 17].freeze,
    652=>[8032, 44, 35, 45, 35].freeze,
    653=>[8032, 46, 4, 46, 5].freeze,
    654=>[8032, 31, 14, 31, 15].freeze,
    655=>[8032, 12, 23, 12, 24].freeze,
    656=>[8032, 11, 21, 11, 22].freeze,
    657=>[8032, 16, 10, 16, 11].freeze,
    658=>[8032, 17, 31, 17, 32].freeze,
    659=>[8032, 17, 29, 17, 30].freeze,
    660=>[8032, 22, 11, 22, 12].freeze,
    661=>[8102, 6, 22, 7, 22].freeze,
    662=>[8102, 27, 21, 27, 22].freeze,
    663=>[8102, 44, 22, 43, 22].freeze,
    438=>[8116, 15, 17, 14, 17].freeze,
    439=>[8116, 23, 16, 22, 16].freeze,
    440=>[8116, 28, 9, 28, 10].freeze,
    436=>[8113, 10, 9, 11, 9].freeze,
    441=>[8117, 32, 11, 31, 11].freeze,
    442=>[8117, 10, 14, 11, 14].freeze,
    443=>[8117, 15, 22, 16, 22].freeze,
    558=>[8096, 23, 13, 22, 13].freeze,
    573=>[8097, 24, 14, 23, 14].freeze,
    666=>[8103, 12, 8, 12, 9].freeze,
    445=>[8119, 11, 14, 10, 14].freeze,
    446=>[8120, 16, 12, 16, 11].freeze,
    667=>[8130, 15, 26, 15, 27].freeze,
    668=>[8131, 24, 14, 24, 15].freeze,
    669=>[8132, 28, 14, 27, 14].freeze,
    670=>[8133, 41, 20, 40, 20].freeze,
    437=>[8114, 19, 9, 18, 9].freeze,
    444=>[8118, 23, 4, 23, 5].freeze,
    535=>[8022, 36, 26, 36, 27].freeze,
    400=>[8020, 78, 35, 78, 34].freeze,
    401=>[8020, 71, 35, 71, 34].freeze,
    501=>[8021, 21, 30, 21, 31].freeze,
    502=>[8023, 21, 31, 21, 32].freeze,
    503=>[8021, 21, 7, 22, 7].freeze,
    504=>[8021, 77, 25, 76, 25].freeze,
    402=>[8040, 38, 21, 38, 20].freeze,
    403=>[8040, 38, 18, 38, 19].freeze,
    505=>[8023, 67, 37, 67, 36].freeze,
    506=>[8023, 53, 47, 53, 46].freeze,
    507=>[8023, 92, 26, 92, 25].freeze,
    354=>[8012, 32, 42, 31, 42].freeze,
    355=>[8012, 70, 36, 69, 36].freeze,
    356=>[8012, 63, 32, 64, 32].freeze,
    357=>[8012, 26, 24, 25, 24].freeze,
    358=>[8012, 27, 16, 28, 16].freeze,
    359=>[8012, 44, 11, 44, 10].freeze,
    405=>[8026, 22, 7, 22, 6].freeze,
    508=>[8014, 18, 35, 18, 34].freeze,
    509=>[8013, 46, 19, 46, 20].freeze,
    510=>[8013, 50, 38, 50, 37].freeze,
    404=>[8040, 53, 27, 54, 27].freeze,
    406=>[8040, 44, 13, 43, 13].freeze,
    407=>[8040, 78, 35, 77, 35].freeze,
    511=>[8022, 44, 32, 44, 31].freeze,
    513=>[8017, 17, 32, 17, 33].freeze,
    514=>[8017, 13, 2, 14, 2].freeze,
    500=>[8017, 15, 16, 16, 16].freeze,
    408=>[8020, 35, 47, 35, 46].freeze,
    409=>[8020, 50, 13, 51, 13].freeze,
    360=>[8012, 20, 17, 20, 16].freeze,
    362=>[8033, 23, 35, 24, 35].freeze,
    410=>[8038, 57, 14, 58, 14].freeze,
    361=>[8012, 22, 9, 22, 10].freeze,
    411=>[8040, 70, 39, 70, 40].freeze,
    412=>[8040, 57, 17, 58, 17].freeze,
    413=>[8036, 70, 49, 70, 48].freeze,
    363=>[8033, 31, 27, 30, 27].freeze,
    521=>[8023, 78, 32, 77, 32].freeze,
    522=>[8023, 79, 18, 79, 19].freeze,
    523=>[8023, 31, 36, 31, 35].freeze,
    524=>[8017, 17, 14, 18, 14].freeze,
    650=>[8039, 32, 18, 33, 18].freeze,
    651=>[8039, 32, 16, 33, 16].freeze,
    520=>[8023, 90, 28, 89, 28].freeze,
    525=>[8021, 73, 35, 73, 36].freeze,
    527=>[8022, 36, 36, 36, 35].freeze,
    528=>[8021, 79, 28, 78, 28].freeze,
    529=>[8021, 78, 31, 77, 31].freeze,
    526=>[8022, 32, 44, 32, 43].freeze,
    374=>[8024, 40, 57, 40, 58].freeze,
    414=>[8018, 60, 18, 61, 18].freeze,
    415=>[8018, 36, 40, 37, 40].freeze,
    375=>[8034, 59, 18, 60, 18].freeze,
    416=>[8018, 34, 37, 33, 37].freeze,
    417=>[8018, 43, 36, 43, 37].freeze,
    418=>[8018, 54, 76, 55, 76].freeze,
    376=>[8025, 32, 24, 31, 24].freeze,
    419=>[8039, 37, 24, 38, 24].freeze,
    420=>[8040, 27, 13, 26, 13].freeze,
    421=>[8040, 39, 20, 39, 19].freeze,
    530=>[8021, 29, 12, 29, 13].freeze,
    377=>[8036, 67, 48, 68, 48].freeze,
    378=>[8036, 76, 46, 76, 47].freeze,
    422=>[8040, 41, 14, 41, 13].freeze,
    423=>[8040, 78, 28, 78, 29].freeze,
    424=>[8040, 76, 30, 75, 30].freeze,
    425=>[8040, 77, 37, 76, 37].freeze,
    426=>[8040, 59, 37, 59, 38].freeze,
    427=>[8040, 49, 44, 50, 44].freeze,
    428=>[8040, 47, 49, 48, 49].freeze,
    349=>[8020, 46, 41, 46, 40].freeze,
    350=>[8012, 27, 11, 27, 12].freeze,
    351=>[8024, 52, 15, 52, 14].freeze,
    352=>[8026, 44, 17, 43, 17].freeze,
    353=>[8012, 40, 37, 39, 37].freeze,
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
  def self.old_sight_name(row); "#{legacy_name(row)} trainer(1)"; end
  def self.name(row); "#{legacy_name(row)} trainer(4)"; end
  def self.known_name?(row,value)
    [name(row),old_sight_name(row),legacy_name(row)].include?(value)
  end
  def self.row_for(map,event)
    return nil unless map && event && event.map_id==map.map_id && map.events[event.id].equal?(event)
    row=ROWS.fetch(map.map_id,[]).find{|r|r[0]==event.id}
    return nil unless row && known_name?(row,event.name)
    raw=event.instance_variable_get(:@event)
    table=map.instance_variable_get(:@map)
    return nil unless raw.is_a?(RPG::Event) && table && table.events[event.id].equal?(raw) &&
      [raw.x,raw.y]==row[5,2] && known_name?(row,raw.name) && event.character_name==row[4]
    row
  end
  def self.active_event?(event)
    scope=Thread.current[KEY]
    scope && scope[3].equal?(event)
  end
  # A pinned trainer may stand on the original blocked marker tile 384.
  # Permit only this verified NPC to depart that tile, never the player.
  module SeatDeparture
    def passable?(x,y,d,strict=false)
      return true if super
      return false unless [2,4,6,8].include?(d) && !through && MapIDPaldeaTrainerSight.active?(self)
      live=map
      row=PaldeaRouteTrainerR18QA.row_for(live,self)
      return false unless row && [x,y]==row[5,2] && [self.x,self.y]==[x,y] &&
        live.data[x,y,0]==384 && (1..2).all?{|l|live.data[x,y,l]==0}
      nx=x+PaldeaRouteTrainerR18QA::DX[d];ny=y+PaldeaRouteTrainerR18QA::DY[d]
      return false unless live.valid?(nx,ny)
      allowed=strict ? live.passableStrict?(nx,ny,10-d,self) : live.passable?(nx,ny,10-d,self)
      return false unless allowed
      return false if live.events.values.any?{|e|!e.equal?(self) && !e.through && e.at_coordinate?(nx,ny)}
      return false if $game_player && !$game_player.through && [$game_player.x,$game_player.y]==[nx,ny]
      true
    end
  end
  module MapIDPaldeaTrainerSight
    def self.active?(event)
      event.trigger==2 && $game_self_switches && !$game_self_switches[[event.map_id,event.id,"A"]]
    end
  end
  def self.rotate_page!(page)
    page.move_type=3
    page.move_speed=3
    page.move_frequency=3
    page.direction_fix=false
    route=RPG::MoveRoute.new
    route.repeat=true
    route.skippable=true
    route.list=[RPG::MoveCommand.new(24,[]),RPG::MoveCommand.new(0,[])]
    page.move_route=route
    page
  end
  def self.adjacent?(event,player)
    (player.x-event.x).abs+(player.y-event.y).abs==1
  end
  def self.sees?(event,player)
    event.trigger==2 && pbEventCanReachPlayer?(event,player,4)
  end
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
    rotate_page!(p)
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
    ROWS[id].each{|row| install_one(id,map,tileset,row) unless L5_NEW_ATLAS_IDS.include?(row[0])}
  end
  # Reviewed PDF: only matched eID, source pin, map and coordinate pair.
  # The NPC remains a blocking event (through=false), even on 385 ground.
  ATLAS_OPEN_SEATS={
    665=>[8101,219852,26,14,26,15,:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",2,:PaldeaL5ExpansionQA].freeze,
    664=>[8101,219710,44,21,44,22,:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",2,:PaldeaL5ExpansionQA].freeze,
    430=>[8110, 219707, 26, 19, 25, 19, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 4, :PaldeaL5ExpansionQA].freeze,
    431=>[8111, 218249, 8, 6, 9, 6, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaL5ExpansionQA].freeze,
    432=>[8036, 218246, 69, 21, 70, 21, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 6, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    433=>[8036, 219508, 55, 18, 56, 18, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    434=>[8112, 219491, 12, 13, 12, 12, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaL5ExpansionQA].freeze,
    435=>[8112, 220259, 33, 12, 34, 12, :PALDEA_QA_L5_COOK, "BluePaldeaAuthor_Cook", 6, :PaldeaL5ExpansionQA].freeze,
    550=>[8092, 217985, 6, 34, 5, 34, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 4, :PaldeaL5ExpansionQA].freeze,
    551=>[8092, 218129, 40, 15, 39, 15, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaL5ExpansionQA].freeze,
    552=>[8092, 218130, 26, 18, 25, 18, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaL5ExpansionQA].freeze,
    553=>[8092, 218131, 12, 30, 12, 31, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 2, :PaldeaL5ExpansionQA].freeze,
    554=>[8092, 218754, 20, 24, 21, 24, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaL5ExpansionQA].freeze,
    555=>[8092, 218755, 34, 31, 33, 31, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaL5ExpansionQA].freeze,
    556=>[8092, 218756, 36, 17, 35, 17, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaL5ExpansionQA].freeze,
    557=>[8092, 218759, 15, 28, 16, 28, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 6, :PaldeaL5ExpansionQA].freeze,
    559=>[8092, 219187, 24, 8, 23, 8, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaL5ExpansionQA].freeze,
    560=>[8093, 217993, 18, 3, 19, 3, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaL5ExpansionQA].freeze,
    561=>[8093, 218235, 7, 33, 8, 33, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 6, :PaldeaL5ExpansionQA].freeze,
    562=>[8093, 218522, 38, 9, 37, 9, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 4, :PaldeaL5ExpansionQA].freeze,
    563=>[8093, 218525, 22, 7, 21, 7, :PALDEAN_SV_JANITOR, "NPC_SV_Janitor", 4, :PaldeaL5ExpansionQA].freeze,
    564=>[8093, 218534, 19, 12, 18, 12, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaL5ExpansionQA].freeze,
    565=>[8093, 218557, 15, 14, 16, 14, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 6, :PaldeaL5ExpansionQA].freeze,
    566=>[8093, 218558, 17, 9, 18, 9, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaL5ExpansionQA].freeze,
    569=>[8093, 218573, 27, 34, 27, 33, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaL5ExpansionQA].freeze,
    570=>[8093, 218865, 27, 27, 26, 27, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 4, :PaldeaL5ExpansionQA].freeze,
    571=>[8093, 218881, 11, 34, 11, 33, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaL5ExpansionQA].freeze,
    572=>[8093, 218925, 29, 24, 28, 24, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 4, :PaldeaL5ExpansionQA].freeze,
    574=>[8093, 219057, 12, 22, 13, 22, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaL5ExpansionQA].freeze,
    575=>[8093, 219058, 19, 31, 19, 30, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 8, :PaldeaL5ExpansionQA].freeze,
    567=>[8094, 218571, 22, 24, 23, 24, :PALDEAN_SV_MODEL, "NPC_SV_Model", 6, :PaldeaL5ExpansionQA].freeze,
    568=>[8094, 218572, 46, 24, 45, 24, :PALDEAN_SV_WAITRESS, "NPC_SV_Waitress", 4, :PaldeaL5ExpansionQA].freeze,
    531=>[8140, 218947, 10, 10, 10, 11, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaL5ExpansionQA].freeze,
    532=>[8140, 218945, 21, 12, 20, 12, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaL5ExpansionQA].freeze,
    533=>[8140, 218834, 22, 20, 22, 19, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaL5ExpansionQA].freeze,
    534=>[8141, 219660, 20, 18, 20, 17, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaL5ExpansionQA].freeze,
    652=>[8032, 218096, 44, 35, 45, 35, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 6, :PaldeaL5ExpansionQA].freeze,
    653=>[8032, 218873, 46, 4, 46, 5, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 2, :PaldeaL5ExpansionQA].freeze,
    654=>[8032, 218874, 31, 14, 31, 15, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 2, :PaldeaL5ExpansionQA].freeze,
    655=>[8032, 218875, 12, 23, 12, 24, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaL5ExpansionQA].freeze,
    656=>[8032, 218876, 11, 21, 11, 22, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaL5ExpansionQA].freeze,
    657=>[8032, 218877, 16, 10, 16, 11, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaL5ExpansionQA].freeze,
    658=>[8032, 218878, 17, 31, 17, 32, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaL5ExpansionQA].freeze,
    659=>[8032, 218879, 17, 29, 17, 30, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 2, :PaldeaL5ExpansionQA].freeze,
    660=>[8032, 218880, 22, 11, 22, 12, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 2, :PaldeaL5ExpansionQA].freeze,
    661=>[8102, 218251, 6, 22, 7, 22, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 6, :PaldeaL5ExpansionQA].freeze,
    662=>[8102, 218716, 27, 21, 27, 22, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaL5ExpansionQA].freeze,
    663=>[8102, 218256, 44, 22, 43, 22, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 4, :PaldeaL5ExpansionQA].freeze,
    438=>[8116, 219167, 15, 17, 14, 17, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 4, :PaldeaL5ExpansionQA].freeze,
    439=>[8116, 220321, 23, 16, 22, 16, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 4, :PaldeaL5ExpansionQA].freeze,
    440=>[8116, 219028, 28, 9, 28, 10, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaL5ExpansionQA].freeze,
    436=>[8113, 219347, 10, 9, 11, 9, :PALDEAN_SV_MODEL, "NPC_SV_Model", 6, :PaldeaL5ExpansionQA].freeze,
    441=>[8117, 219549, 32, 11, 31, 11, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaL5ExpansionQA].freeze,
    442=>[8117, 219551, 10, 14, 11, 14, :PALDEAN_SV_MODEL, "NPC_SV_Model", 6, :PaldeaL5ExpansionQA].freeze,
    443=>[8117, 220869, 15, 22, 16, 22, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaL5ExpansionQA].freeze,
    558=>[8096, 218906, 23, 13, 22, 13, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 4, :PaldeaL5ExpansionQA].freeze,
    573=>[8097, 218982, 24, 14, 23, 14, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 4, :PaldeaL5ExpansionQA].freeze,
    666=>[8103, 219926, 12, 8, 12, 9, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 2, :PaldeaL5ExpansionQA].freeze,
    445=>[8119, 218094, 11, 14, 10, 14, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 4, :PaldeaL5ExpansionQA].freeze,
    446=>[8120, 218481, 16, 12, 16, 11, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 8, :PaldeaL5ExpansionQA].freeze,
    667=>[8130, 219144, 15, 26, 15, 27, :PALDEAN_SV_MODEL, "NPC_SV_Model", 2, :PaldeaL5ExpansionQA].freeze,
    668=>[8131, 218885, 24, 14, 24, 15, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 2, :PaldeaL5ExpansionQA].freeze,
    669=>[8132, 218643, 28, 14, 27, 14, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 4, :PaldeaL5ExpansionQA].freeze,
    670=>[8133, 219874, 41, 20, 40, 20, :PALDEAN_SV_OFFICE_WORKER_WOMAN, "NPC_SV_Office_Woman", 4, :PaldeaL5ExpansionQA].freeze,
    437=>[8114, 218868, 19, 9, 18, 9, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaL5ExpansionQA].freeze,
    444=>[8118, 220261, 23, 4, 23, 5, :PALDEA_QA_L5_CABBIE, "PALDEA_QA_L5_CABBIE", 2, :PaldeaL5ExpansionQA].freeze,
    535=>[8022, 218854, 36, 26, 36, 27, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    400=>[8020, 218748, 78, 35, 78, 34, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    401=>[8020, 219700, 71, 35, 71, 34, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    501=>[8021, 218959, 21, 30, 21, 31, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    502=>[8023, 219613, 21, 31, 21, 32, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    503=>[8021, 220447, 21, 7, 22, 7, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    504=>[8021, 218706, 77, 25, 76, 25, :PALDEAN_SV_DRAGON_TAMER, "NPC_SV_Dragon_Tamer", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    402=>[8040, 219714, 38, 21, 38, 20, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    403=>[8040, 219713, 38, 18, 38, 19, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    505=>[8023, 218764, 67, 37, 67, 36, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    506=>[8023, 218843, 53, 47, 53, 46, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    507=>[8023, 219428, 92, 26, 92, 25, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    354=>[8012, 217729, 32, 42, 31, 42, :PALDEAN_SV_YOUNGSTER, "NPC_SV_Youngster", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    355=>[8012, 218091, 70, 36, 69, 36, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    356=>[8012, 218081, 63, 32, 64, 32, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    357=>[8012, 217759, 26, 24, 25, 24, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    358=>[8012, 217771, 27, 16, 28, 16, :PALDEAN_SV_JANITOR, "NPC_SV_Janitor", 6, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    359=>[8012, 217778, 44, 11, 44, 10, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    405=>[8026, 218458, 22, 7, 22, 6, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    508=>[8014, 217880, 18, 35, 18, 34, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 8, :PaldeaOpenSouthernGroundQA].freeze,
    509=>[8013, 217972, 46, 19, 46, 20, :PALDEA_QA_L5_POKEMANIAC, "BluePaldeaAuthor_PokeManiac", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    510=>[8013, 218604, 50, 38, 50, 37, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    404=>[8040, 219712, 53, 27, 54, 27, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    406=>[8040, 219240, 44, 13, 43, 13, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    407=>[8040, 219990, 78, 35, 77, 35, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    511=>[8022, 219644, 44, 32, 44, 31, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    513=>[8017, 218485, 17, 32, 17, 33, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    514=>[8017, 218482, 13, 2, 14, 2, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    500=>[8017, 218479, 15, 16, 16, 16, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    408=>[8020, 219369, 35, 47, 35, 46, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 8, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    409=>[8020, 219699, 50, 13, 51, 13, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasRedMaskP22Map8020QA].freeze,
    360=>[8012, 217762, 20, 17, 20, 16, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 8, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    362=>[8033, 220539, 23, 35, 24, 35, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasRedMaskP31Map8033CentroFinoQA].freeze,
    410=>[8038, 219388, 57, 14, 58, 14, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasEightMapsFromFinalPdfQA].freeze,
    361=>[8012, 217786, 22, 9, 22, 10, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    411=>[8040, 219991, 70, 39, 70, 40, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    412=>[8040, 219403, 57, 17, 58, 17, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    413=>[8036, 220256, 70, 49, 70, 48, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    363=>[8033, 220538, 31, 27, 30, 27, :PALDEA_QA_L5_CABBIE, "PALDEA_QA_L5_CABBIE", 4, :PaldeaAtlasRedMaskP31Map8033CentroFinoQA].freeze,
    521=>[8023, 218766, 78, 32, 77, 32, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    522=>[8023, 218922, 79, 18, 79, 19, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    523=>[8023, 220456, 31, 36, 31, 35, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    524=>[8017, 218483, 17, 14, 18, 14, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    650=>[8039, 219702, 32, 18, 33, 18, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaAtlasRedMaskP36Map8039CentroFinoQA].freeze,
    651=>[8039, 219703, 32, 16, 33, 16, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 6, :PaldeaAtlasRedMaskP36Map8039CentroFinoQA].freeze,
    520=>[8023, 219427, 90, 28, 89, 28, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    525=>[8021, 218767, 73, 35, 73, 36, :PALDEA_QA_L5_CABBIE, "PALDEA_QA_L5_CABBIE", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    527=>[8022, 218970, 36, 36, 36, 35, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    528=>[8021, 218702, 79, 28, 78, 28, :PALDEA_QA_ROUTE_JAN, "BluePaldeaAuthor_MedaliWaiter", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    529=>[8021, 218705, 78, 31, 77, 31, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    526=>[8022, 219643, 32, 44, 32, 43, :PALDEA_QA_L5_CABBIE, "PALDEA_QA_L5_CABBIE", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    374=>[8024, 220255, 40, 57, 40, 58, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 2, :PaldeaAtlasRedMaskP26Map8024QA].freeze,
    414=>[8018, 218135, 60, 18, 61, 18, :PALDEAN_SV_COURIER, "NPC_SV_Courier", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    415=>[8018, 217934, 36, 40, 37, 40, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    375=>[8034, 218709, 59, 18, 60, 18, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 6, :PaldeaFreeWalkCascarrafaAsadoQA].freeze,
    416=>[8018, 217931, 34, 37, 33, 37, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    417=>[8018, 217935, 43, 36, 43, 37, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    418=>[8018, 218098, 54, 76, 55, 76, :PALDEA_QA_L5_CABBIE, "PALDEA_QA_L5_CABBIE", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    376=>[8025, 219351, 32, 24, 31, 24, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 4, :PaldeaAtlasRedMaskP27Map8025QA].freeze,
    419=>[8039, 219701, 37, 24, 38, 24, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 6, :PaldeaAtlasRedMaskP36Map8039CentroFinoQA].freeze,
    420=>[8040, 219715, 27, 13, 26, 13, :PALDEAN_SV_SCIENTIST, "NPC_SV_Scientist", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    421=>[8040, 220044, 39, 20, 39, 19, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    530=>[8021, 219641, 29, 12, 29, 13, :PALDEAN_SV_WORKER, "NPC_SV_Worker", 2, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
    377=>[8036, 220532, 67, 48, 68, 48, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    378=>[8036, 220260, 76, 46, 76, 47, :PALDEAN_SV_OFFICE_WORKER_MAN, "NPC_SV_Office_Worker_Man", 2, :PaldeaAtlasRedMaskP33Map8036QA].freeze,
    422=>[8040, 219235, 41, 14, 41, 13, :PALDEAN_SV_BACKPACKER, "NPC_SV_Backpacker", 8, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    423=>[8040, 219404, 78, 28, 78, 29, :PALDEA_QA_L5_HIKER_F, "PALDEA_QA_L5_HIKER_F", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    424=>[8040, 219983, 76, 30, 75, 30, :PALDEA_QA_L5_MUSICIAN, "PALDEA_QA_L5_MUSICIAN", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    425=>[8040, 219987, 77, 37, 76, 37, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    426=>[8040, 219406, 59, 37, 59, 38, :PALDEAN_SV_ARTIST, "NPC_SV_Artist", 2, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    427=>[8040, 219717, 49, 44, 50, 44, :PALDEA_QA_L5_STUDENT_M, "BluePaldeaAuthor_StudentBoy", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
    428=>[8040, 219854, 47, 49, 48, 49, :PALDEAN_SV_BLACK_BELT, "NPC_SV_Black_Belt", 6, :PaldeaAtlasFourteenMapsFromFinalPdfQA].freeze,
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
    353=>[8012, 217738, 40, 37, 39, 37, :PALDEAN_SV_SCHOOLKID_GIRL, "NPC_SV_Schoolkid_Girl", 4, :PaldeaAtlasSixMapsFromFinalPdfQA].freeze,
  }.freeze
  def self.terrain_owner_ready?(p,id)
    return false unless Object.const_defined?(p,false)
    m=Object.const_get(p,false)
    return m.active?(id) if p==:PaldeaL5ExpansionQA
    if p==:PaldeaFreeWalkCascarrafaAsadoQA && id==8034
      v=m.instance_variable_get(:@verified)
      return v.is_a?(Hash) && v[8034]==true && m.instance_variable_get(:@bound)==true
    end
    m.instance_variable_get(:@enabled)==true
  end
  def self.atlas_open_seat?(id,map,tileset,row)
    eid,source,_,type,sprite,x,y,sx,sy,dir=row
    pin=ATLAS_OPEN_SEATS[eid]
    return false unless pin && pin[0,9]==[id,source,x,y,sx,sy,type,sprite,dir] &&
      (x-sx).abs+(y-sy).abs==1 && x+DX.fetch(dir,0)==sx && y+DY.fetch(dir,0)==sy &&
      Object.const_defined?(pin[9],false)
    return false unless terrain_owner_ready?(pin[9],id)
    if pin[9]==:PaldeaL5ExpansionQA
      sand=(id==8094 && eid==568 && source==218572 && [x,y,sx,sy]==[46,24,45,24])
      kind=(sand ? :sand : :dry)
      return PaldeaL5ExpansionQA.point?(map,tileset,x,y,kind) && PaldeaL5ExpansionQA.point?(map,tileset,sx,sy,kind)
    end
    return false unless map.data[x,y,0]==385 && map.data[sx,sy,0]==385 &&
      (1..2).all?{|layer|map.data[x,y,layer]==0 && map.data[sx,sy,layer]==0}
    (tileset.passages[385]&15)==0 && tileset.priorities[385]==0 &&
      tileset.terrain_tags[385]==0
  end
  L5_NEW_ATLAS_IDS=[664,665,353,400,401,501,502,503,504,402,403,505,506,507,354,355,356,357,358,359,405,508,509,510,404,406,407,511,513,514,500,408,409,360,362,410,361,411,412,413,363,521,522,523,524,650,651,520,525,527,528,529,526,374,414,415,375,416,417,418,376,419,420,421,530,377,378,422,423,424,425,426,427,428,430,431,432,433,434,435,550,551,552,553,554,555,556,557,559,560,561,562,563,564,565,566,569,570,571,572,574,575,567,568,531,532,533,534,652,653,654,655,656,657,658,659,660,661,662,663,438,439,440,436,441,442,443,558,573,666,445,446,667,668,669,670,437,444,535].freeze
  def self.install_one(id,map,tileset,row)
    eid,_,_,_,_,x,y,sx,sy=row
    return reject(id,"geometry") unless [x,y,sx,sy].all?{|n|n>=0} && x<map.width && sx<map.width && y<map.height && sy<map.height
    if R20_IDS.include?(eid)
      return reject(id,"r20 art or roster not verified") unless @r20_ready[eid]
      return reject(id,"r20 collision module not verified") if R20_TERRAIN[eid] && !r20_map_ready?(id)
    end
    if eid==353
      return reject(id,"atlas owner is not ready") unless defined?(PaldeaAtlasSixMapsFromFinalPdfQA) &&
        PaldeaAtlasSixMapsFromFinalPdfQA.instance_variable_get(:@enabled)==true &&
        id==8012 && row[1]==217738 && row[3]==:PALDEAN_SV_SCHOOLKID_GIRL &&
        row[4]=="NPC_SV_Schoolkid_Girl" && [x,y,sx,sy,row[9]]==[40,37,39,37,4]
    end
    if L5_NEW_ATLAS_IDS.include?(eid)
      if id==8014
        return reject(id,"P16 legacy terrain is not active") unless defined?(PaldeaOpenSouthernGroundQA) &&
          PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled)==true &&
          PaldeaOpenSouthernGroundQA.instance_variable_get(:@klawf) &&
          map.width==136 && map.height==48 && map.tileset_id==296 &&
          map.data[x,y,0]==385 && map.data[sx,sy,0]==385
      end
      atlas_pin=ATLAS_OPEN_SEATS[eid]
      return reject(id,"new atlas identity") unless atlas_pin &&
        atlas_pin[0,9]==[id,row[1],x,y,sx,sy,row[3],row[4],row[9]] &&
        Object.const_defined?(atlas_pin[9],false) &&
        terrain_owner_ready?(atlas_pin[9],id) && atlas_open_seat?(id,map,tileset,row)
    end
    approved=VISUAL_OPEN_APPROACH[eid]==[id,x,y,sx,sy]
    detached=defined?(PaldeaL5ExpansionQA) && PaldeaL5ExpansionQA.active?(id)
    if detached
      return reject(id,"detached geometry") unless atlas_open_seat?(id,map,tileset,row)
    else
    # Approved 384 for the approach is opened by the pinned collision mask later in setup.
    # If the map came from a newer File D, exclusive dry cells can already be 385.
    standing=(map.data[x,y,0]==384 || approved && map.data[x,y,0]==385 || atlas_open_seat?(id,map,tileset,row))
    approach=(map.data[sx,sy,0]==385 || approved && map.data[sx,sy,0]==384)
    return reject(id,"geometry") unless standing && approach &&
      (1..2).all?{|l|map.data[x,y,l]==0 && map.data[sx,sy,l]==0} &&
      (tileset.passages[384]&15)==15 && (tileset.passages[385]&15)==0 &&
      tileset.terrain_tags[385]==0
    end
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
    current=live.events[eid]; previous=raw.events[eid]
    return false unless current.is_a?(Game_Event) && previous.is_a?(RPG::Event) &&
      current.instance_variable_get(:@event).equal?(previous) && current.id==eid &&
      [previous.x,previous.y]==row[5,2] && known_name?(row,previous.name) &&
      current.name==previous.name && !current.starting &&
      !current.instance_variable_get(:@erased) && !current.instance_variable_get(:@move_route_forcing) &&
      previous.pages.size==2
    before,after=previous.pages
    return false unless [0,2].include?(before.trigger) && after.trigger==0 &&
      !before.through && !after.through && !before.condition.self_switch_valid &&
      after.condition.self_switch_valid && after.condition.self_switch_ch=="A" &&
      [before,after].all?{|p|p.graphic.character_name==row[4] && p.graphic.direction==row[9] &&
        p.list.map(&:code)==[355,0]}
    expected=build_event(row)
    return false unless ([["PaldeaRouteTrainerR18QA.fight(@event_id,get_character(0))"]]+
      LEGACY.map{|klass|["#{klass}.fight(@event_id,get_character(0))"]}).include?(before.list[0].parameters) &&
      after.list[0].parameters==expected.pages[1].list[0].parameters
    return true if previous.name==name(row) && previous.pages.all?{|p|
      p.move_type==3 && p.move_route.list.map(&:code)==[24,0]}
    previous.name=name(row)
    previous.pages=expected.pages
    current.refresh
    live.need_refresh=true
    Paldea02.note("L5_R18_SIGHT4_MIGRATED map=#{live.map_id} event=#{eid}")
    true
  end

  def self.reject(id,reason)
    Paldea02.note("L5_R18_BLOCKED map=#{id} reason=#{reason}")
    false
  end
  # Violet and Scarlet Trainer ID 256 export: Greedent's sex is native Random.
  def self.native_random_gender?(row,species,form,level,gender)
    row && row[0,5]==[530,219641,"Abel",:PALDEAN_SV_WORKER,"NPC_SV_Worker"] &&
      ROWS.fetch(8021,[]).include?(row) && row[10].length==1 &&
      row[10].first[0,4]==[:GREEDENT,0,22,nil] &&
      [species,form,level,gender]==[:GREEDENT,0,22,nil]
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
    return false unless id==eid && row_for(map,event).equal?(row) && map.valid?(p.x,p.y) &&
      event.trigger==2 && !event.jumping? && !event.moving?
    key=[map.map_id,id,"A"]
    return false if $game_self_switches[key] || Thread.current[KEY] || temp.in_battle ||
      temp.player_transferring || !temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
    return false if $PokemonGlobal && $PokemonGlobal.surfing
    seen=sees?(event,p)
    spoken=adjacent?(event,p) && p.x+DX.fetch(p.direction,0)==event.x && p.y+DY.fetch(p.direction,0)==event.y
    return false unless seen || spoken
    if seen
      Paldea02.note("L5_R18_SIGHT_START source=#{source} map=#{map.map_id} player=#{p.x},#{p.y}")
      pbNoticePlayer(event,true)
      return false unless $game_map.equal?(map) && $game_temp.equal?(temp) &&
        map.events[id].equal?(event) && !temp.player_transferring && !$game_self_switches[key] &&
        adjacent?(event,p) && !event.moving? && pbEventFacesPlayer?(event,p,1)
    end
    return false unless adjacent?(event,p) && row_for(map,event).equal?(row)
    # The sixth value is optional; inherited five-value records still hold no item.
    expected=roster.map{|species,form,level,gender,moves,held|
      [species,form,level,gender,moves,held]}
    party=expected.map do |species,form,level,gender,moves,held|
      pkmn={species:species,form:form,level:level,moves:moves.dup,item:held,no_tera:true}
      pkmn[:gender]=gender unless native_random_gender?(row,species,form,level,gender)
      pkmn
    end
    # Keep the historical title/IDs for cached QA events; only the battle label changes.
    display_title=(map.map_id==8012 && eid==330 && source==217776 && type==:PALDEAN_SV_YOUNGSTER) ? "Luka" : title
    # Preserve row/event identity and the existing diagnostic label. Change only the trainer's real_name.
    real_name=R36_DISPLAY_NAMES.fetch([map.map_id,eid,source,type],display_title)
    record=GameData::Trainer.new({id:[type,title,0],trainer_type:type,real_name:real_name,version:0,
      items:[],pokemon:party}).to_trainer
    actual=record.party.map{|foe| [foe.species,foe.form,foe.level,foe.gender,foe.moves.map(&:id),foe.item_id]}
    if actual.length==1 && native_random_gender?(row,*expected.first[0,4])
      return reject(map.map_id,"Greedent sex distribution") unless [0,1].include?(actual.first[3])
      actual.first[3]=nil
    end
    return reject(map.map_id,"roster or held item") unless actual==expected
    begin
      Thread.current[KEY]=[map,temp,type,event]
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

  # Retry an inherited atlas row only when terrain is effective and its event was never bound.
  # Do not migrate or touch a live or restored row on this fallback.
  def self.inherited_atlas_retry?(id,map,tileset,row)
    eid,_,_,_,_,x,y,sx,sy=row
    return false if L5_NEW_ATLAS_IDS.include?(eid) || !ATLAS_OPEN_SEATS.key?(eid)
    return false unless [x,y,sx,sy].all?{|n|n>=0} && x<map.width && sx<map.width && y<map.height && sy<map.height
    atlas_open_seat?(id,map,tileset,row)
  end

  def self.refresh_cached!(factory, post_terrain=false)
    return false unless @ready && clone? && factory.is_a?(PokemonMapFactory)
    factory.maps.each do |live|
      next unless live.is_a?(Game_Map)
      rows=ROWS[live.map_id]
      next unless rows && PaldeaIntegrated.approved?(live.map_id) && live.events.is_a?(Hash)
      raw=live.instance_variable_get(:@map)
      next unless raw.is_a?(RPG::Map) && raw.events.is_a?(Hash)
      rows.each do |row|
        eid=row[0]
        fresh=L5_NEW_ATLAS_IDS.include?(eid)
        inherited_retry=post_terrain && !fresh
        next unless fresh==post_terrain || inherited_retry
        if live.events.key?(eid) || raw.events.key?(eid)
          replace_manual!(live,raw,row) unless inherited_retry
          next
        end
        next if inherited_retry && !inherited_atlas_retry?(live.map_id,raw,live,row)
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

  # Registered by the boot only after all terrain handlers, not by bind! above.
  def self.install_after_terrain!(id,map,role)
    return false unless @ready && clone? && PaldeaIntegrated.approved?(id) && ROWS[id]
    ROWS[id].each do |row|
      eid=row[0]
      next if map.events.key?(eid)
      next unless L5_NEW_ATLAS_IDS.include?(eid) || inherited_atlas_retry?(id,map,role,row)
      install_one(id,map,role,row)
    end
    true
  end
  module ReloadAfterTerrain
    def load_map(*args,**kwargs,&block)
      result=super
      PaldeaRouteTrainerR18QA.refresh_cached!($map_factory,true)
      result
    end
  end
  def self.bind_after_terrain!
    return false unless @ready && clone? && !@after_terrain_bound
    EventHandlers.add(:on_game_map_setup,:paldea_l5_after_effective_terrain,
      proc{|id,map,role| PaldeaRouteTrainerR18QA.install_after_terrain!(id,map,role)})
    Game.singleton_class.prepend(ReloadAfterTerrain)
    @after_terrain_bound=true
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
    if r20_art[:PALDEA_QA_L5_CABBIE]
      begin
        kind=:PALDEA_QA_L5_CABBIE
        raise "Cabbie type already registered" if GameData::TrainerType.exists?(kind)
        GameData::TrainerType.register({id:kind,real_name:"Taxista",gender:0,base_money:160,skill_level:100,flags:[]})
        r20_art[kind]=GameData::TrainerType.exists?(kind)
      rescue StandardError,ScriptError=>e
        r20_art[:PALDEA_QA_L5_CABBIE]=false
        Paldea02.fail_at("L5_CABBIE_CLASS_REFUSED",e)
      end
    end
    configured.each do |r|
      next unless R20_IDS.include?(r[0])
      exact_forms=!R24_EXACT_IDS.include?(r[0]) || r[10].all? do |s,f,l,g,m,held|
        found=GameData::Species.get_species_form(s,f)
        found && found.species==s && found.form==f && l.is_a?(Integer) && l.between?(1,100) &&
          ([0,1,2].include?(g) || native_random_gender?(r,s,f,l,g)) && (1..4).include?(m.length)
      end
      @r20_ready[r[0]]=exact_forms && valid_row.call(r) && r20_art.fetch(r[3],true)
    end
    PaldeaAndroidGymDuel.singleton_class.prepend(ExactRoster) unless PaldeaAndroidGymDuel.singleton_class.ancestors.include?(ExactRoster)
    @ready=true
    Game_Event.prepend(SeatDeparture) unless Game_Event.ancestors.include?(SeatDeparture)
    Game.singleton_class.prepend(ReloadMissing) unless Game.singleton_class.ancestors.include?(ReloadMissing)
    EventHandlers.add(:on_game_map_setup,:paldea_route_trainer_l5_r18,
      proc{|id,map,tileset|PaldeaRouteTrainerR18QA.install_event(id,map,tileset)})
    Paldea02.note("L5_R54RICARDO_READY fifty core; #{@r20_ready.values.count(true)} optional row pins ready")
    Paldea02.note("L5_TRAINER_SIGHT4_READY count=#{configured.length}")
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

