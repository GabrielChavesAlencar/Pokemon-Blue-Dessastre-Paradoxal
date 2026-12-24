# frozen_string_literal: true
# L5-R13: eight optional route trainers for the disposable Paldea map.
module PaldeaRouteTrainerR13QA
  AUDIO=["Blue_Paldea_SV2024_1_39.ogg","Blue_Paldea_SV2024_1_40.ogg"].freeze
  PINS={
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
    8013=>[[201,217949,"Alba",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",32,33,32,32,8,[[:PICHU,0,9,0,%i[TAILWHIP THUNDERSHOCK PLAYNICE SWEETKISS].freeze].freeze].freeze].freeze,[204,218026,"Aday",:PALDEAN_SV_YOUNGSTER,"NPC_SV_Youngster",51,30,51,31,2,[[:SCATTERBUG,0,8,0,%i[TACKLE STRINGSHOT STUNSPORE].freeze].freeze].freeze].freeze].freeze,
    8014=>[[202,218741,"Laura",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",43,13,42,13,4,[[:VIVILLON,5,12,0,%i[STUNSPORE SLEEPPOWDER STRUGGLEBUG LIGHTSCREEN].freeze].freeze].freeze].freeze,[205,218432,"Cristina",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",54,21,53,21,4,[[:GASTLY,0,13,0,%i[LICK HYPNOSIS MEANLOOK PAYBACK].freeze].freeze,[:MURKROW,0,13,0,%i[PECK ASTONISH GUST HAZE].freeze].freeze].freeze].freeze,[206,219002,"Nora",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",51,22,51,21,8,[[:LUVDISC,0,14,1,%i[CHARM WATERGUN AGILITY WISH].freeze].freeze].freeze].freeze,[207,218858,"Amaia",:PALDEAN_SV_SCHOOLKID_GIRL,"NPC_SV_Schoolkid_Girl",60,20,60,19,8,[[:HAPPINY,0,13,1,%i[COPYCAT DEFENSECURL SWEETKISS DISARMINGVOICE].freeze].freeze].freeze].freeze].freeze,
    8036=>[[203,220258,"Jan",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",30,55,30,54,8,[[:RAICHU,0,53,0,%i[TAILWHIP DOUBLETEAM LIGHTSCREEN THUNDERBOLT].freeze].freeze].freeze].freeze].freeze,
    8020=>[[208,220193,"Ander",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",55,31,56,31,6,[[:BERGMITE,0,30,0,%i[BITE ICEFANG IRONDEFENSE RECOVER].freeze].freeze].freeze].freeze].freeze,
  }.freeze
  DX={2=>0,4=>-1,6=>1,8=>0}.freeze
  DY={2=>1,4=>0,6=>0,8=>-1}.freeze
  KEY=:paldea_route_trainer_pilot_qa

  def self.name(row); "Paldea: Trainer #{row[1]} #{row[2]} [QA]"; end
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.guard?(type)
    t=Thread.current[KEY]
    t && $game_map.equal?(t[0]) && $game_temp.equal?(t[1]) && t[2]==type
  end
  module ExactRoster
    def cue(win)
      if scope && PaldeaRouteTrainerR13QA.guard?(scope[:trainer].trainer_type)
        return PaldeaIntegrated.audio(PaldeaRouteTrainerR13QA::AUDIO[win ? 1 : 0],win)
      end
      super
    end
    def owner?(type)
      PaldeaRouteTrainerR13QA.guard?(type) || super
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
    p.trigger=0
    if completed
      p.condition.self_switch_valid=true
      p.condition.self_switch_ch="A"
      p.list=[RPG::EventCommand.new(355,0,['pbMessage("Boa luta! Até a próxima.")']),RPG::EventCommand.new(0,0,[])]
    else
      p.list=[RPG::EventCommand.new(355,0,['PaldeaRouteTrainerR13QA.fight(@event_id,get_character(0))']),RPG::EventCommand.new(0,0,[])]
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
    return reject(id,"geometry") unless map.data[x,y,0]==384 && map.data[sx,sy,0]==385 &&
      (1..2).all?{|l|map.data[x,y,l]==0 && map.data[sx,sy,l]==0} &&
      (tileset.passages[384]&15)==15 && (tileset.passages[385]&15)==0 &&
      tileset.terrain_tags[385]==0
    return reject(id,"collision") if map.events.key?(eid) ||
      map.events.values.any?{|e|[x,y]==[e.x,e.y] || [sx,sy]==[e.x,e.y]}
    ev=RPG::Event.new(x,y)
    ev.id=eid
    ev.name=name(row)
    ev.pages=[page(row,false),page(row,true)]
    map.events[eid]=ev
    Paldea02.note("L5_R13_BOUND map=#{id} event=#{eid} source=#{row[1]} pos=#{x},#{y} stance=#{sx},#{sy}")
    true
  end
  def self.reject(id,reason)
    Paldea02.note("L5_R13_BLOCKED map=#{id} reason=#{reason}")
    false
  end
  def self.fight(id,event)
    map=$game_map
    p=$game_player
    temp=$game_temp
    row=map && ROWS.fetch(map.map_id,[]).find{|r| r[0]==id}
    return false unless @ready && clone? && row && p && temp && event && $game_self_switches
    eid,source,title,type,_,x,y,sx,sy,_,roster=row
    return false unless id==eid && map.events[id].equal?(event) && event.name==name(row) &&
      event.x==x && event.y==y && p.x+DX.fetch(p.direction,0)==x && p.y+DY.fetch(p.direction,0)==y &&
      (p.x-x).abs+(p.y-y).abs==1 && map.data[p.x,p.y,0]==385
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
      setBattleRule("single")
      %w[canLose cannotRun noPartner].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      Paldea02.note("L5_R13_BATTLE source=#{source} type=#{type} name=#{title} party=#{roster.map{|r| r[0,4].join(":")}.join(",")}")
      outcome=PaldeaIntegrated.with_audio(AUDIO) do
        PaldeaAndroidGymDuel.play(record) { TrainerBattle.start_core(record) }
      end
      Paldea02.note("L5_R13_RESULT source=#{source} native=#{outcome.inspect}")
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
  def self.bind!
    return false unless clone? && defined?(PaldeaAndroidGymDuel) && defined?(PaldeaIntegrated)
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,pin|PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,32_000_000)}
    return false unless register_jan
    return false unless ROWS.values.flatten(1).all?{|r| GameData::TrainerType.exists?(r[3]) &&
      r[10].all?{|s,f,l,g,m| GameData::Species.exists?(s) && m.all?{|move|GameData::Move.exists?(move)}}}
    PaldeaAndroidGymDuel.singleton_class.prepend(ExactRoster) unless PaldeaAndroidGymDuel.singleton_class.ancestors.include?(ExactRoster)
    @ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_route_trainer_l5_r13,
      proc{|id,map,tileset|PaldeaRouteTrainerR13QA.install_event(id,map,tileset)})
    Paldea02.note("L5_R13_READY eight candidates")
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    Paldea02.fail_at("L5_R13_DISABLED",e)
    false
  end
end
PaldeaRouteTrainerR13QA.bind!

