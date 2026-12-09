# frozen_string_literal: true
require_relative "alola_route01_primary_starter_native"
require_relative "alola_route01_primary_hau_event"

module AlolaPrimaryHauProbe
  HA=BlueAlolaFirstHauPrimary
  MARK="ALOLA_PRIMARY_HAU_WIN_RETRY_OK"
  COLD="ALOLA_PRIMARY_HAU_COLD_OK"
  class << self
    attr_accessor :move,:commands,:scene_inputs,:accept
  end

  module SimulatedInputs
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbFightMenu(index,*)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==AlolaPrimaryHauProbe.move }
      HA.need(slot && (yield slot),"expected real native move input")
      AlolaPrimaryHauProbe.commands+=1
    end
  end

  module TestScene
    def create_battle_scene
      scene=super
      if HA.active?
        HA.need(scene.is_a?(Battle::Scene),"not the real battle scene")
        AlolaPrimaryHauProbe.scene_inputs+=1
        scene.extend(SimulatedInputs)
      end
      scene
    end
  end

  def self.route_event_ids; [1,2,3]; end
  def self.win_marker; MARK; end
  def self.cold_marker; COLD; end

  def self.check_iki(_state,_saves); end

  def self.action(expected,saves)
    old=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      event=$game_map.events[2]
      HA.need(HA.position==HA::SITE && event && event.name==HA::ACTOR_NAME &&
              [event.x,event.y]==[10,10] && $game_map.events.keys.sort==AlolaPrimaryHauProbe.route_event_ids,
              "persisted Hau/house/starter ownership mismatch")
      HA.clear
      $game_player.turn_generic(6)
      HA.need($game_player.check_event_trigger_there([0]) && event.starting,"Action did not trigger Hau")
      deadline=System.uptime+145
      loop do
        Graphics.update
        Input.update
        $scene.update
        HA.need(System.uptime<deadline,"Hau action timed out")
        break unless event.starting || pbMapInterpreter.running?
      end
      HA.need(HA.last_result==expected && HA.position==HA::SITE && !$game_temp.player_transferring,
        "Hau action expected #{expected.inspect}, saw #{HA.last_result.inspect}")
    end
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene=old
  end

  def self.play(saves,slot,nonce,species)
    idx=AlolaStarterTransaction::STARTERS.index(species)
    AlolaHomeNative.start_isolated_home
    HA.need(AlolaHomeNative.position==[6027,4,3] &&
      AlolaStarterEvent.begin_journey(idx==1 ? "ULTRA_MOON" : "ULTRA_SUN",nonce),"not a new Alola journey")
    AlolaHomeNative.physical_leg("alola-primary-home-walk.csv",saves)
    AlolaHomeNative.script_choices([idx])
    AlolaHomeNative.with_action(saves) { |ev| AlolaHomeNative.action(ev,:granted) }
    AlolaHomeNative.physical_leg("alola-primary-hau-walk.csv",saves)
    self.commands=self.scene_inputs=0
    HA.define_singleton_method(:ask) { AlolaPrimaryHauProbe.accept }
    BattleCreationHelperMethods.singleton_class.prepend(TestScene)
    mon=$player.party.first
    HA.need($player.party.one? && mon.species==species.to_sym,"wrong scratch first partner")
    mon.level=1
    mon.calc_stats
    self.move=:GROWL
    mon.moves=[Pokemon::Move.new(move)]
    mon.hp=1
    self.accept=false
    action(:declined,saves)
    check_iki(:closed,saves)
    HA.need(HA.receipt.nil? && mon.hp==1 && commands==0,"decline had side effects")
    self.accept=true
    action(:retry,saves)
    check_iki(:closed,saves)
    HA.need(HA.receipt.nil? && commands.positive? && scene_inputs==1 && $player.party==[mon],
      "defeat minted a receipt or changed the partner")
    after_loss=commands
    mon.level=50
    mon.calc_stats
    self.move=[:LEAFAGE,:SCRATCH,:WATERGUN].fetch(idx)
    mon.moves=[Pokemon::Move.new(move)]
    mon.hp=1
    action(:win,saves)
    proof=HA.receipt
    HA.need(proof["outcome"]=="win" && proof["starter"]==species && commands>after_loss &&
      scene_inputs==2 && $player.party==[mon],"rematch did not record one native win")
    action(:already_completed,saves)
    check_iki(:open,saves)
    HA.need(HA.receipt.equal?(proof) && scene_inputs==2 && Dir.empty?(saves),"duplicate duel or save")
    HA.need(Game.save("File A",safe:true) && File.file?(slot),"could not save scratch result")
    File.binwrite("Data/alola-home6027-hau_#{species.downcase}.txt",[nonce,win_marker,species].join(","))
  end

  def self.cold(saves,slot,nonce,species)
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(data),"scratch File A invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    proof=HA.receipt
    HA.need(HA.position==HA::SITE && $player.party.map(&:species)==[species.to_sym] &&
      proof && proof["outcome"]=="win" && proof["starter"]==species &&
      proof["owner"]==AlolaStarterEvent.receipt["owner"],"cold file lost Hau win or its owner")
    fence=File.join(File.dirname(saves),"fence")
    Dir.mkdir(fence)
    HA.define_singleton_method(:ask) { raise "completed Hau prompted again" }
    action(:already_completed,fence)
    check_iki(:open,fence)
    HA.need(Dir.empty?(fence) && File.binread(slot)==bytes,"cold File A was rewritten")
    File.binwrite("Data/alola-home6027-haucold_#{species.downcase}.txt",[nonce,cold_marker,species].join(","))
  end
end

module AlolaHomeNative
  class << self
    alias_method :before_primary_hau, :run
  end

  # The starter-only harness demands exactly events 1 and 3. Its action
  # check is reused here with the stricter combined-map inventory instead.
  def self.mount
    starter=$game_map.events[3]
    hau=$game_map.events[2]
    need(position==PRIMARY_SITE && $game_map.events.keys.sort==AlolaPrimaryHauProbe.route_event_ids &&
      starter && starter.name==EVENT::ACTOR && [starter.x,starter.y]==EVENT::PRIMARY_OFFER &&
      starter.trigger==0 && hau && hau.name==BlueAlolaFirstHauPrimary::ACTOR_NAME &&
      [hau.x,hau.y]==[10,10] && hau.trigger==0,"combined map lost persisted starter or Hau")
    starter
  end

  def self.run
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    return before_primary_hau if phase=="baseline"
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    species=ENV.fetch("BLUE_ALOLA_STARTER")
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
      AlolaStarterTransaction::STARTERS.include?(species),"not a disposable Hau case")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaIkiSeamSaveBoundary.install!
    slot=File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).downcase==saves.downcase,"File A outside runner profile")
    if phase=="hau_#{species.downcase}" && Dir.empty?(saves)
      AlolaPrimaryHauProbe.play(saves,slot,nonce,species)
    elsif phase=="haucold_#{species.downcase}" && Dir.children(saves)==[File.basename(slot)]
      AlolaPrimaryHauProbe.cold(saves,slot,nonce,species)
    else
      raise "unexpected Hau phase"
    end
  end
end
