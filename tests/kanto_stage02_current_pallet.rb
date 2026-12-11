# Current product control proof. No human/tested-bar claim.
module KantoWalkingCurrent
  C = KantoNativeCheck
  N = KantoK05CityNativeCheck
  def self.require!(value, reason)
    raise "Kanto stage 02 QA: #{reason}" unless value
    value
  end

  def self.leg(from,to,event_id)
    $map_factory.setup(from)
    event = $game_map.events[event_id]
    # Other scripted encounters (Oak's two north gates) can legitimately
    # land inside the same lab; bind the actual architectural door.
    require!(event&.trigger == 1,"expected published Player Touch event #{from}/#{event_id}")
    [event_id,C.north_transfer!(event,to)]
  end

  def self.crossing(from,to,pair)
    _row,direction,_candidates = C.opening_seams(from,to)
    N.move_over_seam!(from,pair[0],direction,to,pair[1])
  end

  def self.confirm_interiors(city_source,anchor,pairs,label)
    city = require!(BlueKantoPilot.kanto_map_id(city_source),"published city absent #{city_source}")
    current = anchor
    pairs.each do |source,entry,leave|
      dest = require!(BlueKantoPilot.kanto_map_id(source),"published interior absent #{source}")
      _,arrival = leg(city,dest,entry)
      _,back = leg(dest,city,leave)
      trace = "Data/blue-kanto-stage02-door-trace.txt"
      id = "#{label}_#{source}_#{entry}_#{leave}"
      File.open(trace,"a") { |log| log.puts("KANTO_STAGE02_DOOR_OUT_#{id}") }
      begin
        N.door!(city,dest,entry,current,arrival)
        File.open(trace,"a") { |log| log.puts("KANTO_STAGE02_DOOR_RETURN_#{id}") }
        N.door!(dest,city,leave,arrival,back)
      rescue RuntimeError => e
        raise unless e.message.start_with?("K03-E door failed real Player Touch")
        m = e.message.match(/samples=\[(.*)\]$/)
        sample = m && m[1][0,300]
        detail = sample && sample.match?(/\A[\[\]0-9, truefalsni-]*\z/) ? sample : ""
        raise "Kanto stage 02 QA: native door #{id} did not start, approach samples=[#{detail}]"
      end
      require!($game_map.map_id == city && [$game_player.x,$game_player.y] == back,
               "native interior return differs #{source}/#{leave}")
      File.open(trace,"a") { |log| log.puts("KANTO_STAGE02_CURRENT_#{label}_INTERIOR_OK_#{source}_#{entry}_#{leave}") }
      current = back
    end
    File.write("Data/blue-kanto-stage02-#{label.downcase}-interiors.txt",
               "KANTO_STAGE02_CURRENT_#{label}_INTERIORS_OK:#{pairs.length}")
  end

  def self.pewter_roundtrip(route2,forest,anchor)
    gate,pewter = [20,25].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!(gate && pewter && [route2,forest,gate,pewter].uniq.size==4,"north forest/Pewter maps not installed")
    _,at_gate = leg(forest,gate,7)
    _,at_route = leg(gate,route2,3)
    _,at_forest = leg(gate,forest,1)
    # Two source entrance tiles target the same gate; this is the reciprocal
    # mate of its published exit coordinate [21,13].
    _,gate_again = leg(route2,gate,4)
    # The geometric seam search loads other maps. Do it before the actual
    # door closes so the replay starts at the live native landing.
    seam = C.opening_crossings(route2,C.opening_component(route2,at_route),pewter).first
    require!(seam,"north Route 2 cannot reach Pewter")
    N.door!(forest,gate,7,anchor,at_gate)
    N.door!(gate,route2,3,at_gate,at_route)
    walk_then_enter(route2,at_route,seam[0],pewter,seam[1],"NORTH_ROUTE2",4,130)
    battle_calls = []
    losses_remaining = {}
    original_battle_start = TrainerBattle.method(:start)
    begin
      TrainerBattle.define_singleton_method(:start) do |type,name,version=0|
        battle_calls << [type,name,version]
        next true unless losses_remaining.fetch(name,0).positive?
        losses_remaining[name] -= 1
        false
      end
      witness = {"outbound"=>[{"to_xy"=>seam[1]}]}
      report = C.pewter_opening_proof(witness,battle_calls,losses_remaining)
      require!(report["status"]=="PASS" && report["brock_loss_retry"] && report["boulder_delta"]==1 &&
               report["duplicate_reward_rejected"],"controlled Brock progression incomplete")
      route3 = BlueKantoPilot.kanto_map_id(32)
      east = require!(report["east_seams"].first,"Pewter has no usable Route 3 seam")
      crossing(pewter,route3,east)
      crossing(route3,pewter,east.reverse)
      confirm_interiors(25,east[0],[[29,2,1],[30,3,1],[31,7,1]],"PEWTER")
      # Distinguish a blocked exterior route from a failed transfer command.
      # The return landing is a controlled local checkpoint from the paired
      # source exit. It is NOT evidence of reaching the annex before Cut.
      museum = BlueKantoPilot.kanto_map_id(29)
      _,annex_anchor = leg(museum,pewter,2)
      require!(annex_anchor == [29,9],"published annex exit anchor changed")
      confirm_interiors(25,annex_anchor,[[29,1,2]],"PEWTER_ANNEX_LOCAL")
      File.write("Data/blue-kanto-stage02-route3-proof.txt","KANTO_STAGE02_CURRENT_BROCK_ROUTE3_CONTROLLED_OK")
      @pewter_report = report
    ensure
      TrainerBattle.define_singleton_method(:start,original_battle_start)
    end
    crossing(pewter,route2,seam.reverse)
    N.door!(route2,gate,4,seam[0],gate_again)
    N.door!(gate,forest,1,gate_again,at_forest)
    File.write("Data/blue-kanto-stage02-pewter-proof.txt","KANTO_STAGE02_CURRENT_PEWTER_ROUNDTRIP_OK")
    at_forest
  end

  def self.moon_after_roundtrip
    require!(@pewter_report,"no proven Route 3 start")
    losses_remaining = {}
    original_battle_start = TrainerBattle.method(:start)
    begin
      TrainerBattle.define_singleton_method(:start) do |_type,name,_version=0|
        next true unless losses_remaining.fetch(name,0).positive?
        losses_remaining[name] -= 1
        false
      end
      # Existing controlled evidence: live collision graph, story logic, and
      # engine-generated saves. This does not simulate every walking input.
      moon = C.moon_fossil_proof(@pewter_report,losses_remaining)
      cerulean = BlueKantoPilot.kanto_map_id(39)
      require!(moon["status"]=="PASS" && moon["variants"].size==2 && moon["onward"].size==2 &&
               moon["onward"].all? { |path| path.last["to_map"]==cerulean } &&
               moon["baseline_restored"],"Mt. Moon/Cerulean controlled verification incomplete")
      # Start from a real Pewter-to-Route 3 crossing. The badge at this
      # checkpoint came from the controlled Brock case, not a live battle.
      pewter,route3 = [25,32].map { |source| BlueKantoPilot.kanto_map_id(source) }
      route4 = BlueKantoPilot.kanto_map_id(33)
      entry = @pewter_report.fetch("east_seams").first
      exterior = moon.fetch("outbound").first
      require!(exterior.values_at("kind","from_map","to_map")==["native_seam",route3,route4],
               "Mt. Moon path does not use the expected Route 3 exterior seam")
      crossing(pewter,route3,entry)
      walk_then_enter(route3,entry[1],exterior.fetch("from_xy"),route4,exterior.fetch("to_xy"),
                      "ROUTE3_EXTERIOR",4,200)
      File.write("Data/blue-kanto-stage02-moon-proof.txt","KANTO_STAGE02_CURRENT_MOON_CERULEAN_CONTROLLED_OK")
      # The graph alone does not execute this seam. Replay in a disposable
      # engine save after the real fossil choice, and test each direction.
      route4 = BlueKantoPilot.kanto_map_id(33)
      path = moon.fetch("onward").first
      edge = path.last
      require!(edge.values_at("kind","from_map","to_map")==["native_seam",route4,cerulean],
               "Moon proof did not end through the published Route 4 seam")
      slot = SaveData.get_full_path("K02 A Native HELIXFOSSIL")
      C.reload_native_slot(slot)
      progress = BlueKantoPilot.progress
      require!(progress["pilot_mt_moon_fossil"]=="HELIXFOSSIL","wrong isolated Moon checkpoint")
      left,right = edge.values_at("from_xy","to_xy")
      # Stay honest about scope: each native seam step starts at its edge
      # anchor, not after a simulated continuous walk through every tile.
      crossing(route4,cerulean,[left,right])
      # Return may have a different legal edge tile, e.g. a one-way ledge.
      comp = C.opening_component(cerulean,right)
      back = require!(C.opening_crossings(cerulean,comp,route4).first,
                      "current Cerulean landing cannot return to Route 4")
      crossing(cerulean,route4,back)
      File.write("Data/blue-kanto-stage02-cerulean-seam.txt","KANTO_STAGE02_CURRENT_ROUTE4_CERULEAN_NATIVE_RETURN_OK")
      # A separate engine save at the actual destination of the roundtrip,
      # not only a fossil-room or Viridian Forest checkpoint.
      crossing(route4,cerulean,[left,right])
      arrival = right
      require!($game_map.map_id==cerulean && [$game_player.x,$game_player.y]==arrival,
               "native return to Cerulean missed the seam landing")
      actual_direction = $game_player.direction
      slot_name = "Kanto Stage 02 Cerulean Native CI"
      path = SaveData.get_full_path(slot_name)
      require!(!File.exist?(path),"Cerulean save outside the intended fresh fixture")
      begin
        require!(Game.save(slot_name) && File.file?(path),"Cerulean native save failed")
        C.reload_native_slot(path)
        require!($game_map.map_id==cerulean && [$game_player.x,$game_player.y]==arrival &&
                 $game_player.direction==actual_direction &&
                 BlueKantoPilot.progress["pilot_mt_moon_fossil"]=="HELIXFOSSIL",
                 "Cerulean save reopened at the wrong location or lost the fossil")
        File.write("Data/blue-kanto-stage02-cerulean-reopen.txt",
                   "KANTO_STAGE02_CURRENT_CERULEAN_DESTINATION_REOPEN_OK")
      ensure
        File.delete(path) if File.file?(path)
      end

    ensure
      TrainerBattle.define_singleton_method(:start,original_battle_start)
    end
  end

  def self.rick_sight_step(dir, destination)
    $game_temp.encounter_triggered = false
    $game_player.move_generic(dir,true)
    stop = System.uptime + 5
    loop do
      Graphics.update
      $game_player.update
      break unless $game_player.moving? || $game_player.jumping?
      require!(System.uptime < stop,"Rick sight QA player motion did not settle")
    end
    require!([$game_player.x,$game_player.y]==destination,
             "Rick sight QA did not walk to #{destination.inspect}")
  end

  def self.rick_sight_after_roundtrip
    gate,forest = [19,24].map { |source| BlueKantoPilot.kanto_map_id(source) }
    _,entry = leg(gate,forest,3)
    component = C.opening_component(forest,entry)
    rick = require!($game_map.events[16],"Rick missing in the installed forest")
    require!(rick.trigger==2 && rick.name.match?(/Sight\(5\)/i) &&
             !$game_self_switches[[forest,16,"A"]] &&
             !BlueKantoPilot.progress.fetch("pilot_wins",[]).include?("KANTO_024_016"),
             "Rick was not an undefeated sight trainer")
    moves = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    dx,dy = moves.fetch(rick.direction)
    ray = (2..5).filter_map do |distance|
      point = [rick.x+dx*distance,rick.y+dy*distance]
      next unless component.key?(point)
      $game_player.moveto(*point)
      point if pbEventCanReachPlayer?(rick,$game_player,5)
    end
    approach = nil
    ray.each do |inside|
      moves.each do |dir,(x,y)|
        start = [inside[0]-x,inside[1]-y]
        next unless component.key?(start)
        $game_player.moveto(*start)
        next if pbEventCanReachPlayer?(rick,$game_player,5) ||
                !$game_player.passable?(*start,dir)
        approach = [start,dir,inside]
        break
      end
      break if approach
    end
    start,dir,inside = require!(approach,"no traversable approach outside Rick's sight")
    $game_player.moveto(*start)
    events = $game_map.events.values
    events.each(&:clear_starting)
    previous = $scene
    scene = Scene_Map.new
    begin
      $scene = scene
      scene.send(:createSpritesets)
      $game_player.update
      require!(!rick.starting,"Rick started before the sight step")
      rick_sight_step(dir,inside)
      require!(rick.starting,"walking into Rick's sight did not start the real event")
      require!(!$game_self_switches[[forest,16,"A"]],
               "approach alone marked Rick defeated")
      # Stop before the battle interpreter runs. This proves automatic
      # initiation of the map event, not a battle result or manual E2E.
      File.write("Data/blue-kanto-stage02-rick-sight.txt","KANTO_STAGE02_CURRENT_RICK_SIGHT_NATIVE_OK")
      [forest,start,dir,inside]
    ensure
      events.each(&:clear_starting)
      scene.send(:disposeSpritesets) if scene.respond_to?(:disposeSpritesets,true)
      $scene = previous
    end
  end

  def self.rick_probe_marker(phase)
    File.open("Data/blue-kanto-stage02-rick-trace.txt","a") { |f| f.puts("KANTO_STAGE02_RICK_TRACE_#{phase}") }
  end

  # The published Decades engine exposes DebugSceneNoVisuals, not the
  # similar class in newer upstream Essentials.
  class RickBattleVisuals < Battle::DebugSceneNoVisuals
    VisualFlags = Struct.new(:vanishMode,:prepare_mosaic,:substitute)
    attr_reader :sprites
    def initialize
      super(false)
      @sprites = {}
      6.times { |i| @sprites["pokemon_#{i}"] = VisualFlags.new(0,false,false) }
    end
    def pbDisplayMessage(*args); end
    def pbDisplayPausedMessage(*args); end
    def pbUpdateSubstituteSprite(*args); end
    def pbAnimateSubstitute(*args); end
    def pbForceEndSpeech(*args); end
    def pbBeginCommandPhase
      KantoWalkingCurrent.require!(@battle.turnCount <= 35,"Rick probe exceeded 35 battle turns")
      Graphics.update
      Input.update
    end
    def pbUpdate(*args); Graphics.update; end
    def pbStartBattle(battle)
      KantoWalkingCurrent.rick_probe_marker("ENTERED_ACTUAL_BATTLE")
      super
    end

    def pbEndBattle(outcome)
      KantoWalkingCurrent.rick_probe_marker("ACTUAL_BATTLE_OUTCOME_#{Integer(outcome)}")
      super
    end
  end

  # Call through to the actual battle engine with the compiled Rick roster.
  # Only player choices and visual prompts are automated; no outcome is set.
  def self.rick_real_battle(probe)
    rick_probe_marker("CALLBACK_SETUP")
    forest,start,dir,inside = probe
    key = "KANTO_024_016"
    identity = [:BLUE_KANTO_BUGCATCHER,"Rick",key]
    callback = 'BlueKantoPilot.battle(:BLUE_KANTO_BUGCATCHER, "Rick", "KANTO_024_016")'
    ops = Array($game_map.events[16]&.list)
    require!(ops.any? { |op| [355,655].include?(op.code) && op.parameters[0].to_s.include?(callback) },
             "active Rick event does not use the expected battle callback")
    # Establish the native Viridian Center checkpoint in the disposable save,
    # from the installed event's real landing, not an arbitrary map ID.
    town,center = [10,11].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!(town && center && town!=center,"Viridian map roles absent")
    $map_factory.setup(town)
    landings = $game_map.events.values.flat_map do |event|
      Array(event.list).filter_map do |op|
        op.parameters[2,2] if op.code==201 && op.parameters[0]==0 && op.parameters[1]==center
      end
    end.uniq
    checkpoint = require!(landings.size==1 && landings.first,"Viridian Center entry not unique")
    $map_factory.setup(center)
    require!($game_map.valid?(*checkpoint),"invalid Center checkpoint")
    $game_player.moveto(*checkpoint)
    pbSetPokemonCenter
    $map_factory.setup(forest)
    $game_player.moveto(*inside)
    previous = $scene
    scene = Scene_Map.new
    original_visuals = BattleCreationHelperMethods.method(:create_battle_scene)
    original_logger = PBDebug.method(:logonerr)
    original_animation = Object.instance_method(:pbBattleAnimation)
    original_standby = Object.instance_method(:pbSceneStandby)
    observed = []
    # Several installed production modules already prepend start_core.
    # Observe outside that chain; replacing the underlying method and
    # calling a bound prior top method would re-enter it recursively.
    observer = Module.new do
      define_method(:start_core) do |*args|
        KantoWalkingCurrent.rick_probe_marker("ENGINE_CORE_ENTRY")
        result = super(*args)
        KantoWalkingCurrent.rick_probe_marker("ENGINE_CORE_EXIT")
        observed << [args,result]
        result
      end
    end
    TrainerBattle.singleton_class.prepend(observer)
    BattleCreationHelperMethods.define_singleton_method(:create_battle_scene) { RickBattleVisuals.new }
    test_preparation = Module.new do
      def prepare_battle(battle)
        result = super
        battle.controlPlayer = true
        battle.showAnims = false
        result
      end
    end
    BattleCreationHelperMethods.singleton_class.prepend(test_preparation)
    PBDebug.define_singleton_method(:logonerr) { |*_,&action| action.call }
    # Drop only intro/fade/visual stand-by in this unattended test. Keep
    # the real battle core, aftermath, blackout callback and Scene_Map.
    Object.send(:define_method,:pbBattleAnimation) do |*_,&action|
      previous_in_battle = $game_temp.in_battle
      $game_temp.in_battle = true
      begin
        action.call
      ensure
        $game_temp.in_battle = previous_in_battle
      end
    end
    Object.send(:define_method,:pbSceneStandby) { |&action| action.call }
    active_sprites = false
    begin
      $scene = scene
      scene.send(:createSpritesets)
      active_sprites = true
      weak = Pokemon.new(:MAGIKARP,5)
      weak.hp = 1
      $player.party.replace([weak])
      rick_probe_marker("START_LOSS")
      require!(!BlueKantoPilot.battle(*identity),"Rick loss returned victory")
      require!(observed==[[[:BLUE_KANTO_BUGCATCHER,"Rick",0],2]],
               "native engine did not report a Rick loss")
      require!($game_map.map_id==center && [$game_player.x,$game_player.y]==checkpoint &&
               !BlueKantoPilot.progress.fetch("pilot_wins",[]).include?(key) &&
               !$game_self_switches[[forest,16,"A"]],"loss did not preserve rematch and Center respawn")
      # Reset position for the rematch, not a claimed walk back.
      active_sprites = false
      scene.send(:disposeSpritesets)
      $map_factory.setup(forest)
      $game_player.moveto(*inside)
      scene.send(:createSpritesets)
      active_sprites = true
      capable = Pokemon.new(:PIDGEOT,70)
      capable.learn_move(:AERIALACE)
      $player.party.replace([capable])
      rick_probe_marker("START_REMATCH")
      require!(BlueKantoPilot.battle(*identity),"Rick rematch did not win")
      require!(observed.size==2 && observed.last==[[:BLUE_KANTO_BUGCATCHER,"Rick",0],1],
               "native engine did not report a Rick victory")
      require!(BlueKantoPilot.sync_trainer_event(key,"Rick",16),"Rick victory did not sync trigger")
      $game_map.refresh
      require!($game_map.events[16].trigger==0,"Rick continued to use event touch after victory")
      rick_probe_marker("SAVE_REOPEN")
      slot = "Kanto Stage 02 Actual Rick CI"
      require!(Game.save(slot),"could not save Rick victory")
      rick_probe_marker("SLOT_WRITTEN")
      # Game.load replaces Scene_Map. Dispose owned sprites before that
      # transition, then use the new scene to drive the post-load step.
      active_sprites = false
      scene.send(:disposeSpritesets)
      rick_probe_marker("OLD_SCENE_RELEASED")
      C.reload_native_slot(SaveData.get_full_path(slot))
      rick_probe_marker("SLOT_READ")
      scene = $scene
      require!(scene.is_a?(Scene_Map),"reopened save has no native Scene_Map")
      scene.send(:createSpritesets)
      active_sprites = true
      require!($game_map.map_id==forest && [$game_player.x,$game_player.y]==inside &&
               BlueKantoPilot.progress.fetch("pilot_wins",[]).count(key)==1 &&
               $game_self_switches[[forest,16,"A"]],"Rick victory did not survive the reopen")
      $game_map.refresh
      $game_player.moveto(*start)
      $game_map.events.each_value(&:clear_starting)
      rick_sight_step(dir,inside)
      require!($game_map.events[16].trigger==0 && !$game_map.events[16].starting && observed.size==2,
               "Rick automatically challenged again after the save reopen")
      File.write("Data/blue-kanto-stage02-rick-battle.txt","KANTO_STAGE02_CURRENT_RICK_BATTLE_ENGINE_OK")
    ensure
      observer.send(:remove_method,:start_core)
      BattleCreationHelperMethods.define_singleton_method(:create_battle_scene,original_visuals)
      test_preparation.send(:remove_method,:prepare_battle)
      PBDebug.define_singleton_method(:logonerr,original_logger)
      Object.send(:define_method,:pbBattleAnimation,original_animation)
      Object.send(:define_method,:pbSceneStandby,original_standby)
      Object.send(:private,:pbBattleAnimation,:pbSceneStandby)
      if active_sprites
        primary_error = $!
        begin
          scene.send(:disposeSpritesets)
        rescue StandardError
          # Never replace a gameplay/QA failure with a cleanup failure.
          raise unless primary_error
          rick_probe_marker("CLEANUP_FAILED_AFTER_PRIMARY_ERROR")
        end
      end
      $scene = previous
    end
  end

  def self.walk_to_gate_continuous(route,anchor,door_id,label,min_steps,max_steps)
    require!($game_map.map_id==route && [$game_player.x,$game_player.y]==anchor,
             "#{label} arrival lost before native replay")
    ev = require!($game_map.events[door_id],"#{label} gate contact absent")
    approaches = [[0,1],[-1,0],[1,0],[0,-1]].filter_map do |dx,dy|
      cell = [ev.x-dx,ev.y-dy]
      next unless $game_map.valid?(*cell)
      steps=plan_route1_walk(anchor,cell,false)
      [steps,cell] if steps
    end
    steps,landing = require!(approaches.min_by { |path,_| path.size },"#{label} northbound route not found")
    require!(steps.size>=min_steps && steps.size<=max_steps,"unexpected #{label} replay length")
    previous = $scene
    scene = Scene_Map.new
    live = false
    begin
      $scene = scene
      scene.send(:createSpritesets)
      live = true
      steps.each_with_index do |(direction,wanted),index|
        source = [$game_player.x,$game_player.y]
        require!($game_player.passable?(*source,direction),"#{label} input blocked at #{index}")
        $game_player.move_generic(direction,true)
        deadline = System.uptime+4
        loop do
          Graphics.update
          $game_player.update
          $game_map.update
          break if $game_map.map_id==route && !$game_player.moving? && !$game_player.jumping?
          require!(System.uptime<deadline,"#{label} input stalled at #{index}")
        end
        require!([$game_player.x,$game_player.y]==wanted,"#{label} input landed incorrectly at #{index}")
      end
      File.write("Data/blue-kanto-stage02-#{label.downcase}-continuous.txt",
                 "KANTO_STAGE02_CURRENT_#{label}_CONTINUOUS_OK:#{steps.size}")
      landing
    ensure
      scene.send(:disposeSpritesets) if live
      $scene = previous
    end
  end

  def self.forest_roundtrip(route2,anchor)
    gate,forest = [19,24].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!(gate && forest && [route2,gate,forest].uniq.size==3,"forest maps not installed")
    gate_approach = walk_to_gate_continuous(route2,anchor,3,"ROUTE2",4,130)
    _,in_gate = leg(route2,gate,3)
    _,in_forest = leg(gate,forest,3)
    _,back_in_gate = leg(forest,gate,3)
    _,back_on_route = leg(gate,route2,1)
    N.door!(route2,gate,3,gate_approach,in_gate)
    N.door!(gate,forest,3,in_gate,in_forest)
    forest_gate_approach = walk_to_gate_continuous(forest,in_forest,7,"FOREST",8,250)
    from_north = pewter_roundtrip(route2,forest,forest_gate_approach)
    N.door!(forest,gate,3,from_north,back_in_gate)
    N.door!(gate,route2,1,back_in_gate,back_on_route)
    require!($game_map.map_id==route2 && [$game_player.x,$game_player.y]==back_on_route,
             "forest south gate did not return to Route 2")
    File.write("Data/blue-kanto-stage02-forest-proof.txt","KANTO_STAGE02_CURRENT_FOREST_SOUTH_ROUNDTRIP_OK")
  end

  def self.route2_checkpoint(viridian,anchor)
    route2 = BlueKantoPilot.kanto_map_id(18)
    require!(route2 && route2!=viridian, "Route 2 not installed")
    progress = BlueKantoPilot.progress
    require!(!BlueKantoPilot.forest_unlocked?, "fresh control unexpectedly has Route 2 unlocked")
    C.route2_gate_proof(viridian,anchor,"current_before_parcel",false)
    # These synthetic checkpoints test movement gating, not the parcel quest.
    progress["pilot_oak_parcel_received"] = true
    C.route2_gate_proof(viridian,anchor,"current_parcel_received",false)
    progress["pilot_oak_parcel_delivered"] = true
    C.route2_gate_proof(viridian,anchor,"current_parcel_delivered",true)
    pair = C.opening_crossings(viridian,C.opening_component(viridian,anchor),route2).first
    require!(pair,"Route 2 seam inaccessible after controlled delivery")
    crossing(viridian,route2,pair)
    forest_roundtrip(route2,pair[1])
    crossing(route2,viridian,pair.reverse)
    puts "KANTO_STAGE02_CURRENT_ROUTE2_GATE_PROOF_OK"
  end

  def self.plan_route1_walk(from,to,required=true,allow_blank_through: false,allow_native_ledges: false)
    dirs = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    blocked = $game_map.events.values.filter_map do |event|
      blank = event.through && event.character_name.to_s.empty? && event.tile_id.to_i==0 &&
              Array(event.list).all? { |op| op.code==0 }
      [event.x,event.y] unless allow_blank_through && blank
    end
    came = {from=>nil}
    queue = [from]
    i = 0
    facing = $game_player.direction
    begin
      while i < queue.size && !came.key?(to)
        here = queue[i]
        i += 1
        dirs.each do |direction,(dx,dy)|
          there = [here[0]+dx,here[1]+dy]
          next if blocked.include?(there) || !$game_map.valid?(*there)
          if $game_map.terrain_tag(*there).ledge
            next unless allow_native_ledges
            # This is a candidate edge, not proof of a jump. Only the
            # actual native input and settled landing count in the replay.
            there=[there[0]+dx,there[1]+dy]
            next if blocked.include?(there) || !$game_map.valid?(*there)
          end
          next if came.key?(there)
          $game_player.moveto(*here)
          next unless $game_player.passable?(*here,direction)
          came[there] = [here,direction]
          queue << there
        end
      end
    ensure
      # The collision search probes possible positions. Replay starts at
      # the real previous seam landing, with no position reset between steps.
      $game_player.moveto(*from)
      $game_player.direction = facing
    end
    unless came.key?(to)
      require!(!required,"No ordinary walk avoiding ledges and NPC tiles")
      return nil
    end
    back = []
    cell = to
    while cell != from
      parent,direction = came.fetch(cell)
      back << [direction,cell]
      cell = parent
    end
    back.reverse
  end

  def self.walk_then_enter(route,from,edge,dest,landing,label,min_steps,max_steps,allow_native_ledges: false)
    require!($game_map.map_id==route && [$game_player.x,$game_player.y]==from,
             "continuous #{label} replay must start from the actual previous seam landing")
    steps = plan_route1_walk(from,edge,true,allow_native_ledges: allow_native_ledges)
    route_trace("PATH_#{steps.size}") if label=="ROUTE3_EXTERIOR"
    require!(steps.size>=min_steps && steps.size<=max_steps,"unexpected native #{label} walk length")
    # The generic C.opening_seams helper loads maps to get dimensions.
    # Read the already selected PBS connection without changing live state.
    directions = {"South"=>2,"West"=>4,"East"=>6,"North"=>8}
    sides = File.readlines("PBS/map_connections_kanto.txt").filter_map do |line|
      parts = line.split("#",2)[0].to_s.strip.split(",").map(&:strip)
      next unless parts.size==6
      next parts[1] if parts[0].to_i==route && parts[3].to_i==dest
      next parts[4] if parts[3].to_i==route && parts[0].to_i==dest
    end
    require!(sides.size==1,"#{label} seam side was not unique")
    seam_dir = require!(directions[sides.first],"#{label} seam side is invalid")
    require!($game_map.map_id==route && [$game_player.x,$game_player.y]==from,
             "route planner changed the live departure point")
    previous = $scene
    scene = Scene_Map.new
    live = false
    begin
      $scene = scene
      scene.send(:createSpritesets)
      live = true
      route_steps = steps + [[seam_dir,landing]]
      route_steps.each_with_index do |(direction,wanted),index|
        target_map = index==steps.size ? dest : route
        source = [$game_player.x,$game_player.y]
        require!($game_player.passable?(*source,direction),"#{label} input unexpectedly blocked")
        # As in the single-seam helper, start the controlled replay without
        # a stale encounter flag. Do not change any map, event, or coordinates.
        previous_encounter = $game_temp.encounter_triggered
        $game_temp.encounter_triggered = false if index==0 && label=="ROUTE3_EXTERIOR"
        $game_player.move_generic(direction,true)
        next_xy = [$game_player.x,$game_player.y]
        require!(next_xy!=source || $game_map.map_id!=route || $game_player.jumping?,
                 "#{label} input #{index} did not start; source=#{source.inspect}, dir=#{direction}, wanted=#{wanted.inspect}, encounter_before=#{previous_encounter}, interpreter=#{pbMapInterpreterRunning?}")
        live_field = label=="ROUTE3_EXTERIOR" || label.start_with?("ROUTE4_","ROUTE1_")
        route_trace("INPUT_#{index}") if label=="ROUTE3_EXTERIOR"
        route_trace("MOON_OUTSIDE_INPUT_#{index}") if label=="ROUTE4_CERULEAN"
        deadline = System.uptime+(live_field ? 8 : 4)
        frames = 0
        loop do
          Graphics.update
          if live_field
            Input.update
            route_trace("FIRST_UPDATE_BEGIN") if index==0 && frames==0
            scene.miniupdate
            route_trace("FIRST_UPDATE_END") if index==0 && frames==0
            frames+=1
            require!($scene.equal?(scene),"#{label} field scene switched at step #{index}")
          else
            $game_player.update
            $game_map.update
          end
          break if $game_map.map_id==target_map && !$game_player.moving? && !$game_player.jumping?
          next if System.uptime<deadline
          # Report timers without altering engine state or completing a jump.
          timers = [:@move_timer,:@jump_timer,:@jump_time,:@jump_fraction,:@delta_t].map do |key|
            $game_player.instance_variable_get(key)
          end
          require!(false,"#{label} stalled at input #{index}; from=#{source.inspect}, dir=#{direction}, wanted=#{target_map}/#{wanted.inspect}, actual=#{$game_map.map_id}/#{[$game_player.x,$game_player.y].inspect}, frames=#{frames}, timers=#{timers.inspect}, interpreter=#{pbMapInterpreterRunning?}")
        end
        require!($game_map.map_id==target_map && [$game_player.x,$game_player.y]==wanted,
                 "#{label} continuous replay moved to a different position")
        route_trace("LANDED_#{index}") if label=="ROUTE3_EXTERIOR"
        route_trace("MOON_OUTSIDE_LANDED_#{index}") if label=="ROUTE4_CERULEAN"
      end
      File.write("Data/blue-kanto-stage02-#{label.downcase}-continuous.txt",
                 "KANTO_STAGE02_CURRENT_#{label}_CONTINUOUS_OK:#{steps.size}")
    ensure
      scene.send(:disposeSpritesets) if live
      $scene = previous
    end
  end

  def self.viridian_roundtrip(pallet,anchor)
    route,viridian = [9,10].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!(route && viridian && [pallet,route,viridian].uniq.size==3, "Route 1/Viridian not installed")
    # This corridor check starts after the starter; do not claim acceptance
    # of the Oak/Rival story sequence from this synthetic checkpoint.
    BlueKantoPilot.progress["pilot_starter"] = "BULBASAUR"
    require!(BlueKantoPilot.starter == :BULBASAUR, "controlled starter state not recorded")
    first = C.opening_crossings(pallet,C.opening_component(pallet,anchor),route)
    pair = nil
    first.each do |ab|
      bc = C.opening_crossings(route,C.opening_component(route,ab[1]),viridian).first
      if bc
        pair = [ab,bc]
        break
      end
    end
    ab,bc = require!(pair,"Pallet cannot reach Viridian through Route 1")
    puts "KANTO_STAGE02_ROUTE1_OUTBOUND"
    crossing(pallet,route,ab)
    walk_then_enter(route,ab[1],bc[0],viridian,bc[1],"ROUTE1",6,120)
    # Validate normal north gate before the parcel, then seed only the
    # already-tested story flag for Mart so the autorun cannot obscure doors.
    C.route2_gate_proof(viridian,bc[1],"current_age_before_parcel",false)
    old_delivered = BlueKantoPilot.progress["pilot_oak_parcel_delivered"]
    begin
      BlueKantoPilot.progress["pilot_oak_parcel_delivered"] = true
      confirm_interiors(10,bc[1],[[14,2,4],[15,3,3],[11,5,1],[12,4,1]],"VIRIDIAN")
    ensure
      BlueKantoPilot.progress["pilot_oak_parcel_delivered"] = old_delivered
    end
    route2_checkpoint(viridian,bc[1])
    puts "KANTO_STAGE02_ROUTE1_RETURN"
    crossing(viridian,route,bc.reverse)
    crossing(route,pallet,ab.reverse)
    ab[0]
  end

  # Separate from the route replay: seed only the start, party and a valid
  # respawn checkpoint; the battle results are generated by the actual engine.
  def self.boss_only
    STDOUT.sync=true
    SaveData.initialize_bootup_values
    require!(BlueRegionStart.request_initial("KANTO"),"cannot select published Kanto for boss QA")
    Game.start_new
    $game_system.encounter_disabled=true
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    BlueKantoPilot.progress["pilot_starter"] = "BULBASAUR"
    city,center = [10,11].map { |id| BlueKantoPilot.kanto_map_id(id) }
    $map_factory.setup(city)
    center_xy=$game_map.events.values.flat_map do |event|
      Array(event.list).filter_map do |op|
        op.parameters[2,2] if op.code==201 && op.parameters[0]==0 && op.parameters[1]==center
      end
    end.uniq
    checkpoint=require!(center_xy.size==1 && center_xy.first,"boss QA native Center landing not unique")
    $map_factory.setup(center)
    $game_player.moveto(*checkpoint)
    pbSetPokemonCenter
    previous = $scene
    scene = Scene_Map.new
    original_visuals = BattleCreationHelperMethods.method(:create_battle_scene)
    original_logger = PBDebug.method(:logonerr)
    original_animation = Object.instance_method(:pbBattleAnimation)
    original_standby = Object.instance_method(:pbSceneStandby)
    observed = []
    # Several installed production modules already prepend start_core.
    # Observe outside that chain; replacing the underlying method and
    # calling a bound prior top method would re-enter it recursively.
    observer = Module.new do
      define_method(:start_core) do |*args|
        result = super(*args)
        observed << [args,result]
        result
      end
    end
    TrainerBattle.singleton_class.prepend(observer)
    BattleCreationHelperMethods.define_singleton_method(:create_battle_scene) { RickBattleVisuals.new }
    test_preparation = Module.new do
      def prepare_battle(battle)
        result = super
        battle.controlPlayer = true
        battle.showAnims = false
        result
      end
    end
    BattleCreationHelperMethods.singleton_class.prepend(test_preparation)
    PBDebug.define_singleton_method(:logonerr) { |*_,&action| action.call }
    # Drop only intro/fade/visual stand-by in this unattended test. Keep
    # the real battle core, aftermath, blackout callback and Scene_Map.
    Object.send(:define_method,:pbBattleAnimation) do |*_,&action|
      previous_in_battle = $game_temp.in_battle
      $game_temp.in_battle = true
      begin
        action.call
      ensure
        $game_temp.in_battle = previous_in_battle
      end
    end
    Object.send(:define_method,:pbSceneStandby) { |&action| action.call }
    active_sprites=false
    relocate = lambda do |map,point|
      if active_sprites
        active_sprites=false
        scene.send(:disposeSpritesets)
      end
      $map_factory.setup(map)
      $game_player.moveto(*point)
      $scene=scene
      scene.send(:createSpritesets)
      active_sprites=true
    end
    baseline=BlueKantoPilot.progress
    require!(BlueRegions.local_achievements(baseline,"KANTO").empty?,"boss QA already had a badge")
    crystal=BlueRegions.crystal_total(baseline,0)
    [
      [28,7,:BLUE_KANTO_LEADER,"Brock","KANTO_028_007"],
      [38,19,:BLUE_KANTO_SUPERNERD,"Miguel","KANTO_038_019"]
    ].each do |role,id,type,name,key|
      map=BlueKantoPilot.kanto_map_id(role)
      $map_factory.setup(map)
      ev=require!($game_map.events[id],"#{name} event missing")
      call='BlueKantoPilot.battle(:'+type.to_s+', "'+name+'", "'+key+'")'
      require!(Array(ev.list).any? { |op| [355,655].include?(op.code) && op.parameters[0].to_s.include?(call) },
               "#{name} event callback not found")
      point=[[ev.x,ev.y+1],[ev.x-1,ev.y],[ev.x+1,ev.y],[ev.x,ev.y-1]].find { |x,y| $game_map.valid?(x,y) }
      require!(point,"#{name} has no bounded fixture position")
      relocate.call(map,point)
      weak=Pokemon.new(:MAGIKARP,5)
      weak.hp=1
      $player.party.replace([weak])
      before=observed.length
      require!(!BlueKantoPilot.battle(type,name,key),"#{name} loss recorded as a victory")
      require!(observed[before]==[[type,name,0],2] && observed.size==before+1 &&
               $game_map.map_id==center && [$game_player.x,$game_player.y]==checkpoint &&
               !BlueKantoPilot.progress.fetch("pilot_wins",[]).include?(key) &&
               !$game_self_switches[[map,id,"A"]],"#{name} loss and return did not match engine")
      if name=="Brock"
        require!(BlueRegions.local_achievements(BlueKantoPilot.progress,"KANTO").empty? &&
                 BlueRegions.crystal_total(BlueKantoPilot.progress,0)==crystal,"Brock loss awarded a prize")
      end
      relocate.call(map,point)
      champion=Pokemon.new(:KYOGRE,90)
      champion.learn_move(:SURF)
      $player.party.replace([champion])
      require!(BlueKantoPilot.battle(type,name,key),"#{name} actual rematch did not win")
      require!(observed[before+1]==[[type,name,0],1] && observed.size==before+2 &&
               BlueKantoPilot.sync_trainer_event(key,name,id) && $game_self_switches[[map,id,"A"]] &&
               BlueKantoPilot.progress.fetch("pilot_wins",[]).count(key)==1,
               "#{name} win did not persist in event state")
      if name=="Brock"
        require!(BlueRegions.local_achievements(BlueKantoPilot.progress,"KANTO")==["BOULDER"] &&
                 BlueRegions.crystal_total(BlueKantoPilot.progress,0)==crystal+1,"Brock prize was not granted once")
      end
      puts "KANTO_STAGE02_CURRENT_#{name.upcase}_NATIVE_BATTLE_LOSS_AND_WIN_OK"
    end
    require!(observed.size==4,"unexpected battle count")
    File.write("Data/blue-kanto-stage02-pallet-proof.txt","KANTO_STAGE02_CURRENT_BROCK_MIGUEL_ENGINES_OK")
  ensure
    scene.send(:disposeSpritesets) if active_sprites
  end

  def self.route_trace(tag)
    File.open("Data/blue-kanto-route-trace.txt","a") { |f| f.puts(tag) }
  end

  # The map still detects the trainer and executes its installed battle
  # command. Only the unattended player's choices and battle visuals are
  # automated, like the separate Brock/Miguel engine proof.
  def self.with_cave_battle_controls
    visuals = BattleCreationHelperMethods.method(:create_battle_scene)
    logger = PBDebug.method(:logonerr)
    anime = Object.instance_method(:pbBattleAnimation)
    standby = Object.instance_method(:pbSceneStandby)
    @cave_outcomes = []
    witness = Module.new do
      def start_core(*args)
        value = super
        KantoWalkingCurrent.record_cave_outcome(value)
        value
      end
    end
    TrainerBattle.singleton_class.prepend(witness)
    autoplay = Module.new do
      def prepare_battle(battle)
        result = super
        battle.controlPlayer = true
        battle.showAnims = false
        result
      end
    end
    BattleCreationHelperMethods.singleton_class.prepend(autoplay)
    BattleCreationHelperMethods.define_singleton_method(:create_battle_scene) { RickBattleVisuals.new }
    PBDebug.define_singleton_method(:logonerr) { |*_,&action| action.call }
    Object.send(:define_method,:pbBattleAnimation) do |*_,&action|
      previous = $game_temp.in_battle
      $game_temp.in_battle = true
      begin
        action.call
      ensure
        $game_temp.in_battle = previous
      end
    end
    Object.send(:define_method,:pbSceneStandby) { |&action| action.call }
    yield
  ensure
    BattleCreationHelperMethods.define_singleton_method(:create_battle_scene,visuals) if visuals
    PBDebug.define_singleton_method(:logonerr,logger) if logger
    Object.send(:define_method,:pbBattleAnimation,anime) if anime
    Object.send(:define_method,:pbSceneStandby,standby) if standby
    Object.send(:private,:pbBattleAnimation,:pbSceneStandby) if anime && standby
    witness.send(:remove_method,:start_core) if witness
    autoplay.send(:remove_method,:prepare_battle) if autoplay
  end

  def self.record_cave_outcome(outcome)
    @cave_outcomes << outcome
    route_trace("MOON_TRAINER_NATIVE_OUTCOME_#{Integer(outcome)}")
  end

  def self.service_cave_sight_trainer(scene,label,trace)
    trainer = $game_map.events.values.find do |event|
      event.starting && Array(event.list).any? { |op| op.code==355 && op.parameters[0].to_s.include?("pbTrainerIntro") }
    end
    return unless trainer
    route_trace("#{label}_TRAINER_START_#{trainer.id}")
    before = @cave_outcomes.length
    deadline = System.uptime+40
    trace.enable if trace
    begin
      # Run the queued sight event on the tile where it fired, not after
      # walking ahead and potentially breaking the trainer's approach.
      loop do
        Graphics.update
        Input.update
        scene.update
        break unless trainer.starting || pbMapInterpreter.running?
        require!(System.uptime<deadline,"#{label} native trainer event did not finish")
      end
    ensure
      trace.disable if trace
    end
    require!(@cave_outcomes[before...@cave_outcomes.length]==[1],
             "#{label} queued trainer did not finish one real battle with a win")
    route_trace("#{label}_TRAINER_FINISHED_#{trainer.id}")
  end

  def self.walk_native_door(from,anchor,door,target,landing,label,allow_blank_through: false)
    require!($game_map.map_id==from && [$game_player.x,$game_player.y]==anchor,
             "#{label} starts at an unexpected landing")
    # Capture the map and facing from the live Route 3 seam. A BFS uses
    # native collision; only the replay demonstrates moving to the entrance.
    delta={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    home_door=label.start_with?("HOME_")
    facing=$game_player.direction
    approaches=delta.filter_map do |d,(dx,dy)|
      point=[door.x-dx,door.y-dy]
      next unless $game_map.valid?(*point)
      path=plan_route1_walk(anchor,point,false,allow_blank_through: allow_blank_through)
      next unless path
      passable=true
      if home_door
        begin
          $game_player.moveto(*point)
          passable=$game_player.passable?(*point,d)
        ensure
          $game_player.moveto(*anchor)
          $game_player.direction=facing
        end
      end
      [path,d,passable]
    end
    path,d,_=require!(approaches.min_by { |list,_,passable| [passable ? 0 : 1,list.length] },
                      "no walkable approach to #{label}")
    route_trace("#{label}_PATH_#{path.size}")
    walked=0
    previous=$scene
    scene=Scene_Map.new
    live=false
    trace=nil
    probe=nil
    begin
      $scene=scene
      scene.send(:createSpritesets)
      live=true
      if label!="MOON"
        seen_commands=[]
        trace=TracePoint.new(:call) do |tp|
          next unless [:execute_command,:command_201,:command_355].include?(tp.method_id)
          owner=tp.self
          event_id=owner.instance_variable_get(:@event_id)
          list=owner.instance_variable_get(:@list)
          index=owner.instance_variable_get(:@index)
          cmd=list.is_a?(Array) && index.is_a?(Integer) ? list[index] : nil
          next unless event_id.is_a?(Integer) && event_id>=0 && cmd.respond_to?(:code)
          tag="#{label}_E#{event_id}_I#{index}_CMD#{cmd.code}"
          next if seen_commands.include?(tag) || seen_commands.length>=20
          seen_commands << tag
          route_trace(tag)
          if cmd.code==355
            source=cmd.parameters[0].to_s
            names=source.scan(/\b(?:pb[A-Za-z0-9_]+|Blue[A-Za-z0-9_]+)(?:\.[a-zA-Z0-9_]+)?/).uniq.first(4)
            names.each { |name| route_trace("#{label}_SCRIPT_#{name.upcase.tr('.', '_')[0,36]}") }
          end
        end
        trace.enable
        main=Thread.current
        probe=Thread.new do
          4.times do |i|
            sleep 14
            locations=Array(main.backtrace_locations)
            labels=locations.first(8).map { |loc| loc.base_label.to_s.upcase.gsub(/[^A-Z0-9_]/,"_")[0,24] }
            labels.uniq.each { |name| route_trace("#{label}_SAMPLE#{i}_#{name}") unless name.empty? }
          end
        end
        # Give the real scene one frame on arrival, before walking across
        # the floor. The frame lets an entry autorun run at its real anchor.
        route_trace("#{label}_ENTRY_FRAME_BEGIN")
        scene.update
        trace.disable
        route_trace("#{label}_ENTRY_FRAME_END")
        require!($game_map.map_id==from && [$game_player.x,$game_player.y]==anchor,
                 "#{label} floor entry event changed the anchor")
      end
      walk_path=lambda do |steps|
        steps.each_with_index do |(direction,point),i|
          $game_player.move_generic(direction,true)
          until_frame=System.uptime+5
          loop do
            Graphics.update
            Input.update
            scene.miniupdate
            break unless $game_player.moving? || $game_player.jumping?
            require!(System.uptime<until_frame,"#{label} movement stalled at #{i}")
          end
          service_cave_sight_trainer(scene,label,trace) if @cave_outcomes && label!="MOON"
          require!($game_map.map_id==from && [$game_player.x,$game_player.y]==point,
                   "#{label} replay landed off-path at #{i}")
        end
        walked+=steps.length
      end
      settled_step=lambda do |direction|
        route_trace("#{label}_DOOR_STEP")
        $game_player.move_generic(direction,true)
        route_trace("#{label}_MOVE_RETURNED")
        if label!="MOON"
          motion_deadline=System.uptime+5
          while $game_player.moving? || $game_player.jumping?
            Graphics.update
            Input.update
            scene.miniupdate
            require!(System.uptime<motion_deadline,"#{label} stair step did not settle")
          end
          route_trace("#{label}_MOTION_SETTLED")
        end
      end
      if home_door
        ordered=approaches.sort_by { |list,_,passable| [passable ? 0 : 1,list.length] }
        route_trace("#{label}_APPROACHES_#{ordered.length}")
        native_contact=lambda do |dir|
          source=[$game_player.x,$game_player.y]
          passable=$game_player.passable?(*source,dir)
          route_trace("#{label}_BEFORE_X#{source[0]}_Y#{source[1]}_P#{passable ? 1 : 0}_F#{$game_player.instance_variable_get(:@move_route_forcing) ? 1 : 0}_A#{dir}")
          require!(!door.starting,"#{label} native touch was already queued before input")
          settled_step.call(dir)
          actual=[$game_player.x,$game_player.y]
          route_trace("#{label}_AFTER_X#{actual[0]}_Y#{actual[1]}_Q#{door.starting ? 1 : 0}")
          require!($game_map.map_id==from,"#{label} map changed before original transfer was witnessed")
          actual==[door.x,door.y] || (actual==source && door.starting)
        end
        contact=ordered.each_with_index.any? do |(first_path,dir,_),i|
          dx,dy=delta.fetch(dir)
          point=[door.x-dx,door.y-dy]
          steps=i==0 ? first_path : plan_route1_walk([$game_player.x,$game_player.y],point,false,allow_blank_through: allow_blank_through)
          next false unless steps
          walk_path.call(steps)
          native_contact.call(dir)
        end
        # If the return stair faces the transfer's arrival tile, also try
        # actual walking away and stepping back before judging the contact.
        if !contact && path.empty?
          dx,dy=delta.fetch(d)
          point=[door.x-dx,door.y-dy]
          here=[$game_player.x,$game_player.y]
          detour=delta.values.filter_map do |ox,oy|
            cell=[point[0]+ox,point[1]+oy]
            next if cell==[door.x,door.y] || !$game_map.valid?(*cell)
            next if $game_map.events.values.any? { |e| [e.x,e.y]==cell }
            steps=plan_route1_walk(here,cell,false,allow_blank_through: allow_blank_through)
            next unless steps && !steps.empty?
            [steps,cell]
          end.min_by { |steps,_| steps.length }
          if detour
            steps,cell=detour
            back=plan_route1_walk(cell,point,false,allow_blank_through: allow_blank_through)
            # Collision probes use their source coordinate; restore the live
            # point before starting the measured voluntary walking.
            $game_player.moveto(*here)
            if back
              route_trace("#{label}_WALK_AWAY_AND_RETURN")
              walk_path.call(steps)
              walk_path.call(back)
              contact=native_contact.call(d)
            end
          end
        end
        require!(contact,"#{label} no original Player Touch after all reachable live approaches")
      else
        walk_path.call(path)
        route_trace("#{label}_EVENT_#{door.id}_X#{door.x}_Y#{door.y}_D#{d}")
        settled_step.call(d)
        if label!="MOON"
          require!($game_map.map_id==from && [$game_player.x,$game_player.y]==[door.x,door.y],
                   "#{label} stair tile was not reached by the native step")
        end
      end
      until_gate=System.uptime+10
      gate_frames=0
      reported_forcing=false
      trace.enable if trace
      begin
        loop do
          route_trace("#{label}_GRAPHICS_BEGIN") if gate_frames==0
          Graphics.update
          Input.update
          route_trace("#{label}_SCENE_BEGIN") if gate_frames==0
          scene.update
          route_trace("#{label}_SCENE_END") if gate_frames==0
          gate_frames+=1
          if $game_map.map_id==target && [$game_player.x,$game_player.y]==landing &&
             !$game_player.moving? && !$game_player.jumping?
            # Pallet stairs issue a native Set Move Route after Transfer Player.
            # Keep this scene alive until the original route releases control.
            forcing=home_door && $game_player.instance_variable_get(:@move_route_forcing)
            route_trace("#{label}_LANDING_ROUTE_FORCED") if forcing && !reported_forcing
            reported_forcing=true if forcing
            break unless forcing
          end
          require!(System.uptime<until_gate,"#{label} did not transfer through the native scene")
        end
      end
      if home_door
        require!(seen_commands.any? { |tag| tag.start_with?("#{label}_E#{door.id}_I") && tag.end_with?("_CMD201") },
                 "#{label} landed without receipt from original native transfer")
      end
      route_trace("#{label}_DOOR_LANDED")
      require!([$game_player.x,$game_player.y]==landing,"#{label} landing mismatch")
    ensure
      trace.disable if trace
      probe.kill if probe&.alive?
      scene.send(:disposeSpritesets) if live
      $scene=previous
    end
    walked
  end

  def self.cave_stair(from,start,target,label)
    exits=$game_map.events.values.filter_map do |ev|
      next unless ev.trigger==1
      tr=Array(ev.list).find { |op| op.code==201 && op.parameters[0]==0 && op.parameters[1]==target }
      next unless tr
      yx=tr.parameters[2,2]
      steps=[[0,1],[-1,0],[1,0],[0,-1]].filter_map do |dx,dy|
        point=[ev.x-dx,ev.y-dy]
        next unless $game_map.valid?(*point)
        plan_route1_walk(start,point,false)&.size
      end
      [steps.min,ev.id,ev,yx] unless steps.empty?
    end
    _,_,door,landing=require!(exits.min_by { |len,id,_,_| [len,id] },"no reachable stair for #{label}")
    steps=walk_native_door(from,start,door,target,landing,label)
    [steps,landing]
  end

  def self.cave_pose(event,anchor,label,required=true)
    require!(event,"#{label} expected event is missing") if required
    return nil unless event
    vectors={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    poses=vectors.flat_map do |direction,(dx,dy)|
      next [] if event.respond_to?(:erased) && event.erased
      edge=[event.x-dx,event.y-dy]
      next [] unless $game_map.valid?(*edge)
      cells=[edge]
      cells << [edge[0]-dx,edge[1]-dy] if $game_map.counter?(*edge)
      cells.filter_map do |cell|
        next unless $game_map.valid?(*cell)
        path=plan_route1_walk(anchor,cell,false)
        [path,cell,direction] if path
      end
    end
    pose=poses.min_by { |path,_,_| path.length }
    required ? require!(pose,"#{label} has no walkable interaction approach from the actual B2F landing") : pose
  end

  def self.take_dome_via_native_action(scene,map,dome,helix)
    state=BlueKantoPilot.progress
    require!(state.fetch("pilot_wins",[]).include?("KANTO_038_019"),
             "Miguel's real victory was not recorded before selecting a fossil")
    require!(!state["pilot_mt_moon_fossil"] && dome && helix && dome.trigger==0,
             "fossil selection does not start at the original action page")
    d0=$bag.quantity(:DOMEFOSSIL)
    h0=$bag.quantity(:HELIXFOSSIL)
    require!(!dome.starting && !pbMapInterpreter.running?,"fossil action already queued unexpectedly")
    # Use the same facing/counter action check as the field's Use button.
    # It must queue the exact reachable prop; no scripted grant.
    $game_player.send(:check_event_trigger_there,[0])
    require!(dome.starting && !helix.starting,"the native action did not target Dome exclusively")
    route_trace("MOON_ROOM_DOME_ACTION_QUEUED")
    deadline=System.uptime+20
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless dome.starting || pbMapInterpreter.running?
      require!(System.uptime<deadline,"native Dome action did not finish")
    end
    require!($game_map.map_id==map && $bag.quantity(:DOMEFOSSIL)==d0+1 &&
             $bag.quantity(:HELIXFOSSIL)==h0 &&
             BlueKantoPilot.progress["pilot_mt_moon_fossil"]=="DOMEFOSSIL" &&
             [dome,helix].all? { |ev| $game_self_switches[[map,ev.id,"A"]] },
             "native fossil action did not grant one Dome and retire both props")
    $game_map.refresh
    route_trace("MOON_ROOM_DOME_NATIVE_EXCLUSIVE_OK")
  end

  def self.walk_cave_witnesses(map,anchor)
    require!($game_map.map_id==map && [$game_player.x,$game_player.y]==anchor,
             "fossil room replay must use the live second stair landing")
    # Check each branch from this actual landing before investing in a
    # longer replay. There are disconnected arrival rooms on this map.
    find_fossil=lambda { |name| $game_map.events.values.find { |ev| ev.name==name } }
    candidates=[
      ["MIGUEL",lambda { $game_map.events[19] }],
      ["HELIX",lambda { find_fossil.call("Kanto Helix Fossil") }],
      ["DOME",lambda { find_fossil.call("Kanto Dome Fossil") }]
    ]
    candidates.each { |label,find| cave_pose(find.call,anchor,label) }
    original=$scene
    scene=Scene_Map.new
    active=false
    lengths=[]
    begin
      $scene=scene
      scene.send(:createSpritesets)
      active=true
      candidates.each do |label,find|
        start=[$game_player.x,$game_player.y]
        path,pose,dir=cave_pose(find.call,start,label)
        route_trace("MOON_ROOM_#{label}_PATH_#{path.length}")
        path.each_with_index do |(direction,point),i|
          $game_player.move_generic(direction,true)
          deadline=System.uptime+5
          loop do
            Graphics.update
            Input.update
            scene.miniupdate
            break unless $game_player.moving? || $game_player.jumping?
            require!(System.uptime<deadline,"#{label} approach movement stalled at #{i}")
          end
          service_cave_sight_trainer(scene,"MOON_ROOM",nil)
          require!($game_map.map_id==map && [$game_player.x,$game_player.y]==point,
                   "#{label} approach replay landed off path at #{i}")
        end
        # Verify the pose orientation on the already reached tile. No event
        # start/interaction here: only the access path is under test.
        $game_player.direction = dir
        require!([$game_player.x,$game_player.y]==pose && $game_player.direction==dir,
                 "#{label} reachable approach was not reproduced")
        route_trace("MOON_ROOM_#{label}_WITNESS")
        lengths << path.length
      end
      take_dome_via_native_action(scene,map,candidates.last[1].call,candidates[1][1].call)
    ensure
      scene.send(:disposeSpritesets) if active
      $scene=original
    end
    lengths
  end

  def self.route_three_only
    route_trace("ENTER")
    STDOUT.sync=true
    SaveData.initialize_bootup_values
    require!(BlueRegionStart.request_initial("KANTO"),"cannot start isolated Route 3 fixture")
    Game.start_new
    route_trace("NEW_GAME")
    $game_system.encounter_disabled=true
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    state=BlueKantoPilot.progress
    state["pilot_starter"]="BULBASAUR"
    # The independent battle workflow verifies how Boulder is awarded. This
    # short movement case starts after victory, on a fresh throwaway save.
    require!(BlueRegions.award(state,"KANTO","BOULDER"),"cannot seed the post-Brock fixture")
    pewter,route3,route4=[25,32,33].map { |role| BlueKantoPilot.kanto_map_id(role) }
    require!([pewter,route3,route4].all? && [pewter,route3,route4].uniq.length==3,"missing route identities")
    landing=[0,10]
    entry=C.opening_seams(pewter,route3)[2].find { |_,point| point==landing }
    require!(entry,"published Route 3 west entry changed")
    route_trace("WEST_SEAM_FOUND")
    exit_pair=C.opening_crossings(route3,C.opening_component(route3,landing),route4).first
    require!(exit_pair,"published Route 3 east connection unavailable")
    route_trace("EAST_SEAM_FOUND")
    moon,b1,b2=[36,37,38].map { |role| BlueKantoPilot.kanto_map_id(role) }
    require!([moon,b1,b2].all? && [moon,b1,b2].uniq.size==3,"cave floor IDs are not distinct")
    # This read-only topology probe runs before the native R3 seam. Its
    # simulated positions are not counted; all picked doors are replayed below.
    corridor=C.moon_path(moon,[24,41],b2,[moon,b1,b2]) do |arrive,_|
      props=["Kanto Helix Fossil","Kanto Dome Fossil"].map do |name|
        $game_map.events.values.find { |ev| ev.name==name }
      end
      ok=([$game_map.events[19]]+props).all? { |ev| cave_pose(ev,arrive,"CAVE_PLAN",false) }
      route_trace("MOON_ROOM_PLAN_X#{arrive[0]}_Y#{arrive[1]}_#{ok ? 'OK' : 'NO'}")
      ok
    end
    require!(corridor && (2..8).cover?(corridor.length),
             "no cave stair corridor reaches Miguel and both fossils")
    cerulean=BlueKantoPilot.kanto_map_id(39)
    exit_room=BlueKantoPilot.kanto_map_id(34)
    require!(cerulean && exit_room,"cave exit or city map role is absent")
    # Do not let topology planning issue move_generic on the live
    # player. Stop the helper at Route 4, before its ledge jump probes.
    onward=C.moon_path(b1,[38,8],route4,[b1,moon,exit_room,route4])
    require!(onward && (1..7).cover?(onward.length) && onward.last["to_map"]==route4,
             "no cave exit to Route 4")
    outside=onward.last["to_xy"]
    _,dir,pairs=C.opening_seams(route4,cerulean)
    $map_factory.setup(route4)
    possible=pairs.filter_map do |edge,arrival|
      path=plan_route1_walk(outside,edge,false,allow_native_ledges: true)
      next unless path
      $game_player.moveto(*edge)
      facing=$map_factory.getFacingTile(dir,$game_player)
      next unless facing==[cerulean,*arrival] && $game_player.passable?(*edge,dir)
      [path.length,edge,arrival]
    end
    _,edge,arrival=require!(possible.min_by { |distance,x,y| [distance,x,y] },
                            "no collision-valid Route 4 seam candidate")
    onward << {"kind"=>"native_seam","from_map"=>route4,"from_xy"=>edge,
               "to_map"=>cerulean,"to_xy"=>arrival}
    route_trace("MOON_OUTSIDE_PLAN_#{onward.length}")
    require!(!$game_player.jumping? && !$game_player.moving?,
             "non-moving topology check left unexpected movement")
    route_trace("MOON_OUTSIDE_NONMOVING_PLAN")
    crossing(pewter,route3,entry)
    route_trace("WEST_SEAM_CROSSED")
    require!(!$game_player.jumping? && !$game_player.moving?,"initial route crossing did not settle")
    # Prove real frame advancement without injecting coordinates or clearing
    # movement/jump timers after the seam.
    walk_then_enter(route3,landing,exit_pair[0],route4,exit_pair[1],"ROUTE3_EXTERIOR",4,200)
    route_trace("MOON_PLAN_BEGIN")
    return_anchor=exit_pair[1]
    door=require!($game_map.events[5],"Mount Moon west entrance event absent")
    expected=Array(door.list).find { |op| op.code==201 && op.parameters[0]==0 && op.parameters[1]==moon }
    require!(door.trigger==1 && expected &&
             expected.parameters[2,2]==[24,41],"published Mount Moon entrance changed")
    path=walk_native_door(route4,return_anchor,door,moon,[24,41],"MOON")
    File.write("Data/blue-kanto-stage02-moon-entry.txt","KANTO_STAGE02_CURRENT_ROUTE4_MOON_NATIVE_OK:#{path}")
    # Disposable post-Brock path fixture. No bypassed trainer outcomes.
    champion=Pokemon.new(:KYOGRE,90)
    champion.learn_move(:SURF)
    $player.party.replace([champion])
    with_cave_battle_controls do
      arrive=[24,41]
      lengths=corridor.each_with_index.map do |leg,i|
        label="MOON_B#{i+1}"
        require!(leg["kind"]=="touch_transfer" && leg["from_map"]==$game_map.map_id,
                 "#{label} planned cave leg was not a native touch transfer")
        stair=require!($game_map.events[leg["event_id"]],"#{label} selected stair was missing")
        require!([1,2].include?(stair.trigger) && [stair.x,stair.y]==leg["from_xy"] &&
                 C.north_transfer!(stair,leg["to_map"])==leg["to_xy"],
                 "#{label} runtime stair differed from planned transfer")
        n=walk_native_door(leg["from_map"],arrive,stair,leg["to_map"],leg["to_xy"],label)
        arrive=leg["to_xy"]
        n
      end
      File.write("Data/blue-kanto-stage02-moon-floors.txt","KANTO_STAGE02_CURRENT_MOON_FLOORS_NATIVE_OK:#{lengths.join('+')}")
      steps=walk_cave_witnesses(b2,arrive)
      File.write("Data/blue-kanto-stage02-moon-room.txt","KANTO_STAGE02_CURRENT_MOON_ROOM_WALK_OK:#{steps.join('+')}")
      start=[$game_player.x,$game_player.y]
      exit_door=require!($game_map.events[2],"the authored B2F exit staircase is missing")
      require!([1,2].include?(exit_door.trigger) && C.north_transfer!(exit_door,b1)==[38,8],
               "the authored B2F exit changed")
      length=walk_native_door(b2,start,exit_door,b1,[38,8],"MOON_EXIT",allow_blank_through: true)
      require!(BlueKantoPilot.progress["pilot_mt_moon_fossil"]=="DOMEFOSSIL",
               "native exit lost the chosen fossil")
      File.write("Data/blue-kanto-stage02-moon-exit.txt","KANTO_STAGE02_CURRENT_DOME_AND_B2_EXIT_OK:#{length}")
      arrive=[38,8]
      onward.each_with_index do |leg,i|
        label="MOON_ONWARD_#{i+1}"
        require!($game_map.map_id==leg["from_map"] && [$game_player.x,$game_player.y]==arrive,
                 "#{label} lost previous native landing")
        if leg["kind"]=="touch_transfer"
          gate=require!($game_map.events[leg["event_id"]],"#{label} native exit event absent")
          require!([1,2].include?(gate.trigger) && [gate.x,gate.y]==leg["from_xy"] &&
                   C.north_transfer!(gate,leg["to_map"])==leg["to_xy"],"#{label} native exit event changed")
          walk_native_door(leg["from_map"],arrive,gate,leg["to_map"],leg["to_xy"],label,allow_blank_through: true)
        else
          require!(leg["kind"]=="native_seam" && leg["from_map"]==route4 && leg["to_map"]==cerulean,
                   "#{label} unexpected connection in Cave exit graph")
          walk_then_enter(route4,arrive,leg["from_xy"],cerulean,leg["to_xy"],
                          "ROUTE4_CERULEAN",0,240,allow_native_ledges: true)
        end
        arrive=leg["to_xy"]
        route_trace("#{label}_LANDED")
      end
      require!($game_map.map_id==cerulean && $bag.quantity(:DOMEFOSSIL)==1 &&
               $bag.quantity(:HELIXFOSSIL)==0,"Cerulean native arrival did not preserve the chosen fossil")
      File.write("Data/blue-kanto-stage02-cerulean-arrival.txt","KANTO_STAGE02_CURRENT_MOON_TO_CERULEAN_OK:#{onward.length}")
      seam_leg=onward.last
      border=seam_leg.fetch("from_xy")
      walk_then_enter(cerulean,arrive,arrive,route4,border,"ROUTE4_REVERSE",0,0)
      route_trace("MOON_OUTSIDE_RETURN_LANDED")
      walk_then_enter(route4,border,border,cerulean,arrive,"ROUTE4_REENTRY",0,0)
      route_trace("MOON_OUTSIDE_REENTRY_LANDED")
      require!($game_map.map_id==cerulean && [$game_player.x,$game_player.y]==arrive &&
               !$game_player.jumping? && !$game_player.moving?,
               "native roundtrip did not settle at Cerulean landing")
      slot="Kanto Stage02 Cerulean Native Roundtrip"
      require!(Game.save(slot) && File.file?(SaveData.get_full_path(slot)),
               "Cerulean native route save did not write")
      File.write("Data/blue-kanto-stage02-cerulean-save-position.txt",
                 [cerulean,*arrive,$game_player.direction].join(","))
      route_trace("MOON_OUTSIDE_SAVE_WRITTEN")
    end
    puts "KANTO_STAGE02_CURRENT_MOON_NATIVE_TRAINER_WINS:#{@cave_outcomes.count(1)}"
    File.write("Data/blue-kanto-stage02-pallet-proof.txt","KANTO_STAGE02_CURRENT_ROUTE3_FRESH_FIELD_OK")
  end

  def self.pallet_live_home_doors(corridor: false)
    SaveData.initialize_bootup_values
    require!(BlueRegionStart.request_initial("KANTO"),"cannot start disposable Pallet home test")
    Game.start_new
    $game_system.encounter_disabled=true
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    pallet,lab,home,rival=[5,6,7,8].map { |role| BlueKantoPilot.kanto_map_id(role) }
    require!([pallet,lab,home,rival].all? && [pallet,lab,home,rival].uniq.size==4 &&
             $game_map.map_id==home && [$game_player.x,$game_player.y]==[25,7],
             "published Pallet start is not upstairs at its actual spawn")
    require!(BlueKantoPilot.progress["pilot_profile_pending"],"fresh game omitted the real profile event")
    original_profile=Object.instance_method(:pbCharacterSelect)
    selection_count=0
    # Replace only interactive avatar input. Let the original upstairs event
    # invoke choose_profile and commit its real state and sprite changes.
    Object.send(:define_method,:pbCharacterSelect) { |*args| selection_count+=1; nil }
    route_trace("HOME_REAL_NATIVE_SPAWN")
    arrive=[$game_player.x,$game_player.y]
    legs=[
      [home,4,home,[9,2],"HOME_STAIRS_DOWN"],
      [home,3,home,[29,2],"HOME_STAIRS_UP"],
      [home,4,home,[9,2],"HOME_STAIRS_DOWN_AGAIN"],
      [home,1,pallet,nil,"HOME_EXIT_FIRST"],
      [pallet,1,home,nil,"HOME_ENTRY"],
      [home,1,pallet,nil,"HOME_EXIT"],
      [pallet,2,rival,nil,"HOME_RIVAL_ENTRY"],
      [rival,1,pallet,nil,"HOME_RIVAL_EXIT"],
      [pallet,3,lab,nil,"HOME_LAB_ENTRY"],
      [lab,1,pallet,nil,"HOME_LAB_EXIT"]
    ]
    legs=[legs[0],legs[3]] if corridor
    steps=legs.map do |from,id,target,expected,label|
      require!($game_map.map_id==from && [$game_player.x,$game_player.y]==arrive,
               "#{label} did not start from the prior real landing")
      event=require!($game_map.events[id],"#{label} original door missing")
      landing=C.north_transfer!(event,target)
      require!(event.trigger==1 && (!expected || landing==expected),
               "#{label} original Player Touch transfer changed")
      n=walk_native_door(from,arrive,event,target,landing,label)
      if label=="HOME_STAIRS_DOWN"
        require!(selection_count==1 && !BlueKantoPilot.progress["pilot_profile_pending"] &&
                 !$game_player.transparent,"original profile event did not complete before movement")
        route_trace("HOME_PROFILE_NATIVE_HANDLER_OK")
      end
      arrive=landing
      n
    end
    require!($game_map.map_id==pallet && [$game_player.x,$game_player.y]==arrive,
             "Pallet home/door run did not end on the final exterior landing")
    if corridor
      route_trace("HOME_EXIT_REACHED_PALLET")
      walk_pallet_to_viridian(pallet,arrive)
    else
      File.write("Data/blue-kanto-stage02-pallet-proof.txt",
                 "KANTO_STAGE02_CURRENT_PALLET_STAIR_DOORS_NATIVE_OK:#{steps.join('+')}")
    end
  ensure
    Object.send(:define_method,:pbCharacterSelect,original_profile) if original_profile
  end

  def self.pallet_exterior_corridor
    SaveData.initialize_bootup_values
    require!(BlueRegionStart.request_initial("KANTO"),"cannot start disposable exterior checkpoint")
    Game.start_new
    $game_system.encounter_disabled=true
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    pallet,home=[5,7].map { |role| BlueKantoPilot.kanto_map_id(role) }
    require!(pallet && home && $game_map.map_id==home,"current Kanto start has an unexpected map")
    exit_event=require!($game_map.events[1],"original home exit is absent")
    anchor=C.north_transfer!(exit_event,pallet)
    # Staged exterior checkpoint: read the real arrival location without
    # claiming the door worked or skipping inputs within the measured path.
    $map_factory.setup(pallet)
    $game_player.moveto(*anchor)
    route_trace("ROUTE1_SYNTHETIC_EXTERIOR_CHECKPOINT")
    walk_pallet_to_viridian(pallet,anchor)
  end

  def self.walk_pallet_to_viridian(pallet,anchor)
    route,viridian=[9,10].map { |role| BlueKantoPilot.kanto_map_id(role) }
    require!(route && viridian && [pallet,route,viridian].uniq.size==3,"opening corridor not installed")
    # This disposable movement checkpoint is after starter choice; it
    # does not assert that the original Oak/Rival sequence was played.
    BlueKantoPilot.progress["pilot_starter"]="BULBASAUR"
    $player.party.replace([Pokemon.new(:BULBASAUR,5)])
    first=C.opening_crossings(pallet,C.opening_component(pallet,anchor),route)
    pair=nil
    first.each do |ab|
      bc=C.opening_crossings(route,C.opening_component(route,ab[1]),viridian).first
      next unless bc
      pair=[ab,bc]
      break
    end
    ab,bc=require!(pair,"no planned two-seam route from the actual Pallet doorway")
    # The planner only selects candidate endpoints. Rebind to the observed
    # doorway before measured movement and run both boundary inputs in-game.
    $map_factory.setup(pallet)
    $game_player.moveto(*anchor)
    walk_then_enter(pallet,anchor,ab[0],route,ab[1],"ROUTE1_PALLET_OUT",1,100)
    walk_then_enter(route,ab[1],bc[0],viridian,bc[1],"ROUTE1_NATIVE_WALK",6,120)
    require!($game_map.map_id==viridian && [$game_player.x,$game_player.y]==bc[1],
             "did not arrive in Viridian from the Route 1 seam")
    paths=%w[route1_pallet_out route1_native_walk].map do |leg|
      File.read("Data/blue-kanto-stage02-#{leg}-continuous.txt").split(":").last.to_i
    end
    require!(paths.all?(&:positive?),"native walk receipts are missing")
    File.write("Data/blue-kanto-stage02-pallet-proof.txt",
               "KANTO_STAGE02_CURRENT_PALLET_VIRIDIAN_WALK_NATIVE_OK:#{paths.join('+')}")
  end

  def self.reopen_cerulean_roundtrip
    SaveData.initialize_bootup_values
    marker="Data/blue-kanto-stage02-cerulean-save-position.txt"
    expected=File.read(marker).split(",").map { |part| Integer(part,10) }
    require!(expected.length==4 && [2,4,6,8].include?(expected[3]),"missing verified Cerulean landing record")
    C.reload_native_slot(SaveData.get_full_path("Kanto Stage02 Cerulean Native Roundtrip"))
    state=BlueKantoPilot.progress
    require!(BlueKantoPilot.kanto_map_id(39)==expected.first &&
             [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==expected &&
             $bag.quantity(:DOMEFOSSIL)==1 && $bag.quantity(:HELIXFOSSIL)==0 &&
             state["pilot_mt_moon_fossil"]=="DOMEFOSSIL" &&
             state.fetch("pilot_wins",[]).include?("KANTO_038_019"),
             "fresh process reloaded different position or fossil/battle state")
    File.write("Data/blue-kanto-stage02-cerulean-reopened.txt","KANTO_STAGE02_CURRENT_CERULEAN_ROUNDTRIP_REOPEN_OK")
  end

  def self.run
    puts "KANTO_STAGE02_INIT"
    SaveData.initialize_bootup_values
    spawn = BlueRegionStart.kanto_spawn
    require!(BlueRegionStart.kanto_compact_maps(spawn)&.size == 182,"published Kanto map registry not ready")
    require!(BlueRegionStart.request_initial("KANTO"),"cannot select published Kanto")
    puts "KANTO_STAGE02_NEW_GAME"
    Game.start_new
    require!(BlueKantoPilot.kanto_current?,"native start did not enter Kanto")
    $game_system.encounter_disabled = true
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    pallet, lab, home, rival = [5,6,7,8].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!([pallet,lab,home,rival].all?,"Pallet map identities absent")
    require!($game_map.map_id==home,"ordinary regional new game did not land in player home")
    start = [$game_player.x,$game_player.y]
    puts "KANTO_STAGE02_CONTROLLED_STEP"
    row = KantoWalkCheck.walk_one([home,*start,2],"Pallet home current build",true)
    require!(row[4]=="native_step_verified","no current physical step")
    # The regional start is on the second floor of the donor house. Both
    # floors share one map ID but are disconnected without a real stair event.
    # Bind the exact two reciprocal source events in the published fixture.
    require!(start == [25,7], "published upstairs Pallet spawn changed")
    $map_factory.setup(home)
    stair_down = $game_map.events[4]
    stair_up = $game_map.events[3]
    require!(stair_down&.trigger == 1 && stair_up&.trigger == 1,
             "published home has no reciprocal Player Touch stairs")
    downstairs = C.north_transfer!(stair_down,home)
    upstairs = C.north_transfer!(stair_up,home)
    require!(downstairs==[9,2] && upstairs==[29,2],
             "published house stair coordinates changed")
    puts "KANTO_STAGE02_UPSTAIRS_TO_GROUND_FLOOR"
    N.door!(home,home,4,start,downstairs)
    require!($game_map.map_id==home && [$game_player.x,$game_player.y]==downstairs,
             "stairs did not land on the ground floor")
    N.door!(home,home,3,downstairs,upstairs)
    N.door!(home,home,4,upstairs,downstairs)
    puts "KANTO_STAGE02_HOME_EXIT"
    home_out, pallet_entry = leg(home,pallet,1)
    N.door!(home,pallet,home_out,downstairs,pallet_entry)
    [[home,1],[rival,2],[lab,3]].each do |interior,door|
      puts "KANTO_STAGE02_DOOR_PAIR_#{interior}"
      enter,landing = leg(pallet,interior,door)
      leave,returning = leg(interior,pallet,1)
      N.door!(pallet,interior,enter,pallet_entry,landing)
      N.door!(interior,pallet,leave,landing,returning)
      pallet_entry = returning
    end
    pallet_entry = viridian_roundtrip(pallet,pallet_entry)
    puts "KANTO_STAGE02_SAVE_REOPEN"
    slot = "Kanto Stage 02 Current CI"
    path = SaveData.get_full_path(slot)
    require!(!File.exist?(path),"not a fresh isolated slot")
    begin
      require!(Game.save(slot) && File.file?(path),"save failed")
      C.reload_native_slot(path)
      require!($game_map.map_id==pallet && [$game_player.x,$game_player.y]==pallet_entry,"reopen changed location")
    ensure
      File.delete(path) if File.file?(path)
    end
    # Reloading fossil save branches resets engine player state. Keep this
    # separate from all motion/door tests so it cannot invalidate their
    # already observed continuous roundtrip or fabricate a new input.
    moon_after_roundtrip
    rick_real_battle(rick_sight_after_roundtrip)
    File.write("Data/blue-kanto-stage02-pallet-proof.txt","KANTO_STAGE02_CURRENT_PALLET_ROUTE2_ROUNDTRIP_SAVE_OK\n")
  end
end
