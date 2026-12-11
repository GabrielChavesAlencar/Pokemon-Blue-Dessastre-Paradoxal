# frozen_string_literal: true
require_relative "alola_primary_v01_hau_native"
require_relative "alola_route01_primary_spearow_event"

module AlolaPrimaryV01LillieProbe
  HA=BlueAlolaFirstHauPrimary
  ENTRY=BlueAlolaPrimaryNebbyEntry
  NATIVE=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_LILLIE_HEAL_AND_SPEAROW_NATIVE_OK"

  class << self
    attr_accessor :move,:accept,:battles,:commands
  end
  module Choice
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,true,&block); end
    def pbFightMenu(index,*)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==AlolaPrimaryV01LillieProbe.move }
      HA.need(slot && (yield slot),"Spearow fight menu rejected the command")
      AlolaPrimaryV01LillieProbe.commands+=1
    end
  end
  module SceneAdapter
    def create_battle_scene
      scene=super
      if BlueAlolaPrimarySpearow.active?
        AlolaPrimaryV01LillieProbe.battles+=1
        scene.extend(Choice)
      end
      scene
    end
  end

  def self.action(result)
    event=$game_map.events[4]
    HA.need(HA.position==AlolaNebbyRescue::V01_APPROACH && event &&
      [event.x,event.y]==[41,22] && $game_map.events.keys.sort==[1,2,3,4],
      "Lillie Action is not on the approved Mahalo event")
    ENTRY.clear
    $game_player.turn_generic(8)
    HA.need($game_player.check_event_trigger_there([0]) && event.starting,
      "Lillie did not start from the south")
    deadline=System.uptime+120
    while event.starting || pbMapInterpreter.running?
      Graphics.update
      ::Input.update
      $scene.update
      HA.need(System.uptime<deadline,"Lillie/Spearow did not finish")
    end
    HA.need(ENTRY.last_result==result && HA.position==AlolaNebbyRescue::V01_APPROACH && NATIVE.idle?,
      "Lillie expected #{result}, got #{ENTRY.last_result.inspect}")
  end

  def self.run(nonce,saves,profile)
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase && Dir.children(saves)==[File.basename(slot)],
      "Lillie must begin with the isolated Hau save")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(data),"invalid Hau scratch data")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    proof=HA.receipt
    HA.need(proof && proof["outcome"]=="win" && proof["owner"]==AlolaStarterEvent.receipt["owner"] &&
      HA.position==HA::SITE,"no authentic victory from Hau phase")
    fence=File.join(profile,"lillie-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    ENTRY.define_singleton_method(:ask) { AlolaPrimaryV01LillieProbe.accept }
    self.battles=self.commands=0
    AlolaPrimaryV01HauProbe.scene(fence) do
      $player.autosave_steps=0
      $game_system.encounter_disabled=true
      rows=File.readlines("Data/alola-primary-v01-to-lillie.csv",chomp:true)
      HA.need(rows.length.between?(30,220),"unexpected Mahalo story itinerary")
      rows.each do |row|
        d,map,x,y,f=row.split(",").map { |x| Integer(x) }
        NATIVE.step(d,[map,x,y])
        HA.need(f==0 || $game_player.direction==f,"story path transfer facing drifted")
      end
      bag=Marshal.dump($bag)
      mon=$player.party.first
      HA.need(mon && $player.party==[mon],"wrong scratch party")
      mon.level=1
      mon.calc_stats
      mon.hp=1
      self.move=:GROWL
      mon.moves=[Pokemon::Move.new(move)]
      $PokemonGlobal.instance_variable_set(HA::RECEIPT,nil)
      self.accept=false
      action(:unavailable)
      HA.need(mon.hp==1 && battles==0,"Lillie accepted a player without the Hau victory")
      $PokemonGlobal.instance_variable_set(HA::RECEIPT,proof)
      action(:declined)
      HA.need(mon.hp==1 && battles==0,"declining Lillie changed HP or started a fight")
      self.accept=true
      action(:spearow_retry)
      loss=commands
      HA.need(loss.positive? && battles==1 && ENTRY.stage==:unresolved &&
        !BlueAlolaPrimarySpearow.completed? && Marshal.dump($bag)==bag,
        "Spearow loss advanced the rescue or granted an item")
      mon.level=50
      mon.calc_stats
      mon.hp=1
      self.move=:LEAFAGE
      mon.moves=[Pokemon::Move.new(move)]
      action(:spearow_won)
      HA.need(commands>loss && battles==2 && ENTRY.stage==:sequence &&
        BlueAlolaPrimarySpearow.completed? && $player.party==[mon] && Marshal.dump($bag)==bag,
        "Spearow retry did not open just the rescue sequence")
      action(:battle_complete)
      HA.need(battles==2 && HA.receipt.equal?(proof) && !File.exist?("Data/Map6029.rxdata"),
        "duplicate battle, changed Hau receipt or early Ruins access")
    end
    HA.need(Dir.empty?(fence) && File.binread(slot)==bytes,"Lillie phase changed the Hau scratch save")
    File.binwrite("Data/alola-home6027-lillie_v01.txt",[nonce,MARK,6028,2].join(","))
    puts MARK
  end
end
