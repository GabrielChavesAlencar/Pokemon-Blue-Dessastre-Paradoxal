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

module BlueUnovaWetSagesProof
  S=BlueUnovaSageQuestQA
  D=BlueUnovaDrySagesProof
  H=BlueUnovaCoastFieldQA
  Q=BlueMapIDComposedQA
  FIELD=%w[ROOD GIALLO].freeze
  HMPOS=[4063,33,20].freeze
  ORDER=[*D::ORDER,*FIELD].freeze

  def self.navigation(state,adventure,map,move)
    @native && @native[[adventure,map,move]]==true && state.equal?($PokemonGlobal.blue_regions)
  end

  def self.pickup
    state,adventure,_=S.context
    return false unless S.at?(HMPOS) && navigation(state,adventure,4063,"SURF") &&
       !state.fetch("field_events").fetch("UNOVA").include?("WATERFALL_LOCAL")
    hm=GameData::Item.get(:HM05)
    return false unless hm.move==:WATERFALL && hm.field_use==4 && S.one_reward(:HM05)
    state.fetch("field_events").fetch("UNOVA")<<"WATERFALL_LOCAL"
    true
  end

  def self.coast(scene,mid,mon,state)
    D.transition(scene,mid,[7,26])
    $blue_unova_sage_hm_text=true
    H.step_route([15,22])
    starts=$stats.surf_count
    if mid==4063
      H.cross(scene,mon,30)
      Q.require!($stats.surf_count==starts+1,"Rood's native Surf was not exercised")
    else
      H.cross(scene,mon,21)
      H.step_route([22,19])
      $game_player.turn_up
      ascents=$stats.waterfall_count
      H.tap(:WATERFALL,mon)
      deadline=System.uptime+18
      while $PokemonGlobal.ascending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<deadline,"native Sage waterfall ascent timed out")
        H.tick(scene)
      end
      Q.require!(Q.position==[4059,22,13] && $stats.waterfall_count==ascents+1,"native Waterfall did not reach the crest")
      $game_player.turn_right
      H.tap(:SURF,mon)
      H.complete_jump(scene)
      $game_player.move_generic(2,true)
      deadline=System.uptime+18
      while $PokemonGlobal.descending_waterfall || $game_player.moving? || $game_player.jumping?
        Q.require!(System.uptime<deadline,"native Sage waterfall descent timed out")
        H.tick(scene)
      end
      Q.require!(Q.position==[4059,23,19] && !$PokemonGlobal.surfing,"native Waterfall had no safe shore return")
      H.step_route([24,22])
      H.cross(scene,mon,30)
      Q.require!($stats.surf_count==starts+3,"Giallo's native Surf and Waterfall course was not completed")
    end
  ensure
    $blue_unova_sage_hm_text=false
  end

  def self.run(scene,state,profile)
    original=Marshal.dump([state[BlueUnovaPostgameReturnContract::SEALED],state[BlueUnovaPostgameReturnContract::CLAIM]])
    coords=load_data("Data/blue-unova-sage-native-coordinates.dat")
    _,adventure,_=S.context
    @native={}
    move_user=Pokemon.new(:GOLDUCK,60)
    move_user.moves.replace(%i[SURF WATERFALL].map { |item| Pokemon::Move.new(item) })
    $player.party<<move_user
    $player.badges.replace(Array.new(16,true))
    flags=state.fetch("field_events").fetch("UNOVA")
    # This isolated late test starts from the previous UN06 Surf capability, not a second Alder gift.
    flags<<"SURF_LOCAL" unless flags.include?("SURF_LOCAL")
    Q.require!($bag.quantity(:HM03)>0 || $bag.add_all(:HM03,1),"the Route 7 Surf test fixture lacks its HM")
    FIELD.each do |sage|
      mid,reward,_move,_caps=S::SAGES.fetch(sage)
      point=[mid,*coords.fetch(mid)]
      File.binwrite($blue_finale_stage,"UN11 capability route for "+sage)
      D.transition(scene,mid,point.drop(1))
      D.actor(point,sage)
      Q.require!(D.interact==false,"Sage accepted a foothold without a native travel receipt")
      coast(scene,mid,move_user,state)
      @native[[adventure,mid,"SURF"]]=true
      @native[[adventure,mid,"WATERFALL"]]=true if mid==4059
      if mid==4063
        H.step_route(HMPOS.drop(1))
        D.actor(HMPOS,"HM05")
        Q.require!(D.interact==true && D.interact==false && $bag.quantity(:HM05)==1,"actual Route18 HM05 pickup duplicated or failed")
      end
      H.step_route(point.drop(1))
      D.actor(point,sage)
      ahead=$bag.quantity(reward)
      Q.require!(D.interact==true && D.interact==false && $bag.quantity(reward)==ahead+1,"native wet Sage did not give exactly one reward")
    end
    ending=[4002,*coords.fetch(4002)]
    D.transition(scene,4002,ending.drop(1))
    D.actor(ending,"LOOKER")
    Q.require!(D.interact==true && D.interact==false && state.fetch(S::KEY).fetch("closed") &&
      state.fetch(S::KEY).fetch("receipts").keys==ORDER &&
      Marshal.dump([state[BlueUnovaPostgameReturnContract::SEALED],state[BlueUnovaPostgameReturnContract::CLAIM]])==original &&
      GameData::Item.get(:TM01).move==:FOCUSPUNCH,"Looker final receipt or original captures changed")
    slot=File.realpath(File.join(profile,"saves"))
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file) &&
      Game.save("File A",safe:true),"invalid final Sage native slot")
    File.binwrite(File.join(profile,"all-sages.txt"),adventure+"\n1|6|6|1|1")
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
    Q.require!(File.dirname(File.expand_path(file))==slot && File.file?(file) && !File.symlink?(file),"unsafe cold Looker slot")
    stored=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(stored),"cold Looker save format wrong")
    SaveData.mark_values_as_unloaded
    Game.load(stored)
    state,adventure,attempt=S.context
    quest=S.bound(state,adventure,attempt)
    Q.require!(quest && quest.fetch("closed") && quest.fetch("receipts").keys==ORDER &&
      ORDER.all? { |name| $bag.quantity(S::SAGES.fetch(name)[1])==1 } &&
      $bag.quantity(:SUPERROD)==1 && $bag.quantity(:HM05)==1 && Q.position.first==4002,
      "cold restart lost the final quest, native rewards or existing postgame captures")
    File.binwrite(File.join(profile,"all-sages-reload.txt"),adventure+"\n1|6|6|1|1")
  end
end

module BlueUnovaWetSagesHook
  def actor(point,name)
    mid,x,y=point
    found=$game_map.events.values.find { |event|
      event.name=="UN11 QA "+name && event.x==x && event.y==y-1
    }
    return super unless BlueMapIDComposedQA.position.first==mid && found
    @actor=found.id
    @point=point
    @target=name
  end
  def dispatch
    return super unless BlueUnovaWetSagesProof::FIELD.include?(@target) || @target=="HM05"
    @receipt=if @target=="HM05"
      BlueUnovaWetSagesProof.pickup
    else
      BlueUnovaSageQuestQA.speak_to_sage(@target,@point,BlueUnovaWetSagesProof.method(:navigation))
    end
  end
  def run(scene,state,profile)
    super
    BlueUnovaWetSagesProof.run(scene,state,profile)
  end
  def cold(profile)
    BlueUnovaWetSagesProof.cold(profile)
  end
end
BlueUnovaDrySagesProof.singleton_class.prepend(BlueUnovaWetSagesHook)
module BlueUnovaWetNativePrompts
  def pbMessage(*args,&block)
    return nil if $blue_unova_sage_hm_text
    super
  end
end
Object.prepend(BlueUnovaWetNativePrompts)
