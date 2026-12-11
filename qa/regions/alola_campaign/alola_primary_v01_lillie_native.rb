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
    ids=defined?(BlueAlolaPrimaryNebbyReward) ? (1..8).to_a : [1,2,3,4]
    HA.need(HA.position==AlolaNebbyRescue::V01_APPROACH && event &&
      [event.x,event.y]==[41,22] && $game_map.events.keys.sort==ids,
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

  # The stock Decades catalog has no Sparkling Stone. Register the candidate
  # key item only in this disposable story process; the release catalog is separate.
  def self.ensure_stone_catalog
    id=AlolaNebbyRescue::STONE
    unless GameData::Item.try_get(id)
      pocket=GameData::Item.get(:TOWNMAP).pocket
      GameData::Item.register(id:id,real_name:"Sparkling Stone",
        real_description:"Uma pedra brilhante recebida em Mahalo.",pocket:pocket,
        price:0,consumable:false,flags:["KeyItem"])
    end
    HA.need(GameData::Item.get(id).is_key_item?,"Sparkling Stone is not a key item")
  end

  def self.run(nonce,saves,profile,rescue_card:false)
    ensure_stone_catalog if rescue_card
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
    phase=rescue_card ? "rescue_v01" : "lillie_v01"
    fence=File.join(profile,"#{phase}-fence")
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
      reward=BlueAlolaPrimaryNebbyReward if rescue_card
      before=reward.inventory if reward
      HA.need(!reward || reward.state==:new,"stone already exists before rescue")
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
      expected_inventory=reward ?
        (reward.inventory==before.merge(SPARKLINGSTONE:1) && reward.state==:received &&
         BlueAlolaPrimaryRescue.finished==AlolaNebbyRescue::SEQUENCE.map(&:first)) : Marshal.dump($bag)==bag
      HA.need(commands>loss && battles==2 && ENTRY.stage==:sequence &&
        BlueAlolaPrimarySpearow.completed? && $player.party==[mon] && expected_inventory,
        "Spearow retry did not open just the authorized story progress")
      action(reward ? :reward_complete : :battle_complete)
      HA.need(!reward || reward.inventory==before.merge(SPARKLINGSTONE:1),
        "reopening Lillie duplicated the stone")
      HA.need(battles==2 && HA.receipt.equal?(proof) && !File.exist?("Data/Map6029.rxdata"),
        "duplicate battle, changed Hau receipt or early Ruins access")
    end
    HA.need(Dir.empty?(fence) && File.binread(slot)==bytes,"Lillie phase changed the Hau scratch save")
    m=MARK
    if rescue_card
      HA.need(Game.save("File A",safe:true) && File.file?(slot),"no disposable rescue save")
      m="ALOLA_PRIMARY_V01_NEBBY_RESCUE_STONE_NATIVE_OK"
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,m,6028,2].join(","))
    puts m
  end

  def self.reopen(nonce,saves,profile)
    ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase && Dir.children(saves)==[File.basename(slot)],
      "stone reopen must use only the scratch rescue slot")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(data),"stone scratch slot invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    HA.need(HA.position==AlolaNebbyRescue::V01_APPROACH &&
      BlueAlolaPrimaryNebbyReward.state==:received && $bag.quantity(:SPARKLINGSTONE)==1 &&
      !File.exist?("Data/Map6029.rxdata"),"reloaded rescue progress mismatch")
    ENTRY.define_singleton_method(:ask) { raise "completed Lillie asked again" }
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,"rescue-reopen-fence")
    Dir.mkdir(fence)
    AlolaPrimaryV01HauProbe.scene(fence) do
      action(:reward_complete)
    end
    HA.need(File.binread(slot)==bytes && $bag.quantity(:SPARKLINGSTONE)==1 && Dir.empty?(fence),
      "reloaded rescue could duplicate the stone")
    marker="ALOLA_PRIMARY_V01_NEBBY_STONE_REOPEN_OK"
    File.binwrite("Data/alola-home6027-rescue_v01_cold.txt",[nonce,marker,6028,1].join(","))
    puts marker
  end
end
