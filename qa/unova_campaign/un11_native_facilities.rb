module BlueUnovaNativeFacilitiesQA
  Q=BlueMapIDComposedQA
  A=BlueUnovaFirstDragonCaptureQA
  T=BlueUnovaPostgameTrialQA
  R=BlueUnovaPostgameReturnQA
  C=BlueUnovaPostgameReturnContract
  F=BlueUnovaFirstDragonReceiptQA
  B=BlueUnovaFacilitiesContract
  SHIP_IN={"source"=>4010,"event"=>1,"threshold"=>[31,32],"destination"=>4064,"arrival"=>[20,22]}.freeze
  SHIP_OUT={"source"=>4064,"event"=>1,"threshold"=>[20,23],"destination"=>4010,"arrival"=>[31,31]}.freeze
  TRAIN_IN={"source"=>4038,"event"=>1,"threshold"=>[35,25],"destination"=>4009,"arrival"=>[18,25]}.freeze
  TRAIN_OUT={"source"=>4009,"event"=>1,"threshold"=>[18,26],"destination"=>4038,"arrival"=>[34,25]}.freeze
  GUESTS=[[17,6],[20,6],[23,6]].freeze
  SUBWAY=[[9,16],[12,16],[15,16],[18,16],[21,16],[24,16],[27,16]].freeze
  OPPONENTS=%i[PATRAT PIDOVE LILLIPUP BLITZLE WOOBAT SEWADDLE VENIPEDE TYMPOLE PETILIL].freeze
  FACILITY_TYPE=:UNOVA_QA_KANTO_FACILITY

  def self.book
    data=T.source_context
    return nil unless data
    state,first,adventure=data
    seal=state[C::SEALED]
    other=state[C::CLAIM]
    return nil unless seal && other && seal["adventure"]==adventure && other["adventure"]==adventure &&
      seal["first_id"]==first["personal_id"] && seal["champion"]=="ALDER" && R.owned_once?(first) && R.owned_once?(other)
    B.book(state,adventure,true)
  end

  def self.board
    row=book
    return false unless row && Q.position==[4010,31,32] && $player.money>=B::BOARDING_FEE
    if B.board(row,@ship_ticket,"qa-tuesday","SPRING",@minutes,2,B::BOARDING_FEE,4010,System.uptime)
      $player.money-=B::BOARDING_FEE
      return true
    end
    false
  end

  def self.station
    row=book
    return false unless row && Q.position==[4038,35,25]
    picks=$player.party
    return false unless picks.size==3 && picks.all? { |pm| pm.level==50 }
    B.start_subway(row,@train_ticket,picks.map(&:personalID),4038)
  end

  def self.leave_ship
    row=book
    row && Q.position==[4064,20,23] && !row["active"]
  end
  def self.leave_train
    row=book
    row && Q.position==[4009,18,26] && !row["active"]
  end

  def self.battling?
    @battling==true
  end

  def self.native_battle(t)
    @battling=true
    $blue_dragon_action=:trainer
    File.binwrite($blue_finale_stage,"UN11 facility battle #{t.name}")
    $blue_finale_active_trainer=[t.name,t.party.first.species,$player.party.first.species]
    @trace<<[t.name,result=yield]
    result
  ensure
    $blue_finale_active_trainer=nil
    @battling=false
  end

  def self.challenge(name,spot)
    row=book
    return false unless row && row["active"] && !$DEBUG && $game_player.direction==8 &&
      Q.position.drop(1)==spot
    stage=row["active"]
    ship=stage["kind"]==B::SHIP
    loc=ship ? 4064 : 4009
    return false unless Q.position.first==loc && !stage.fetch("wins").include?(name)
    index=name.split("_").last.to_i
    roster=Array.new(ship ? 2 : 3) do |j|
      Pokemon.new(OPPONENTS[(index+j*2)%OPPONENTS.size],ship ? 40 : 50).tap do |mon|
        mon.moves.replace([Pokemon::Move.new(:TACKLE),Pokemon::Move.new(:QUICKATTACK)])
      end
    end
    coach=NPCTrainer.new(name,FACILITY_TYPE)
    coach.party.replace(roster)
    setBattleRule("single","canlose","nomoney")
    decision=TrainerBattle.start_core(coach)
    result=B.outcome(row,stage.fetch("ticket"),loc,name,decision,System.uptime)
    return false unless result && decision==1
    if !row["active"]
      if ship
        item=stage.fetch("award_intent").to_sym
        Q.require!($bag.add_all(item,1),"native Royal prize could not be stored")
      else
        $player.battle_points+=3
      end
    end
    true
  end

  def self.move_scene(scene,mid,pos)
    $game_temp.player_new_map_id=mid
    $game_temp.player_new_x,$game_temp.player_new_y=pos
    $game_temp.player_new_direction=8
    $game_temp.player_transferring=true
    scene.transfer_player
    Q.require!(Q.position==[mid,*pos],"wrong city fixture landing")
  end
  def self.tap(event,spot)
    Q.path_to(spot).each { |d| Q.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    Q.require!($game_map.events.fetch(event).starting,"facility actor not reachable at #{spot.inspect}")
    it=Q.start_interpreter(event)
    expiry=System.uptime+140
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<expiry,"facility battle moved or stalled")
      Graphics.update if it.running?
    end
  end
  def self.unavailable(edge,direction)
    Q.start_door(edge)
    it=Q.start_interpreter(edge.fetch("event"))
    expiry=System.uptime+8
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<expiry,"facility admitted invalid entry")
      Graphics.update if it.running?
    end
    Q.require!(Q.position==[edge.fetch("source"),*edge.fetch("threshold")],"invalid boarding changed map")
    Q.step(direction)
  end
  def self.scratch_mon(id,level)
    mon=Pokemon.new(id,level)
    mon.moves.replace(%i[AURASPHERE SHADOWBALL ICEBEAM DAZZLINGGLEAM].map { |m| Pokemon::Move.new(m) })
    GameData::Stat.each_main { |stat| mon.iv[stat.id]=31 }
    mon.ev[:SPECIAL_ATTACK]=252
    mon.ev[:SPEED]=252
    mon.ev[:HP]=4
    mon.calc_stats
    mon.heal
    mon.item=:EXPERTBELT
    mon
  end
  def self.run(scene,state,profile)
    row=book
    Q.require!(row && row["ship"].empty? && row["line"].empty?,"unexpected activities on native startup")
    @trace=[]
    GameData::TrainerType.register({id:FACILITY_TYPE,real_name:"Unova facility",gender:0,base_money:0,skill_level:16})
    cash=$player.money
    $player.money=5000 if cash<1001
    cash=$player.money
    bp=$player.battle_points
    gift=$bag.quantity(:BERRYJUICE)
    saved=Marshal.dump([state[C::SEALED],state[C::CLAIM]])
    @ship_ticket=A.adventure+":royal"
    @train_ticket=A.adventure+":normal-single"
    original=$player.party.dup
    $player.party.unshift(scratch_mon(:MEWTWO,100))
    File.binwrite($blue_finale_stage,"UN11 evening cruise")
    move_scene(scene,4010,[31,30])
    @minutes=12*60
    unavailable(SHIP_IN,8)
    Q.require!($player.money==cash,"invalid boarding charged in-game money")
    @minutes=17*60
    result=[Q.cross(scene,SHIP_IN)]
    Q.require!($player.money==cash-1000,"one Royal fare was not debited in the disposable profile")
    GUESTS.each_with_index do |spot,i|
      tap(10+i,spot)
      Q.require!(@trace.last==["UN11_FACILITY_SHIP_#{i+1}",1],"Royal native result not a win")
      if i==0
        tap(10+i,spot)
        Q.require!(@trace.size==1 && $bag.quantity(:BERRYJUICE)==gift,"Royal repeat duplicated a battle or paid early")
      end
    end
    result<<Q.cross(scene,SHIP_OUT)
    unavailable(SHIP_IN,8)
    Q.require!(row.fetch("ship").size==1 && $bag.quantity(:BERRYJUICE)==gift+1 &&
      $player.money==cash-1000,"Royal reward or cost duplicated")
    $player.party.replace(original)
    storage=[]
    cap=state[C::CLAIM].fetch("personal_id")
    first=A.record(state).fetch("receipt").fetch("personal_id")
    $player.party.dup.each do |pm|
      storage<<[pm,F.hold_in_box(pm)] if [cap,first].include?(pm.personalID)
    end
    rest=$player.party.dup
    $player.party.replace([scratch_mon(:MEWTWO,50),scratch_mon(:ARCEUS,50),scratch_mon(:RAYQUAZA,50)])
    File.binwrite($blue_finale_stage,"UN11 seven Subway battles")
    move_scene(scene,4038,[33,25])
    result<<Q.cross(scene,TRAIN_IN)
    SUBWAY.each_with_index do |spot,i|
      $player.party.each(&:heal)
      tap(10+i,spot)
      Q.require!(@trace.last==["UN11_FACILITY_TRAIN_#{i+1}",1],"Subway battle did not return a native win")
      if i==0
        tap(10+i,spot)
        Q.require!(@trace.size==4 && $player.battle_points==bp,"Subway did not prevent early or repeated results")
      end
    end
    result<<Q.cross(scene,TRAIN_OUT)
    $player.party.replace(rest)
    storage.each { |pm,slot| F.restore_to_party(pm,slot) }
    Q.require!(result.length==4 && result.all? { |part| part.fetch("steps")>0 } &&
      @trace.length==10 && row.fetch("line").size==1 && !row["active"] &&
      $player.battle_points==bp+3 && Marshal.dump([state[C::SEALED],state[C::CLAIM]])==saved &&
      Q.position==[4038,34,25],"native facilities did not preserve the story and issue unique rewards")
    file=SaveData.get_full_path("File A")
    slot=File.realpath(File.join(profile,"saves"))
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file) &&
      Game.save("File A",safe:true),"unsafe code attempted to write a facilities save")
    File.binwrite(File.join(profile,"facilities.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3|7|4|1000|1|3")
  end

  def self.cold(profile)
    slot=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    source=Module.new
    source.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,source)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file),"unsafe facilities reload")
    save=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(save),"invalid native facilities slot")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    row=book
    Q.require!(row && row.fetch("ship")["qa-tuesday"].fetch("wins").size==3 &&
      row.fetch("line").first.fetch("wins").size==7 && !row["active"] &&
      $bag.quantity(:BERRYJUICE)>=1 && $player.battle_points>=3 && Q.position==[4038,34,25],
      "cold state missing service results, rewards or original native postgame")
    File.binwrite(File.join(profile,"facilities-reload.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3|7|4|1000|1|3")
  end
end

module BlueUnovaNativeFacilitiesHook
  def run(scene,state,first,captured,profile,transfers)
    super
    BlueUnovaNativeFacilitiesQA.run(scene,state,profile)
  end
  def cold(profile); BlueUnovaNativeFacilitiesQA.cold(profile); end
end
BlueUnovaPostgameReturnProof.singleton_class.prepend(BlueUnovaNativeFacilitiesHook)
