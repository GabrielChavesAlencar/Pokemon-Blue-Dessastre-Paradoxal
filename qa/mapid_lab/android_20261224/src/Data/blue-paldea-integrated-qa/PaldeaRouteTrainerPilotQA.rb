# frozen_string_literal: true
# L5-R12: three optional route trainer pilots for the disposable Paldea map.
module PaldeaRouteTrainerPilotQA
  AUDIO=["Blue_Paldea_SV2024_1_39.ogg","Blue_Paldea_SV2024_1_40.ogg"].freeze
  PINS={
    "Audio/BGM/Blue_Paldea_SV2024_1_39.ogg"=>"0dc8b74a595657bcc3e6cbd4ba8bcbdff2aa34717edfeb864221ab8aa1cbd106",
    "Audio/BGM/Blue_Paldea_SV2024_1_40.ogg"=>"c96a1bdcaac4c8e54a6325ce0914eb84c8f0a6d0d94d671554e71726c248cc3d",
    "Graphics/Characters/NPC_SV_Waitress.png"=>"7bbe1e0c5950ac89dd3e0d6feba4c0a6699553302c285f5ae616990c0561c39c",
    "Graphics/Trainers/PALDEAN_SV_WAITRESS.png"=>"42c364b47db5185fd075844dd91a84cb94cff68403d592520a53f12a5e288b5c",
    "Graphics/Characters/NPC_SV_Artist.png"=>"ecbc0c9e57c9b56b629b9c75a2e36757e463b32aba7b439622a76a674996a030",
    "Graphics/Trainers/PALDEAN_SV_ARTIST.png"=>"754f58adb017fbab7e944fcd43c6d450ebea50461a55e5e0011d77ed7843277e",
    "Graphics/Characters/BluePaldeaAuthor_MedaliWaiter.png"=>"a309e143a1d990ebba84b935e555f727fbc23f645f857fd20797a073bdf37088",
    "Graphics/Trainers/PALDEA_QA_ROUTE_JAN.png"=>"e72838cb32f24809c601626a1da38cdeed01592fe9270ec8d4fb0f6e310262b3"
  }.freeze
  ROWS={
    8013=>[201,217949,"Alba",:PALDEAN_SV_WAITRESS,"NPC_SV_Waitress",32,33,32,32,8,:PICHU,0,9,%i[TAILWHIP THUNDERSHOCK PLAYNICE SWEETKISS].freeze].freeze,
    8014=>[202,218741,"Laura",:PALDEAN_SV_ARTIST,"NPC_SV_Artist",43,13,42,13,4,:VIVILLON,5,12,%i[STUNSPORE SLEEPPOWDER STRUGGLEBUG LIGHTSCREEN].freeze].freeze,
    8036=>[203,220258,"Jan",:PALDEA_QA_ROUTE_JAN,"BluePaldeaAuthor_MedaliWaiter",30,55,30,54,8,:RAICHU,0,53,%i[TAILWHIP DOUBLETEAM LIGHTSCREEN THUNDERBOLT].freeze].freeze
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
      if scope && PaldeaRouteTrainerPilotQA.guard?(scope[:trainer].trainer_type)
        return PaldeaIntegrated.audio(PaldeaRouteTrainerPilotQA::AUDIO[win ? 1 : 0],win)
      end
      super
    end
    def owner?(type)
      PaldeaRouteTrainerPilotQA.guard?(type) || super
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
      p.list=[RPG::EventCommand.new(355,0,['PaldeaRouteTrainerPilotQA.fight(@event_id,get_character(0))']),RPG::EventCommand.new(0,0,[])]
    end
    p
  end
  def self.install_event(id,map,tileset)
    row=ROWS[id]
    return false unless row && @ready && clone? && PaldeaIntegrated.approved?(id)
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
    Paldea02.note("L5_PILOT_BOUND map=#{id} event=#{eid} source=#{row[1]} pos=#{x},#{y} stance=#{sx},#{sy}")
    true
  end
  def self.reject(id,reason)
    Paldea02.note("L5_PILOT_BLOCKED map=#{id} reason=#{reason}")
    false
  end
  def self.fight(id,event)
    map=$game_map
    p=$game_player
    temp=$game_temp
    row=map && ROWS[map.map_id]
    return false unless @ready && clone? && row && p && temp && event && $game_self_switches
    eid,source,title,type,_,x,y,sx,sy,_,species,form,level,moves=row
    return false unless id==eid && map.events[id].equal?(event) && event.name==name(row) &&
      event.x==x && event.y==y && p.x+DX.fetch(p.direction,0)==x && p.y+DY.fetch(p.direction,0)==y &&
      (p.x-x).abs+(p.y-y).abs==1 && map.data[p.x,p.y,0]==385
    key=[map.map_id,id,"A"]
    return false if $game_self_switches[key] || Thread.current[KEY] || temp.in_battle ||
      temp.player_transferring || !temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
    record=GameData::Trainer.new({id:[type,title,0],trainer_type:type,real_name:title,version:0,
      items:[],pokemon:[{species:species,form:form,level:level,gender:0,moves:moves.dup,no_tera:true}]}).to_trainer
    foe=record.party.first
    return reject(map.map_id,"roster") unless record.party.length==1 && foe &&
      [foe.species,foe.form,foe.level,foe.gender,foe.moves.map(&:id)]==[species,form,level,0,moves]
    begin
      Thread.current[KEY]=[map,temp,type]
      setBattleRule("single")
      %w[canLose cannotRun noPartner].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      Paldea02.note("L5_PILOT_BATTLE source=#{source} type=#{type} name=#{title} foe=#{species} form=#{form} level=#{level}")
      outcome=PaldeaIntegrated.with_audio(AUDIO) do
        PaldeaAndroidGymDuel.play(record) { TrainerBattle.start_core(record) }
      end
      Paldea02.note("L5_PILOT_RESULT source=#{source} native=#{outcome.inspect}")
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
    return false unless ROWS.values.all?{|r|GameData::TrainerType.exists?(r[3]) &&
      GameData::Species.exists?(r[10]) && r[13].all?{|m|GameData::Move.exists?(m)}}
    PaldeaAndroidGymDuel.singleton_class.prepend(ExactRoster) unless PaldeaAndroidGymDuel.singleton_class.ancestors.include?(ExactRoster)
    @ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_route_trainer_l5_r12,
      proc{|id,map,tileset|PaldeaRouteTrainerPilotQA.install_event(id,map,tileset)})
    Paldea02.note("L5_PILOT_READY three candidates")
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    Paldea02.fail_at("L5_PILOT_DISABLED",e)
    false
  end
end
PaldeaRouteTrainerPilotQA.bind!

