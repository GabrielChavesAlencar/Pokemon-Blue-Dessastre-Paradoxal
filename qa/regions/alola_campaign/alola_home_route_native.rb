# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"
require_relative "alola_first_hau_native"
require_relative "alola_nebby_handoff_native"

module AlolaHomeRouteQA
  CASE="ALOLA_AL01F_HOME_ROUTE01_NATIVE_ROUNDTRIP_OK"
  BASE="ALOLA_AL01F_STOCK_BASELINE_OK"
  HOME_LANDING=[6027,11,13].freeze
  HOME_TOUCH=[6027,11,14].freeze
  ROUTE_LANDING=[6010,31,24].freeze
  ROUTE_TOUCH=[6010,32,24].freeze

  def self.need(condition, text)
    raise text unless condition
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.quiet?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(direction, dest, allowed=true)
    old=position
    need(quiet? && !$game_player.through,"unstable movement before #{old.inspect}")
    need($game_player.passable?(old[1],old[2],direction)==allowed,
         "engine collision mismatch from #{old.inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+12
    quiet_ticks=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"expected #{dest.inspect}; actual #{position.inspect}")
      quiet_ticks=position==dest && quiet? ? quiet_ticks+1 : 0
      break if quiet_ticks>=3
    end
  end

  def self.touch
    owner,live,point=@active
    need(@touches==0 && owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live) &&
      position==point && live.trigger==1,"foreign or premature seam event")
    @touches+=1
  end

  def self.cross(trigger_pos, walk_direction, destination, facing)
    owner=$game_map
    need(owner.events.empty? && @active.nil? && trigger_pos[0]==owner.map_id,"seam not isolated")
    event=RPG::Event.new(*trigger_pos[1..])
    event.id=1
    event.name="Alola QA - passagem da casa"
    page=event.pages.fetch(0)
    page.through=true
    page.trigger=1
    page.list=[RPG::EventCommand.new(355,0,["AlolaHomeRouteQA.touch"]),
      RPG::EventCommand.new(201,0,[0,*destination,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[live.id]=live
    @touches=0
    @active=[owner,live,trigger_pos]
    step(walk_direction,destination)
    need(@touches==1 && $game_player.direction==facing && $game_map.events.empty?,
         "missing touch, incorrect facing or return overlapped")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"ownership changed before cleanup")
      owner.events.delete(live.id)
    end
    @active=nil
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id==278 && !GameData::Species.try_get(:BULBASAUR).nil?,"Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need([6027,6010].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="seam" && [6000,6028].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
         "Iki or Mahalo activated unexpectedly")
    home=load_data("Data/Map6027.rxdata")
    route=load_data("Data/Map6010.rxdata")
    need(home.events.empty? && route.events.empty? && [home.width,home.height,route.width,route.height]==[22,16,34,29],
         "map bytes differ before mounting")
    $map_factory.setup(HOME_LANDING[0])
    $game_player.moveto(*HOME_LANDING[1..])
    old=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        step(2,HOME_TOUCH)
        step(2,HOME_TOUCH,false)
        step(8,HOME_LANDING)
        cross(HOME_TOUCH,2,ROUTE_LANDING,4)
        step(6,ROUTE_TOUCH)
        step(6,ROUTE_TOUCH,false)
        step(4,ROUTE_LANDING)
        need(!$game_player.passable?(7,1,8) && quiet?,"northern Iki cap opened")
        cross(ROUTE_TOUCH,6,HOME_LANDING,8)
        need(position==HOME_LANDING && quiet? && @active.nil? && $game_map.events.empty? && Dir.empty?(saves),
             "home-return or untouched saves failed")
      end
      File.binwrite("Data/alola-home6027-seam.txt",[nonce,CASE,6027,6010,2,3].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end

module AlolaHomeRouteQA
  STARTER="ALOLA_AL01BW_NATIVE_HOME_NEBBY_HANDOFF_OK"

  def self.leg(label,from,to)
    lines=File.readlines("Data/alola-home-start-#{label}.csv",chomp:true)
    need(position==from && lines.length.between?(1,100),"bad physical #{label} itinerary start")
    lines.each do |line|
      d,x,y=line.split(",").map { |value| Integer(value,10) }
      dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(d)
      id,ox,oy=position
      need(id==from[0] && [ox+dx,oy+dy]==[x,y],"non-adjacent step in #{label}")
      step(d,[id,x,y])
    end
    need(position==to,"#{label} expected #{to.inspect}; reached #{position.inspect}")
    lines.length
  end

  def self.iki_mahalo(proof,outcome,partner)
    owner=AlolaStarterEvent.receipt
    need(AlolaHauBattleProbe.owns_result?(proof) && proof["owner"]==owner["owner"] &&
      proof["starter"]==owner["species"] && proof["outcome"]==outcome,"wrong first Hau result")
    [4,3,2].each { |y| step(8,[6010,7,y]) }
    from_iki=[6000,14,24]
    from_mahalo=[6028,18,28]
    cross([6010,7,1],8,from_iki,8)
    23.downto(2) { |y| step(8,[6000,14,y]) }
    north=[6000,14,2]
    crossings=2
    steps=50 # 3 R01 steps + 22 Iki steps each direction; saved separately from transfers.
    if outcome=="win"
      cross([6000,14,1],8,from_mahalo,8)
      lip=[6028,13,1]
      lillie=[6028,11,14]
      steps+=leg("mahalo_lillie",from_mahalo,lillie)
      AlolaHauBattleProbe.with_owned_result(proof) do |gate|
        AlolaNebbyBattleProbe.prove($scene,gate,proof,authored:true)
      end
      steps+=leg("mahalo_out",lillie,lip)
      step(8,lip,false)
      need($game_map.events.empty? && !File.exist?("Data/Map6029.rxdata"),"bridge or ruins opened")
      steps+=leg("mahalo_back",lip,from_mahalo)
      cross([6028,18,29],2,north,2)
      need(AlolaNebbyBattleProbe.ready_for_handoff?,"Nebby reward did not cross to Iki")
      AlolaNebbyBattleProbe.prove_handoff($scene)
      crossings+=2
    else
      # This outcome covers the Iki round trip only. Do not assert a
      # campaign rule that a loss would lock Mahalo.
      need(position==north && $game_map.events.empty?,"unexpected Iki arrival after a loss")
    end
    3.upto(24) { |y| step(2,[6000,14,y]) }
    cross([6000,14,25],2,[6010,7,2],2)
    [3,4,5].each { |y| step(2,[6010,7,y]) }
    need(AlolaHauBattleProbe.owns_result?(proof) && $player.party.first.equal?(partner) &&
      $game_map.events.empty?,"Iki/Mahalo changed the partner or the result")
    [steps,crossings]
  end

  def self.starter_journey
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    species=ENV.fetch("BLUE_ALOLA_STARTER")
    index=AlolaStarterTransaction::STARTERS.index(species)
    edition=index==1 ? "ULTRA_MOON" : "ULTRA_SUN"
    outcome=ENV.fetch("BLUE_ALOLA_HAU_TARGET")
    need(index && %w[win loss].include?(outcome) && phase=="home_starter_#{species.downcase}_#{outcome}" && Dir.empty?(saves) &&
      nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile),"not a fresh hosted starter case")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaHomeNative.start_isolated_home
    bed=[6027,4,3]
    site=AlolaStarterEvent::SITE
    need(position==bed && $player.party.empty? && AlolaStarterEvent.receipt.nil? &&
      AlolaStarterEvent.begin_journey(edition,nonce),"incorrect new game or starter session owner")
    old=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    AlolaIkiSeamSaveBoundary.install!
    steps=0
    crossings=2
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      steps+=leg("house",bed,HOME_LANDING)
      cross(HOME_TOUCH,2,ROUTE_LANDING,4)
      steps+=leg("field",ROUTE_LANDING,site)
      visiting_map=$game_map
      actor=AlolaHomeNative.mount
      AlolaHomeNative.script_choices([3,index])
      begin
        AlolaHomeNative.action(actor,:cancelled)
        need($player.party.empty? && AlolaStarterEvent.receipt.nil?,"cancellation spent the choice")
        AlolaHomeNative.action(actor,:granted)
        partner=$player.party.first
        AlolaHomeNative.action(actor,:already_granted)
        need(partner && $player.party==[partner] && partner.species==species.to_sym &&
          partner.level==5 && AlolaStarterEvent.receipt.fetch("species")==species,"gift or repeat differed")
      ensure
        need(visiting_map.events.delete(actor.id).equal?(actor),"starter actor moved")
      end
      rival=AlolaHauBattleProbe::SITE
      steps+=leg("to_hau",site,rival)
      [4,3,2,1].each { |y| step(8,[6010,7,y]) }
      step(8,[6010,7,1],false)
      [2,3,4,5].each { |y| step(2,[6010,7,y]) }
      steps+=8
      need($game_map.events.empty? && position==rival && AlolaStarterEvent.receipt,
        "Iki transferred before the first Hau battle")
      proof=AlolaHauBattleProbe.battle_on_route($scene,species,outcome)
      need(proof["owner"]==AlolaStarterEvent.receipt["owner"] &&
        proof["outcome"]==outcome && $player.party.first.equal?(partner) &&
        !$game_player.passable?(7,1,8),"first Hau receipt or sealed Iki threshold differs")
      added,extra_crossings=iki_mahalo(proof,outcome,partner)
      steps+=added
      crossings+=extra_crossings
      steps+=leg("field_return",rival,ROUTE_LANDING)
      cross(ROUTE_TOUCH,6,HOME_LANDING,8)
      steps+=leg("house_return",HOME_LANDING,bed)
      need($player.party.first.equal?(partner) && $game_map.events.empty? && Dir.empty?(saves),
        "round trip lost the starter or wrote a save")
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,STARTER,species,outcome,steps,crossings,*position,0].join(","))
  ensure
    if old
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end

module AlolaHomeNative
  def self.run
    if ENV.fetch("BLUE_ALOLA_HOME6027_PHASE").start_with?("home_starter_")
      AlolaHomeRouteQA.starter_journey
    else
      AlolaHomeRouteQA.run
    end
  end
end
