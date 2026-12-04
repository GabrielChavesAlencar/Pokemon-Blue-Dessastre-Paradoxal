# Hosted-only native action and dialogue test for the original Los Platos nurse.
load "Data/paldea_a04p_los_platos_center.rb"
load "Data/paldea_a04_roundtrip_native.rb" unless defined?(PaldeaA04ReciprocalNative)

module PaldeaLosPlatosCenterNative
  MARKER="MAPID_PALDEA_A04P_NATIVE_FREE_HP_STATUS_PP_OK"
  CENTER=PaldeaLosPlatosCenter
  WALK=PaldeaA04ReciprocalNative
  SPRITE="NPC_SV_Nurse"
  SEED=[8001,27,12].freeze
  DTO="blue-paldea-a04p-center-plan.dat"
  attr_reader :dialogue, :case

  def self.need(ok,why); raise "A04p nurse QA: #{why}" unless ok; end
  def self.dialogue; @dialogue; end
  def self.selected; @selected; end
  def self.answers; @answers; end

  module Pulse
    def trigger?(key)
      lane=PaldeaLosPlatosCenterNative.dialogue
      if lane
        wanted=lane==:decline ? Input::BACK : Input::USE
        return Graphics.frame_count % 9==0 if key==wanted
        return false if key==Input::BACK || key==Input::USE
      end
      super
    end
  end

  module ObserveDialogue
    def ask
      writer=PaldeaLosPlatosCenterNative
      result=writer.ui(writer.selected) { super }
      writer.answers << result
      result
    end
    def thanks
      PaldeaLosPlatosCenterNative.ui(:accept) { super }
    end
  end

  def self.ui(lane)
    need([:decline,:accept].include?(lane) && @dialogue.nil?,"unexpected QA dialog scope")
    @dialogue=lane
    yield
  ensure
    @dialogue=nil
  end

  def self.respawn
    [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,
     $PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection]
  end

  def self.snapshot
    ids=$player.party.map { |m| [m.object_id,m.species,m.level,m.exp,m.item_id,m.moves.map(&:id)] }
    [WALK.position,$player.money,Marshal.dump($bag),Marshal.dump($PokemonGlobal.blue_regions),
        respawn,ids,$game_temp.player_transferring,$game_temp.in_battle]
  end

  def self.condition
    $player.party.map { |m| [m.hp,m.status,m.moves.map(&:pp)] }
  end

  def self.neighbor_or_no_prompt(note)
    $game_player.turn_up
    need(!$game_player.check_event_trigger_there([0]) &&
        !$game_map.events.values.any?(&:starting) && !pbMapInterpreter.running?,
        "unexpected interaction #{note}")
  end

  def self.action(profile,mode)
    need(WALK.position==[8001,27,11],"service action moved from the exact counter")
    nurse=$game_map.events.fetch(CENTER::EVENT)
    $game_player.turn_up
    gate=pbMapInterpreter
    before=snapshot
    prev=@answers.length
    need(!nurse.starting && $game_player.check_event_trigger_there([0]) && nurse.starting &&
         !gate.running?,"native front action did not start exact nurse")
    gate.setup_starting_event
    need(gate.running? && gate.get_self.equal?(nurse) && CENTER.owner?($game_map,$game_player,gate),
         "native interpreter chose another event")
    @selected=mode
    deadline=System.uptime+20
    File.binwrite(File.join(profile,"action.txt"),mode.to_s)
    while gate.running?
      gate.update
      Graphics.update
      Input.update
      $scene.updateMaps
      $scene.updateSpritesets
      need(System.uptime<deadline,"dialogue did not finish")
    end
    need(@answers[prev..]==[mode==:accept] && @dialogue.nil? && !nurse.starting && snapshot==before,
         "dialogue selection or protected party, bag, respawn, position or wallet changed")
  ensure
    @selected=nil
  end

  def self.install_observers
    @answers=[]
    Input.singleton_class.prepend(Pulse)
    CENTER.singleton_class.prepend(ObserveDialogue)
  end

  # Used only after native road/battle/return proof has reached this same field scene.
  # This test does not set PP, HP or status; it requires PP spent by real moves.
  def self.check_returned_fuecoco(profile,nonce,party_ids)
    need(WALK.position==[8001,27,11] && $game_map.events.keys.sort==[1,2,3,201] &&
         $player.party.map(&:object_id)==party_ids && $player.party.map(&:species)==[:FUECOCO] &&
         !$game_temp.in_battle && !$game_temp.player_transferring,"not the same returned pilot party")
    p=$player.party.first
    real_pp=condition
    target=[[p.totalhp,:NONE,p.moves.map(&:total_pp)]]
    missing=target[0][2].zip(real_pp[0][2]).sum { |max,used| max-used }
    need(missing>=2,"native duel did not spend actual PP")
    install_observers
    action(profile,:decline)
    need(condition==real_pp,"refusal modified genuinely depleted PP")
    action(profile,:accept)
    need(condition==target && @answers==[false,true] && Dir.empty?(File.join(profile,"saves")),
         "battle depletion was not restored by the real, freely accepted nurse")
    File.binwrite(File.join(profile,"battle-nurse-ok.txt"),
       [nonce,"MAPID_PALDEA_A04R_NEMONA_RETURN_FREE_NURSE_OK",missing,1,1].join(","))
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04P_CENTER_PROFILE"))
    nonce=ENV.fetch("BLUE_PALDEA_A04P_CENTER_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) && Dir.empty?(saves),
         "not the disposable no-save profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    plan=load_data("Data/#{DTO}")
    index=load_data("Data/MapInfos.rxdata")
    need(index.fetch(8001).name=="Los Platos" &&
         [8000,8002,8012,8027,8028,8029,8030].none? { |id| index.key?(id) } &&
         plan.map { |row| row[0] }==["tm","mart","north","west","south"],
         "unrelated destination or service route")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    $map_factory.setup(8001)
    $game_player.moveto(27,12)
    $player.party.replace([Pokemon.new(:PIKACHU,12,$player),Pokemon.new(:RATTATA,8,$player)])
    mons=$player.party
    mons[0].hp=1
    mons[0].status=:POISON
    mons[0].moves.fetch(0).pp=0
    mons[1].hp=0
    mons[1].moves.fetch(0).pp=0
    before=condition
    need(before[0][0..1]==[1,:POISON] && before[0][2].first==0 && before[1][0]==0,
         "no real injured/poisoned/fainted/PP-depleted QA team")
    old_scene=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    nurse=$game_map.events.fetch(CENTER::EVENT)
    need(WALK.position==SEED && $game_map.events.keys==[CENTER::EVENT] &&
         nurse.character_name==SPRITE && nurse.trigger==0 &&
         [nurse.x,nurse.y,nurse.direction]==[27,10,2],"wrong loaded nurse artwork, pose or event")
    install_observers
    neighbor_or_no_prompt("from one tile too far")
    counts=WALK.walk(profile,"confirm pose",[[8,27,11,true]])
    need(condition==before && @answers.empty?,"walking onto service pose auto-healed")
    action(profile,:decline)
    need(condition==before,"refusing the real dialog healed the team")
    action(profile,:accept)
    target=mons.map { |m| [m.totalhp,:NONE,m.moves.map(&:total_pp)] }
    need(condition==target,"core heal did not fully restore HP/status and PP for both Pokémon")
    action(profile,:accept)
    need(condition==target && @answers==[false,true,true],"a second heal did not keep the same healthy party")
    plan.each do |name,out,back|
      r=WALK.walk(profile,name,out)
      neighbor_or_no_prompt("at #{name}") if ["tm","mart"].include?(name)
      s=WALK.walk(profile,"return #{name}",back)
      counts=[counts[0]+r[0]+s[0],counts[1]+r[1]+s[1]]
    end
    need(WALK.position==[8001,27,11] && counts[1]==3 && condition==target &&
         !$game_temp.player_transferring && Dir.empty?(saves),"blocked roads or no-save profile changed")
    File.binwrite(File.join(profile,"center-ok.txt"),[nonce,MARKER,*counts,1,2,2,0].join(","))
    puts "#{MARKER} #{counts.inspect}, decline once, accept twice, restored two real Pokémon"
  ensure
    @dialogue=nil
    @selected=nil
    $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    $scene=old_scene if defined?(old_scene)
  end
end
