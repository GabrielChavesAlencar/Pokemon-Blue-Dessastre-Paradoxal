module BlueUnovaCoastFieldQA
  Q=BlueMapIDComposedQA
  ITEMS={:SURF=>:HM03,:WATERFALL=>:HM05}.freeze
  class << self
    def step_route(target)
      Q.path_to(target).each { |direction| Q.step(direction) }
      Q.require!(Q.position.drop(1)==target,"failed coastal ground approach")
    end

    def guard(move,mon,show=false)
      state=$PokemonGlobal.blue_regions
      item=ITEMS.fetch(move)
      return false unless state && state["current"]=="UNOVA" &&
        GameData::Item.get(item).move==move && $player.party.include?(mon) && !mon.fainted? &&
        mon.moves.any? { |known| known.id==move } &&
        BlueRegions.field_access(state,"UNOVA",move.to_s,$bag.has?(item))==:allowed
      HiddenMoveHandlers.triggerCanUseMove(move,mon,show)
    end

    def tap(move,mon)
      Q.require!(guard(move,mon),"native and regional checks both must allow #{move}")
      Q.require!(HiddenMoveHandlers.triggerUseMove(move,mon),"engine refused #{move}")
    end

    def tick(scene)
      Graphics.update
      Input.update
      scene.update
    end

    def complete_jump(scene)
      deadline=System.uptime+8
      while $game_player.jumping? || $game_player.moving?
        Q.require!(System.uptime<deadline,"native coastal jump did not settle")
        tick(scene)
      end
    end

    def cross(scene,mon,end_x)
      $game_player.turn_right
      Q.require!($game_player.pbFacingTerrainTag.can_surf_freely,"shore is not facing actual water")
      tap(:SURF,mon)
      complete_jump(scene)
      Q.require!($PokemonGlobal.surfing,"native Surf did not set the vehicle")
      count=end_x-$game_player.x
      Q.require!(count>0,"native board skipped the water segment")
      count.times { Q.step(6) }
      complete_jump(scene)
      Q.require!($game_player.x==end_x && !$PokemonGlobal.surfing &&
        !$game_player.pbTerrainTag.can_surf,"did not finish native landing on dry shore")
    end

    def climb(scene,mon,state)
      step_route([22,19])
      $game_player.turn_up
      Q.require!($game_player.pbFacingTerrainTag.waterfall && !guard(:WATERFALL,mon),
        "regional hold did not block Waterfall")
      state.fetch("field_events").fetch("UNOVA")<<"WATERFALL_LOCAL"
      Q.require!(!guard(:WATERFALL,mon) && $bag.add_all(:HM05,1),"Waterfall gained access without its own HM")
      tap(:WATERFALL,mon)
      ceiling=System.uptime+16
      while $PokemonGlobal.ascending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<ceiling,"native ascent stalled")
        tick(scene)
      end
      Q.require!(Q.position==[4059,22,13] && !$game_player.through && $stats.waterfall_count==1,
        "native ascent did not finish beyond the crest")
      # A stock downward waterfall entrance is approached from the upper pool on Surf.
      $game_player.turn_right
      tap(:SURF,mon)
      complete_jump(scene)
      Q.require!(Q.position==[4059,23,13] && $PokemonGlobal.surfing,"native upper pool boarding did not settle")
      $game_player.turn_down
      Q.require!($game_player.pbFacingTerrainTag.waterfall_crest,"descending lane has no stock crest")
      $game_player.move_generic(2,true)
      ceiling=System.uptime+16
      while $PokemonGlobal.descending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<ceiling,"native descent stalled")
        tick(scene)
      end
      Q.require!(Q.position==[4059,23,19] && !$game_player.through && !$PokemonGlobal.surfing,
        "native descent at #{Q.position.inspect}; through=#{$game_player.through}, Surf=#{$PokemonGlobal.surfing}")
    end

    def prove(profile)
      slot=File.realpath(File.join(profile,"saves"))
      Q.require!(Dir.empty?(slot),"not a fresh disposable field profile")
      SaveData.send(:remove_const,:SAVE_DIR)
      SaveData.const_set(:SAVE_DIR,slot.freeze)
      reg=Module.new
      reg.const_set(:REGISTRY,load_data("Data/blue-unova-alder-neutral-annex-registry.dat"))
      Object.const_set(:BlueRegionData,reg)
      load File.expand_path("Data/blue-unova-alder-neutral-annex-regions.rb",Dir.pwd)
      Game.initialize
      Game.set_up_system
      infos=load_data("Data/MapInfos.rxdata")
      Q.require!(infos.size==209 && [4059,4063].all? { |id| infos.key?(id) } && !infos.key?(4002),
        "wrong isolated coast map index")
      mode=ENV.fetch("BLUE_UNOVA_COAST_FIELD_MODE")
      r14=mode=="R14"
      mid=r14 ? 4059 : 4063
      $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[mid,7,26]
      Game.start_new
      $game_system.encounter_disabled=true
      state=BlueRegions.new_state("UNOVA")
      $PokemonGlobal.blue_regions=state
      state.fetch("field_events")["UNOVA"]=[]
      mon=Pokemon.new(:GOLDUCK,60)
      mon.moves.replace(%i[SURF WATERFALL].map { |id| Pokemon::Move.new(id) })
      $player.party.replace([mon])
      $player.badges.replace(Array.new(16,true))
      scene=Scene_Map.new
      $scene=scene
      scene.createSpritesets
      Graphics.transition(0)
      step_route([15,22])
      $game_player.turn_right
      Q.require!(!guard(:SURF,mon),"Surf available before the regional event")
      state.fetch("field_events").fetch("UNOVA")<<"SURF_LOCAL"
      Q.require!(!guard(:SURF,mon) && $bag.add_all(:HM03,1),"Surf available before the HM is owned")
      cross(scene,mon,r14 ? 21 : 30)
      if r14
        climb(scene,mon,state)
        step_route([24,22])
        cross(scene,mon,30)
      else
        # Return to west directly, then obtain the same physical east shore again.
        # For only two Surf starts, destination 30 is reached by keeping the party on the west
        # approach first, going east once and returning west once in the native engine.
        $game_player.turn_left
        tap(:SURF,mon)
        complete_jump(scene)
        ($game_player.x-15).times { Q.step(4) }
        complete_jump(scene)
        Q.require!(Q.position==[4063,15,22] && !$PokemonGlobal.surfing,"Route 18 return did not land on the west shore")
      end
      Q.require!($stats.surf_count==(r14 ? 3 : 2) && $game_map.events.empty? && Dir.empty?(slot),
        "field movement changed unrelated map or save data")
      File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n#{mode}|#{r14 ? 3 : 2}|#{r14 ? 1 : 0}|#{r14 ? 4 : 2}|1")
    ensure
      scene.dispose if scene
    end
  end
