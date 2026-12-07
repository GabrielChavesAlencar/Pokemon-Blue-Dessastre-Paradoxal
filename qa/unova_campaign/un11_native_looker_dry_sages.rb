# Isolated native adapter draft. No installed maps, trainer events, or shared PBS edits.
module BlueUnovaSageQuestQA
  A=BlueUnovaFirstDragonCaptureQA
  C=BlueUnovaPostgameReturnContract
  T=BlueUnovaPostgameTrialQA
  R=BlueUnovaPostgameReturnQA
  Q=BlueMapIDComposedQA
  KEY="unova_looker_six_sages_qa".freeze
  ROD=:SUPERROD
  ZINZOLIN_ALIAS=:UNOVA_QA_TM01_HONECLAWS
  SAGES={
    "GORM"=>[4018,:TM75,:SWORDSDANCE,[]],
    "RYOKU"=>[4046,:TM04,:CALMMIND,[]],
    "ZINZOLIN"=>[4015,ZINZOLIN_ALIAS,:HONECLAWS,[]],
    "BRONIUS"=>[4014,:TM69,:ROCKPOLISH,[]],
    "ROOD"=>[4063,:TM32,:DOUBLETEAM,%w[SURF]],
    "GIALLO"=>[4059,:TM08,:BULKUP,%w[SURF WATERFALL]]
  }.freeze

  def self.register_local_alias
    raise "stock TM01 is shared and must remain Focus Punch" unless GameData::Item.get(:TM01).move==:FOCUSPUNCH
    raise "cannot replace an existing local machine" if GameData::Item.exists?(ZINZOLIN_ALIAS)
    donor=GameData::Item.get(:TM04)
    GameData::Item.register({id:ZINZOLIN_ALIAS,name:"TM01 Unova (Afiar Garras)",
      name_plural:"TM01 Unova (Afiar Garras)",pocket:donor.pocket,price:0,
      field_use:donor.field_use,battle_use:0,move: :HONECLAWS})
    raise "local reward changed stock TM01" unless GameData::Item.get(:TM01).move==:FOCUSPUNCH
    SAGES.each_value do |_mid,id,move,_caps|
      raise "Sage reward teaches a different move" unless GameData::Item.get(id).move==move
    end
  end

  def self.context
    combo=T.source_context
    return nil unless combo
    state,first,adventure=combo
    second=state[C::CLAIM]
    seal=state[C::SEALED]
    return nil unless second && seal && C::LEGENDS.sort==[first["species"],second["species"]].sort &&
      seal["first_id"]==first["personal_id"] && seal["champion"]=="ALDER" &&
      seal["adventure"]==adventure && second["adventure"]==adventure &&
      second["anchor"]==C::ANCHOR && second["personal_id"]!=first["personal_id"] &&
      R.owned_once?(first) && R.owned_once?(second)
    [state,adventure,seal.fetch("attempt")]
  end

  def self.at?(pos)
    !$DEBUG && $game_player && $game_player.direction==8 && Q.position==pos
  end

  def self.bound(state,adventure,attempt)
    entry=state[KEY]
    return nil unless entry.is_a?(Hash) && entry["adventure"]==adventure && entry["alder_attempt"]==attempt
    receipts=entry["receipts"]
    return nil unless receipts.is_a?(Hash) && (receipts.keys-SAGES.keys).empty?
    return nil unless receipts.all? { |name,receipt|
      expected=SAGES.fetch(name)
      receipt.is_a?(Hash) && receipt["map"]==expected[0] && receipt["item"]==expected[1].to_s
    }
    entry
  end

  def self.one_reward(item)
    before=$bag.quantity(item)
    return false unless $bag.add_all(item,1)
    raise "native Sage item quantity was not increased once" unless $bag.quantity(item)==before+1
    true
  end

  def self.begin_quest(looker_position)
    combo=context
    return false unless combo && looker_position[0]==4002 && at?(looker_position)
    state,adventure,attempt=combo
    return false if state.key?(KEY)
    return false unless $bag.quantity(ROD)>0 || one_reward(ROD)
    state[KEY]={"adventure"=>adventure.dup,"alder_attempt"=>attempt.dup,"receipts"=>{},"closed"=>false}
    true
  end

  def self.speak_to_sage(name,verified_landing,native_navigation)
    spec=SAGES[name]
    return false unless spec && verified_landing[0]==spec[0] && at?(verified_landing)
    combo=context
    return false unless combo
    state,adventure,attempt=combo
    entry=bound(state,adventure,attempt)
    return false unless entry && !entry["closed"] && !entry["receipts"].key?(name)
    return false unless spec[3].all? { |move| native_navigation.call(state,adventure,spec[0],move)==true }
    return false unless one_reward(spec[1])
    entry["receipts"][name]={"map"=>spec[0],"item"=>spec[1].to_s}
    true
  end

  def self.finish(looker_position)
    combo=context
    return false unless combo && looker_position[0]==4002 && at?(looker_position)
    state,adventure,attempt=combo
    entry=bound(state,adventure,attempt)
    return false unless entry && !entry["closed"] && entry.fetch("receipts").keys.sort==SAGES.keys.sort
    entry["closed"]=true
    true
  end
end

