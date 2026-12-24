# frozen_string_literal: true
# L5-R13: eight optional route trainers for the disposable Paldea map.
module PaldeaRouteTrainerR18QA
  AUDIO=["Blue_Paldea_SV2024_1_39.ogg","Blue_Paldea_SV2024_1_40.ogg"].freeze
  PINS={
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
  ROWS={
    8013=>[[201,217949,"Alba",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",32,33,32,32,8,[[:PICHU,0,9,0,%i[TAILWHIP THUNDERSHOCK PLAYNICE SWEETKISS].freeze].freeze].freeze].freeze,[204,218026,"Aday",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",51,30,51,31,2,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze].freeze].freeze,[242,217953,"Raul",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",26,20,26,21,2,[[:MASCHIFF,0,11,0,%i[SCARYFACE LICK SNARL HONECLAWS].freeze].freeze].freeze].freeze,[243,217978,"Alessandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",35,25,35,26,2,[[:SHROOMISH,0,10,0,%i[TACKLE ABSORB STUNSPORE LEECHSEED].freeze].freeze].freeze].freeze,[244,218044,"Noa",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,35,54,34,8,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze,[:DRIFLOON,0,8,0,%i[FOCUSENERGY GUST ASTONISH].freeze].freeze].freeze].freeze,[245,218051,"Roi",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",39,43,39,42,8,[[:KRICKETOT,0,8,0,%i[TACKLE GROWL STRUGGLEBUG].freeze].freeze].freeze].freeze,[248,218605,"Manuel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,30,37,30,6,[[:SPEWPA,0,9,0,%i[PROTECT HARDEN].freeze].freeze].freeze].freeze].freeze,
    8014=>[[202,218741,"Laura",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",43,13,42,13,4,[[:VIVILLON,5,12,0,%i[STUNSPORE SLEEPPOWDER STRUGGLEBUG LIGHTSCREEN].freeze].freeze].freeze].freeze,[205,218432,"Cristina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,21,53,21,4,[[:GASTLY,0,13,0,%i[LICK HYPNOSIS MEANLOOK PAYBACK].freeze].freeze,[:MURKROW,0,13,0,%i[PECK ASTONISH GUST HAZE].freeze].freeze].freeze].freeze,[206,219002,"Nora",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",51,22,51,21,8,[[:LUVDISC,0,14,1,%i[CHARM WATERGUN AGILITY WISH].freeze].freeze].freeze].freeze,[207,218858,"Amaia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",60,20,60,19,8,[[:HAPPINY,0,13,1,%i[COPYCAT DEFENSECURL SWEETKISS DISARMINGVOICE].freeze].freeze].freeze].freeze,[240,217867,"Martina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",11,36,10,36,4,[[:ARROKUDA,0,11,0,%i[PECK AQUAJET FURYATTACK].freeze].freeze].freeze].freeze,[241,217881,"Alicia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",24,28,23,28,4,[[:IGGLYBUFF,0,11,1,%i[SING COPYCAT DEFENSECURL SWEETKISS].freeze].freeze].freeze].freeze,[247,218402,"Miguel",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",16,29,15,29,4,[[:CRABRAWLER,0,12,0,%i[VISEGRIP ROCKSMASH LEER].freeze].freeze].freeze].freeze,[249,218712,"Benjamin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",33,22,32,22,4,[[:SUNKERN,0,12,0,%i[TACKLE GROWTH ABSORB MEGADRAIN].freeze].freeze,[:BONSLY,0,12,0,%i[COPYCAT FLAIL ROCKTHROW BLOCK].freeze].freeze].freeze].freeze,[250,218730,"Noelia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",43,23,42,23,4,[[:TOXEL,0,13,0,%i[FLAIL BELCH NUZZLE TEARFULLOOK].freeze].freeze].freeze].freeze,[251,218965,"Clara",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",36,8,35,8,4,[[:HOPPIP,0,17,0,%i[STUNSPORE SLEEPPOWDER BULLETSEED SYNTHESIS].freeze].freeze,[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze,[:BARBOACH,0,17,0,%i[MUDSLAP REST SNORE WATERPULSE].freeze].freeze].freeze].freeze,[252,218986,"Rayan",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,31,57,31,4,[[:DIGLETT,0,15,0,%i[SANDATTACK GROWL ASTONISH MUDSLAP].freeze].freeze,[:LUXIO,0,15,0,%i[LEER THUNDERSHOCK CHARGE BITE].freeze].freeze].freeze].freeze].freeze,
    8036=>[[203,220258,"Jan",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",30,55,30,54,8,[[:RAICHU,0,53,0,%i[TAILWHIP DOUBLETEAM LIGHTSCREEN THUNDERBOLT].freeze].freeze].freeze].freeze,[228,218698,"Leandro",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",46,50,45,50,4,[[:MISMAGIUS,0,53,0,%i[MAGICALLEAF POWERGEM PHANTOMFORCE MYSTICALFIRE].freeze].freeze].freeze].freeze].freeze,
    8020=>[[208,220193,"Ander",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",55,31,56,31,6,[[:BERGMITE,0,30,0,%i[BITE ICEFANG IRONDEFENSE RECOVER].freeze].freeze].freeze].freeze,[253,219368,"Coral",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",27,42,28,42,6,[[:DEDENNE,0,29,0,%i[CHARGE THUNDERSHOCK CHARM PARABOLICCHARGE].freeze].freeze].freeze].freeze].freeze,
    8018=>[[211,218132,"Yasmin",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",50,33,49,33,4,[[:TEDDIURSA,0,16,0,%i[FLING BABYDOLLEYES FURYSWIPES PAYBACK].freeze].freeze,[:TINKATINK,0,16,1,%i[BABYDOLLEYES METALCLAW COVET ROCKSMASH].freeze].freeze].freeze].freeze,[212,218134,"Nuria",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",63,35,62,35,4,[[:DUNSPARCE,0,16,0,%i[MUDSLAP ROLLOUT GLARE SCREECH].freeze].freeze].freeze].freeze,[213,218411,"Jon",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",35,34,34,34,4,[[:MEDITITE,0,15,0,%i[WORKUP DETECT ENDURE FEINT].freeze].freeze].freeze].freeze,[214,218893,"Tristan",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",50,67,51,67,6,[[:SALANDIT,0,17,0,%i[POISONGAS SMOG EMBER POISONFANG].freeze].freeze].freeze].freeze,[215,219556,"Alejandra",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",23,29,24,29,6,[[:DREEPY,0,16,0,%i[BITE QUICKATTACK ASTONISH INFESTATION].freeze].freeze].freeze].freeze,[221,219696,"Leo",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",51,72,52,72,6,[[:PINCURCHIN,0,17,0,%i[THUNDERSHOCK WATERGUN CHARGE FURYATTACK].freeze].freeze].freeze].freeze,[231,220179,"Isabel",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",20,27,20,26,8,[[:SINISTEA,0,15,2,%i[WITHDRAW ASTONISH AROMATICMIST MEGADRAIN].freeze].freeze].freeze].freeze].freeze,
    8022=>[[216,219589,"Beatriz",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",28,41,27,41,4,[[:ALOMOMOLA,0,20,0,%i[AQUARING AQUAJET HELPINGHAND WIDEGUARD].freeze].freeze].freeze].freeze].freeze,
    8040=>[[217,219405,"Marcos",:PALDEAN_SV_BLACK_BELT,"NPC_SV_Black_Belt",56,29,57,29,6,[[:PAWMOT,0,35,0,%i[SPARK ARMTHRUST THUNDERWAVE SLAM].freeze].freeze].freeze].freeze,[229,219989,"Abraham",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",59,40,59,41,2,[[:CACTURNE,0,36,0,%i[INGRAIN PAYBACK SPIKES SUCKERPUNCH].freeze].freeze,[:WUGTRIO,0,36,0,%i[WATERPULSE HEADBUTT TRIPLEDIVE DIG].freeze].freeze].freeze].freeze,[230,220079,"Denis",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",58,42,59,42,6,[[:MORGREM,0,35,0,%i[SWAGGER SUCKERPUNCH TORMENT DARKPULSE].freeze].freeze,[:KILOWATTREL,0,35,0,%i[SPARK UPROAR ROOST DUALWINGBEAT].freeze].freeze].freeze].freeze].freeze,
    8017=>[[220,218490,"Rocio",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",31,9,32,9,6,[[:BRAMBLEGHAST,0,41,0,%i[MEGADRAIN DISABLE PHANTOMFORCE GIGADRAIN].freeze].freeze].freeze].freeze].freeze,
    8019=>[[222,218889,"Yassin",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",28,28,28,29,2,[[:SANDYGAST,0,23,0,%i[ASTONISH SANDTOMB MEGADRAIN SANDATTACK].freeze].freeze,[:MASQUERAIN,0,23,0,%i[SOAK GUST SCARYFACE AIRCUTTER].freeze].freeze].freeze].freeze,[223,220161,"Fatima",:PALDEA_QA_L5_HIKER_F,"PALDEA_QA_L5_HIKER_F",51,20,51,21,2,[[:GIRAFARIG,0,24,0,%i[ASSURANCE STOMP PSYBEAM AGILITY].freeze].freeze].freeze].freeze,[246,218252,"Abril",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",53,4,53,5,2,[[:SEVIPER,0,24,0,%i[SCREECH GLARE POISONFANG VENOSHOCK].freeze].freeze].freeze].freeze,[254,220293,"Virginia",:PALDEAN_SV_DRAGON_TAMER,"NPC_SV_Dragon_Tamer",58,13,59,13,6,[[:GABITE,0,24,0,%i[TACKLE DRAGONBREATH SANDTOMB BULLDOZE].freeze].freeze].freeze].freeze].freeze,
    8023=>[[224,218912,"Lidia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",48,34,49,34,6,[[:KRICKETUNE,0,25,0,%i[GROWL ABSORB SING FOCUSENERGY].freeze].freeze].freeze].freeze].freeze,
    8034=>[[225,218674,"Belen",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",36,37,37,37,6,[[:CAPSAKID,0,24,0,%i[RAZORLEAF SUNNYDAY BULLETSEED HEADBUTT].freeze].freeze,[:ORICORIO,2,24,1,%i[AIRCUTTER BATONPASS FEATHERDANCE ACROBATICS].freeze].freeze].freeze].freeze,[226,218758,"Ismael",:PALDEA_QA_L5_STUDENT_M,"BluePaldeaAuthor_StudentBoy",60,26,59,26,4,[[:CLAUNCHER,0,23,0,%i[VISEGRIP FLAIL AQUAJET SMACKDOWN].freeze].freeze].freeze].freeze,[227,219175,"Claudia",:PALDEA_QA_L5_MUSICIAN,"PALDEA_QA_L5_MUSICIAN",51,30,52,30,6,[[:DEERLING,2,22,0,%i[DOUBLEKICK LEECHSEED BULLETSEED TAKEDOWN].freeze].freeze,[:WIGGLYTUFF,0,22,1,%i[DOUBLEEDGE BODYSLAM CHARM PLAYROUGH].freeze].freeze].freeze].freeze].freeze,
  }.freeze
  VISUAL_OPEN_APPROACH={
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
  def self.install_one(id,map,tileset,row)
    eid,_,_,_,_,x,y,sx,sy=row
    return reject(id,"geometry") unless [x,y,sx,sy].all?{|n|n>=0} && x<map.width && sx<map.width && y<map.height && sy<map.height
    approved=VISUAL_OPEN_APPROACH[eid]==[id,x,y,sx,sy]
    # Approved 384 for the approach is opened by the pinned collision mask later in setup.
    # If the map came from a newer File D, exclusive dry cells can already be 385.
    standing=(map.data[x,y,0]==384 || approved && map.data[x,y,0]==385)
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
    party=roster.map{|species,form,level,gender,moves|
      {species:species,form:form,level:level,gender:gender,moves:moves.dup,no_tera:true}}
    record=GameData::Trainer.new({id:[type,title,0],trainer_type:type,real_name:title,version:0,
      items:[],pokemon:party}).to_trainer
    actual=record.party.map{|foe| [foe.species,foe.form,foe.level,foe.gender,foe.moves.map(&:id)]}
    return reject(map.map_id,"roster") unless actual==roster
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
      Paldea02.note("L5_R18_BATTLE source=#{source} type=#{type} name=#{title} party=#{roster.map{|r| r[0,4].join(":")}.join(",")}")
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

  def self.bind!
    return false unless clone? && defined?(PaldeaAndroidGymDuel) && defined?(PaldeaIntegrated)
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,pin|PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,32_000_000)}
    return false unless register_jan && register_extra
    return false unless ROWS.values.flatten(1).all?{|r| GameData::TrainerType.exists?(r[3]) &&
      r[10].all?{|s,f,l,g,m| GameData::Species.exists?(s) && m.all?{|move|GameData::Move.exists?(move)}}}
    PaldeaAndroidGymDuel.singleton_class.prepend(ExactRoster) unless PaldeaAndroidGymDuel.singleton_class.ancestors.include?(ExactRoster)
    @ready=true
    Game.singleton_class.prepend(ReloadMissing) unless Game.singleton_class.ancestors.include?(ReloadMissing)
    EventHandlers.add(:on_game_map_setup,:paldea_route_trainer_l5_r18,
      proc{|id,map,tileset|PaldeaRouteTrainerR18QA.install_event(id,map,tileset)})
    Paldea02.note("L5_R18_READY forty-two candidates")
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

