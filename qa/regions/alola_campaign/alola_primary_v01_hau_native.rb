# frozen_string_literal: true
require_relative "alola_primary_v01_iki_transit"

# Prove the first Hau battle on the new route without supplying a victory receipt.
module AlolaPrimaryV01HauProbe
  HA=BlueAlolaFirstHauPrimary
  HOME=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_HAU_NATIVE_RETRY_AND_WIN_OK"
  REOPEN="ALOLA_PRIMARY_V01_HAU_NATIVE_REOPEN_OK"

  class << self
    attr_accessor :move,:commands,:accept,:battles
  end

  module StartDiagnostics
    def start(battle)
      super
    rescue StandardError => error
      ctx=Thread.current[AlolaFirstHauRoster::STATE_KEY]
      foe=battle.pbParty(1).compact.map { |mon| [mon.species,mon.level,mon.moves.map(&:id)] }
      raise "#{error.message}; scope=#{!ctx.nil?}, layers=#{ctx&.layers.inspect}, foe=#{foe.inspect}"
    end
  end

  module SceneInput
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,true,&block); end
    def pbFightMenu(index,*)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==AlolaPrimaryV01HauProbe.move }
      HA.need(slot && (yield slot),"Hau move input not honored")
      AlolaPrimaryV01HauProbe.commands+=1
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene=super
      if HA.active?
        AlolaPrimaryV01HauProbe.battles+=1
        scene.extend(SceneInput)
      end
      scene
    end
  end

  def self.scene(fence)
    old=$scene
    s=Scene_Map.new
    $scene=s
    s.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(fence)) { yield }
  ensure
    s.send(:disposeSpritesets) if s
    $scene=old
  end

  def self.action(expected)
    ev=$game_map.events[2]
    HA.need(HA.position==HA::SITE && ev && ev.name==HA::ACTOR_NAME &&
      $game_map.events.keys.sort==[1,2,3,4,101,102],"Hau actor or map inventory differs")
    HA.clear
    $game_player.turn_generic(6)
    HA.need($game_player.check_event_trigger_there([0]) && ev.starting,"native Action did not start Hau")
    deadline=System.uptime+60
    while ev.starting || pbMapInterpreter.running?
      Graphics.update
      Input.update
      $scene.update
      HA.need(System.uptime<deadline,"Hau event did not finish")
    end
    HA.need(HA.last_result==expected && HA.position==HA::SITE && HOME.idle?,
      "Hau expected #{expected}, got #{HA.last_result.inspect}")
  end

  def self.walk_iki(expect_win)
    rows=File.readlines("Data/alola-primary-v01-hau-to-iki.csv",chomp:true)
    steps=rows.map { |r| r.split(",").map { |v| Integer(v) } }
    steps.each { |dir,x,y| HOME.step(dir,[6010,x,y]) }
    if expect_win
      HOME.step(8,[6000,30,36])
      HA.need($game_player.direction==8,"Iki arrival direction")
      HOME.step(2,[6010,8,4])
      HA.need($game_player.direction==2,"Iki return direction")
    else
      HOME.step(8,[6010,8,3])
      HOME.step(2,[6010,8,4])
    end
    coords=[HA::SITE[1..2],*steps.map { |_,x,y| [x,y] }]
    reverse={2=>8,4=>6,6=>4,8=>2}
    steps.each_with_index.to_a.reverse_each do |(dir,_,_),index|
      HOME.step(reverse.fetch(dir),[6010,*coords.fetch(index)])
    end
    HA.need(HA.position==HA::SITE,"Hau round trip did not return to its start")
  end

  def self.run(phase,nonce,saves,profile)
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase,"save outside scratch profile")
    fence=File.join(profile,"#{phase}-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    if phase=="hau_v01_cold"
      bytes=File.binread(slot)
      saved=SaveData.read_from_file(slot)
      HA.need(SaveData.valid?(saved),"invalid saved Hau proof")
      SaveData.mark_values_as_unloaded
      Game.load(saved)
      proof=HA.receipt
      HA.need(proof && proof["outcome"]=="win" && proof["owner"]==AlolaStarterEvent.receipt["owner"],
        "cold reopen lost the authentic victory")
      HA.define_singleton_method(:ask) { raise "already-completed Hau asked again" }
      scene(fence) do
        action(:already_completed)
        walk_iki(true)
      end
      HA.need(Dir.empty?(fence) && File.binread(slot)==bytes,"cold check changed the scratch save")
      marker=REOPEN
    else
      HA.need(phase=="hau_v01" && Dir.empty?(saves),"invalid fresh Hau probe")
      Game.start_new
      $map_factory.setup(6027)
      HA.need(AlolaStarterEvent.begin_journey("ULTRA_SUN",nonce),"journey claim failed")
      $map_factory.setup(6010)
      $game_player.moveto(*HA::SITE[1..2])
      $game_system.encounter_disabled=true
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      context={owner:journey["owner"],edition:journey["edition"],entry: :new_game,region: :alola,
        map_id:6010,event: :route_01_starter_choice,capacity:6}
      HA.need(AlolaStarterDelivery.give(campaign:$PokemonGlobal,party:$player.party,context:context,choice:"ROWLET",
          build:->(id,level){ Pokemon.new(id,level) })==:granted,"starter fixture failed")
      mon=$player.party.first
      self.commands=self.battles=0
      HA.define_singleton_method(:ask) { AlolaPrimaryV01HauProbe.accept }
      HA.singleton_class.prepend(StartDiagnostics)
      BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
      scene(fence) do
        mon.level=1
        mon.calc_stats
        self.move=:GROWL
        mon.moves=[Pokemon::Move.new(move)]
        mon.hp=1
        self.accept=false
        action(:declined)
        HA.need(HA.receipt.nil? && mon.hp==1 && battles==0,"decline changed progress")
        self.accept=true
        action(:retry)
        HA.need(HA.receipt.nil? && battles==1 && commands.positive?,"a loss opened the campaign")
        walk_iki(false)
        after_loss=commands
        mon.level=50
        mon.calc_stats
        self.move=:LEAFAGE
        mon.moves=[Pokemon::Move.new(move)]
        action(:win)
        proof=HA.receipt
        HA.need(proof && proof["outcome"]=="win" && proof["starter"]=="ROWLET" &&
          battles==2 && commands>after_loss && $player.party==[mon],"no authentic native win")
        action(:already_completed)
        walk_iki(true)
        HA.need(HA.receipt.equal?(proof) && battles==2,"Hau duplicated the victory")
      end
      HA.need(Dir.empty?(fence) && Dir.empty?(saves) && Game.save("File A",safe:true) &&
        Dir.children(saves)==[File.basename(slot)],"unexpected scratch save write")
      marker=MARK
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,"ROWLET"].join(","))
    puts marker
  end
end