module BlueUnovaDrySagesProof
  Q=BlueMapIDComposedQA
  S=BlueUnovaSageQuestQA
  ORDER=%w[BRONIUS GORM ZINZOLIN RYOKU].freeze
  def self.signature(event)
    [event.id,event.name,event.x,event.y,event.trigger]
  end

  def self.transition(scene,mid,point)
    $game_temp.player_new_map_id=mid
    $game_temp.player_new_x,$game_temp.player_new_y=point
    $game_temp.player_new_direction=8
    $game_temp.player_transferring=true
    scene.transfer_player
    Q.require!(Q.position==[mid,*point],"wrong native QA scenario landing")
  end

  def self.actor(point,name)
    mid,x,y=point
    originals=$game_map.events.transform_values { |e| signature(e) }
    event=RPG::Event.new(x,y-1)
    event.id=($game_map.events.keys.max || 0)+1
    event.name="UN11 QA "+name
    page=event.pages.first
    page.graphic.character_name=(name=="LOOKER" ? "BlueUnovaLookerQAKanto" : "BlueUnovaSageQAKanto")
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,["BlueUnovaDrySagesProof.dispatch"]),RPG::EventCommand.new(0,0,[])]
    $game_map.events[event.id]=Game_Event.new(mid,event,$game_map)
    Q.require!(originals.all? { |id,record| signature($game_map.events.fetch(id))==record },
      "an original pilot or area event was changed")
    @actor=event.id
    @point=point
    @target=name
  end

  def self.dispatch
    Q.require!(Q.position==@point,"actor contacted far from the source-proved position")
    @receipt=if @target=="LOOKER"
      state=$PokemonGlobal.blue_regions
      state.key?(S::KEY) ? S.finish(@point) : S.begin_quest(@point)
    else
      S.speak_to_sage(@target,@point,->(*) { false })
    end
  end

  def self.interact
    @receipt=nil
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    Q.require!($game_map.events.fetch(@actor).starting,"the neutral original event interpreter missed the quest actor")
    it=Q.start_interpreter(@actor)
    cap=System.uptime+8
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<cap,"Sage interaction unexpectedly moved or stalled")
      Graphics.update if it.running?
    end
    @receipt
  end

  def self.run(scene,state,profile)
    File.binwrite($blue_finale_stage,"UN11 native Looker briefing and dry sages")
    S.register_local_alias
    original=Marshal.dump([state.fetch("field_events"),state.fetch(BlueUnovaPostgameReturnContract::SEALED),
      state.fetch(BlueUnovaPostgameReturnContract::CLAIM)])
    coords=load_data("Data/blue-unova-sage-native-coordinates.dat")
    welcome=[4002,*coords.fetch(4002)]
    pre=S::SAGES.fetch("GORM")
    prepoint=[pre[0],*coords.fetch(pre[0])]
    transition(scene,pre[0],prepoint.drop(1))
    actor(prepoint,"GORM")
    Q.require!(interact==false && !state.key?(S::KEY),"Sage worked before native Looker")
    transition(scene,4002,welcome.drop(1))
    actor(welcome,"LOOKER")
    prior=$bag.quantity(S::ROD)
    Q.require!(interact==true && interact==false &&
      $bag.quantity(S::ROD)==[1,prior].max,"Looker failed to brief or issue one stock Super Rod")
    receipts=state.fetch(S::KEY).fetch("receipts")
    ORDER.each do |name|
      File.binwrite($blue_finale_stage,"UN11 dry Sage "+name)
      mid,item,_move,_caps=S::SAGES.fetch(name)
      pt=[mid,*coords.fetch(mid)]
      transition(scene,mid,pt.drop(1))
      actor(pt,name)
      old=$bag.quantity(item)
      Q.require!(interact==true && receipts.key?(name) && interact==false && $bag.quantity(item)==old+1,
        "missing or repeated native reward: #{name}")
    end
    transition(scene,4002,welcome.drop(1))
    actor(welcome,"LOOKER")
    Q.require!(interact==false && !state.fetch(S::KEY).fetch("closed") && receipts.keys==ORDER &&
      Marshal.dump([state.fetch("field_events"),state.fetch(BlueUnovaPostgameReturnContract::SEALED),
      state.fetch(BlueUnovaPostgameReturnContract::CLAIM)])==original && GameData::Item.get(:TM01).move==:FOCUSPUNCH,
      "Looker finished early or changed unrelated state")
    slot=File.realpath(File.join(profile,"saves"))
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.basename(file)=="File A.rxdata" &&
      File.file?(file) && !File.symlink?(file) && Game.save("File A",safe:true),"Sage archive is not the disposable File A")
    File.binwrite(File.join(profile,"dry-sages.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1|4|4|0|1")
  end

  def self.cold(profile)
    slot=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    S.register_local_alias
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file),
      "cold Sage replay opened an unexpected save")
    stored=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(stored),"wrong native format for dry Sage save")
    SaveData.mark_values_as_unloaded
    Game.load(stored)
    state,adventure,trial=S.context
    book=S.bound(state,adventure,trial)
    Q.require!(book && !book.fetch("closed") && book.fetch("receipts").keys==ORDER &&
      $bag.quantity(S::ROD)==1 && ORDER.all? { |n| $bag.quantity(S::SAGES.fetch(n)[1])==1 } &&
      Q.position.first==4002,"Sage, item, flight or legendary state did not persist across restart")
    File.binwrite(File.join(profile,"dry-sages-reload.txt"),adventure+"\n1|4|4|0|1")
  end
end

module BlueUnovaDrySagesRunHook
  def run(scene,state,first,captured,profile,transfers)
    super
    BlueUnovaDrySagesProof.run(scene,state,profile)
  end
  def cold(profile)
    BlueUnovaDrySagesProof.cold(profile)
  end
end
BlueUnovaPostgameReturnProof.singleton_class.prepend(BlueUnovaDrySagesRunHook)