end

module BlueUnovaOptionalWildQA
  Q=BlueMapIDComposedQA
  A=BlueUnovaFirstDragonCaptureQA
  C=BlueUnovaPostgameReturnContract
  F=BlueUnovaFirstDragonReceiptQA
  R=BlueUnovaPostgameReturnQA
  T=BlueUnovaPostgameTrialQA
  L=BlueUnovaLateLedger
  H=BlueUnovaCoastFieldQA
  SITES={"COBALION"=>4031,"TERRAKION"=>4074,"VIRIZION"=>4044,"KYUREM"=>4023,
    "THUNDURUS"=>4052,"LANDORUS"=>4007,"VOLCARONA"=>4046}.freeze
  VOLC="unova_native_volcarona_reward_qa".freeze
  LEVELS={"COBALION"=>42,"TERRAKION"=>42,"VIRIZION"=>42,"KYUREM"=>75,
    "THUNDURUS"=>40,"LANDORUS"=>70,"VOLCARONA"=>70}.freeze

  def self.book
    bundle=T.source_context
    return nil unless bundle
    state,first,id=bundle
    seal=state[C::SEALED]
    second=state[C::CLAIM]
    return nil unless seal && second && seal["champion"]=="ALDER" &&
      seal["first_id"]==first["personal_id"] && seal["adventure"]==id && second["adventure"]==id &&
      second["anchor"]==C::ANCHOR && second["species"]!=first["species"] &&
      R.owned_once?(first) && R.owned_once?(second)
    L.open(state,id,seal.fetch("attempt"),true)
  end

  def self.walk(scene,mid,point)
    $game_temp.player_new_map_id=mid
    $game_temp.player_new_x,$game_temp.player_new_y=point
    $game_temp.player_new_direction=8
    $game_temp.player_transferring=true
    scene.transfer_player
    Q.require!(Q.position==[mid,*point],"wrong optional QA scenario landing")
  end

  def self.actor(name,point)
    @name,@point=name,point
    e=$game_map.events.values.find { |e| e.name=="UN11 QA encounter "+name && [e.x,e.y]==[point[1],point[2]-1] }
    if e
      @eid=e.id
      return
    end
    event=RPG::Event.new(point[1],point[2]-1)
    event.id=($game_map.events.keys.max || 0)+1
    event.name="UN11 QA encounter "+name
    page=event.pages.first
    page.graphic.character_name="BlueUnovaOptionalEncounterQAKanto"
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,["BlueUnovaOptionalWildQA.dispatch"]),RPG::EventCommand.new(0,0,[])]
    $game_map.events[event.id]=Game_Event.new(point[0],event,$game_map)
    @eid=event.id
  end

  def self.dispatch
    @last=false
    return if @busy || !$game_player || $game_player.direction!=8 || Q.position!=@point || !$player ||
      $player.able_pokemon_count==0 || ($player.party_full? && $PokemonStorage.full?)
    row=book
    return unless row
    move=@moves.fetch([row.fetch("adventure"),@point[0]],[])
    party=$player.party.map { |pm| pm.species.to_s }
    state=$PokemonGlobal.blue_regions
    if @name=="VOLCARONA"
      return if state.key?(VOLC) || @point[0]!=SITES.fetch("VOLCARONA")
    else
      return unless L.choose_legend(row,@name,@point[0],move,party)==@name
    end
    chosen=Pokemon.new(@name.to_sym,LEVELS.fetch(@name))
    before=A.owned
    id=chosen.personalID
    return if before.any? { |pm| pm.personalID==id }
    @busy=true
    begin
      setBattleRule("single","canlose","outcomeVar",0)
      result=WildBattle.start_core(chosen)
      same=A.owned.select { |pm| pm.personalID==id && pm.species==chosen.species }
      return unless result==4 && Q.position==@point && same.size==1 && same.first.equal?(chosen) &&
        !before.include?(chosen) && book.equal?(row)
      data={"adventure"=>row.fetch("adventure"),"species"=>@name,"map"=>@point[0],"personal_id"=>id,"outcome"=>4}
      if @name=="VOLCARONA"
        return unless L.visit(row,"VOLCARONA",@point[0],move)
        state[VOLC]=data
        @last=true
      else
        @last=L.record_receipt(row,@name,@point[0],move,party,data)
      end
    ensure
      @busy=false
    end
  end

  def self.trigger
    @last=nil
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    Q.require!($game_map.events.fetch(@eid).starting,"unreachable optional encounter anchor")
    it=Q.start_interpreter(@eid)
    limit=System.uptime+150
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<limit,"optional wild event moved or stalled")
      Graphics.update if it.running?
    end
    @last
  end

  def self.from_box(name)
    old=A.owned.find { |pm| pm.species.to_s==name }
    Q.require!(old,"optional party prerequisite is not actually owned")
    return if $player.party.include?(old)
    $PokemonStorage.maxBoxes.times do |box|
      $PokemonStorage.maxPokemon(box).times do |slot|
        next unless $PokemonStorage[box,slot].equal?(old)
        $PokemonStorage[box,slot]=nil
        $player.party<<old
        return
      end
    end
    raise "native Box slot changed"
  end

  def self.water(scene,mid,mon)
    depart=mid==4031 ? 16 : 19
    land=mid==4031 ? 23 : 26
    H.step_route([depart,22])
    count=$stats.surf_count
    $blue_optional_hm_text=true
    begin
      H.cross(scene,mon,land)
    ensure
      $blue_optional_hm_text=false
    end
    Q.require!($stats.surf_count==count+1 && Q.position==[mid,land,22] && !$PokemonGlobal.surfing,
      "native Surf approach did not land")
    @moves[[book.fetch("adventure"),mid]]=["SURF"]
  end

  def self.validate(state,row)
    special=state.fetch(VOLC)
    receipts=row.fetch("encounters")
    all=[*receipts.values,special]
    Q.require!(receipts.keys.sort==L::LEGENDS.keys.sort && all.map { |v| v.fetch("personal_id") }.uniq.size==7 &&
      !receipts.key?("VOLCARONA") && special["species"]=="VOLCARONA" && row.fetch("visits")["VOLCARONA"]==4046 &&
      all.all? { |proof| R.owned_once?(proof) } && L::LOCKED.none? { |name| receipts.key?(name) },
      "native optional captures were missing, duplicated, or mislabeled")
  end

  def self.run(scene,state,profile)
    row=book
    Q.require!(row && row.fetch("encounters").empty?,"optional ledger is already used")
    sites=load_data("Data/blue-unova-optional-native-sites.dat")
    @moves={}
    swimmer=Pokemon.new(:GOLDUCK,82)
    swimmer.moves.replace([Pokemon::Move.new(:SURF)])
    $player.party<<swimmer
    $player.badges.replace(Array.new(16,true))
    markers=state.fetch("field_events").fetch("UNOVA")
    markers<<"SURF_LOCAL" unless markers.include?("SURF_LOCAL")
    Q.require!($bag.quantity(:HM03)>0 || $bag.add_all(:HM03,1),"stock Surf item missing in the optional fixture")
    Q.require!($bag.quantity(:MASTERBALL)>0 || $bag.add_all(:MASTERBALL,1),"stock capture item missing")
    $blue_dragon_action=:catch
    point=[4074,*sites.fetch(4074)[1]]
    walk(scene,4074,point.drop(1))
    actor("TERRAKION",point)
    count=$blue_wild_receipts.size
    Q.require!(trigger==false && $blue_wild_receipts.size==count,"Terrakion did not wait for Cobalion")
    SITES.each do |name,mid|
      File.binwrite($blue_finale_stage,"UN11 native optional encounter "+name)
      start,goal=sites.fetch(mid)
      point=[mid,*goal]
      walk(scene,mid,start)
      water(scene,mid,swimmer) if %w[COBALION LANDORUS].include?(name)
      H.step_route(goal)
      actor(name,point)
      if name=="LANDORUS"
        Q.require!(trigger==false && !row.fetch("encounters").key?(name),"Landorus did not require both genies in party")
        %i[MEWTWO COBALION].each do |species|
          mon=$player.party.find { |x| x.species==species }
          F.hold_in_box(mon) if mon
        end
        from_box("THUNDURUS")
        Q.require!(!$player.party_full?,"no space for an external Tornadus fixture")
        # Native party object imported into this throwaway profile only, never a White catch.
        $player.party<<Pokemon.new(:TORNADUS,50)
      end
      n=$blue_wild_receipts.size
      Q.require!(trigger==true && trigger==false && $blue_wild_receipts.size==n+1 &&
        $blue_wild_receipts.last.values_at(0,2)==[name.to_sym,4],"optional native capture not unique for #{name}")
    end
    validate(state,row)
    file=SaveData.get_full_path("File A")
    slot=File.realpath(File.join(profile,"saves"))
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file) &&
      Game.save("File A",safe:true),"unexpected native optional save destination")
    File.binwrite(File.join(profile,"optional-wild.txt"),row.fetch("adventure")+"\n6|1|7|2|0")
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
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file),"unsafe optional save")
    data=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(data),"wrong optional save format")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    row=book
    Q.require!(row && Q.position.first==4046,"cold optional position or book disappeared")
    validate($PokemonGlobal.blue_regions,row)
    File.binwrite(File.join(profile,"optional-wild-reload.txt"),row.fetch("adventure")+"\n6|1|7|2|0")
  end
end

module BlueUnovaOptionalWildRun
  def run(scene,state,first,captured,profile,transfers)
    super
    BlueUnovaOptionalWildQA.run(scene,state,profile)
  end
  def cold(profile); BlueUnovaOptionalWildQA.cold(profile); end
end
BlueUnovaPostgameReturnProof.singleton_class.prepend(BlueUnovaOptionalWildRun)
module BlueUnovaOptionalNoFieldModal
  def pbMessage(*args,&block)
    return nil if $blue_optional_hm_text
    super
  end
end
Object.prepend(BlueUnovaOptionalNoFieldModal)
