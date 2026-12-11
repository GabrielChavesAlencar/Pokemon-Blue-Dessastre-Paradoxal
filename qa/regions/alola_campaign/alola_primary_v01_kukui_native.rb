# frozen_string_literal: true
require_relative "alola_primary_v01_hala_native"
require_relative "alola_primary_v01_kukui_tutorial"

module AlolaPrimaryV01KukuiProbe
  T=BlueAlolaV01KukuiTutorial
  H=BlueAlolaPrimaryHalaHandoff
  HA=BlueAlolaFirstHauPrimary
  PROBE=AlolaPrimaryV01HauProbe
  REWARD=BlueAlolaPrimaryNebbyReward
  MARK="ALOLA_PRIMARY_V01_KUKUI_TUTORIAL_NATIVE_OK"
  REOPEN="ALOLA_PRIMARY_V01_KUKUI_TUTORIAL_REOPEN_OK"

  class << self
    attr_accessor :force_potion_full,:real_bag,:demo_count
  end
  module BagFixture
    def can_add?(item,*)
      if AlolaPrimaryV01KukuiProbe.force_potion_full &&
         AlolaPrimaryV01KukuiProbe.real_bag.equal?(self) && item==:POTION
        return false
      end
      super
    end
  end
  module DemoEvidence
    def start(battle)
      super
      AlolaPrimaryV01KukuiProbe.demo_count+=1
    end
  end
  def self.record(k); $PokemonGlobal.instance_variable_get(k); end

  def self.walk(tag)
    rows=File.readlines("Data/alola-primary-v01-kukui-#{tag}.csv",chomp:true)
    HA.need(!rows.empty? && rows.size<=145,"wrong tutorial walk")
    rows.each do |row|
      d,map,x,y,f=row.split(",").map { |v| Integer(v) }
      AlolaHomeNative.step(d,[map,x,y])
      HA.need(f==0 || $game_player.direction==f,"wrong tutorial transfer facing")
    end
  end

  def self.action(expected)
    ev=$game_map.events[5]
    HA.need(HA.position==T::SITE && ev && $game_map.events.keys.sort==[1,2,3,4,5,101,102],
      "wrong route scene at Kukui")
    $game_player.turn_generic(6)
    HA.need($game_player.check_event_trigger_there([0]) && ev.starting,"Kukui did not start through Action")
    limit=System.uptime+115
    while ev.starting || pbMapInterpreter.running?
      Graphics.update
      ::Input.update
      $scene.update
      HA.need(System.uptime<limit,"Kukui tutorial Action timed out")
    end
    HA.need(T.outcome==expected && HA.position==T::SITE && AlolaHomeNative.idle?,
      "tutorial expected #{expected}, got #{T.outcome.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase && Dir.children(saves)==[File.basename(slot)],
      "wrong tutorial save boundary")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(data),"tutorial slot invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    T.define_singleton_method(:tell) { |line| lines << line }
    self.demo_count=0
    T.singleton_class.prepend(DemoEvidence)
    if phase=="kukui_v01"
      HA.need(HA.position==[6000,17,2] && H.loan_owner &&
        !record(H::LOAN_FIELD) && !record(T::DEMO) && !record(T::GIFT),"bad invitation at tutor start")
      self.real_bag=$bag
      PokemonBag.prepend(BagFixture)
      PROBE.scene(fence) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        opening=REWARD.inventory
        owner=H.loan_owner
        go_ahead=false
        H.define_singleton_method(:confirm_loan) { go_ahead }
        AlolaPrimaryV01HalaProbe.action(:festival_loan_declined)
        HA.need(REWARD.inventory==opening && !record(H::LOAN_FIELD),"declining loan changed stock")
        go_ahead=true
        AlolaPrimaryV01HalaProbe.action(:festival_lent)
        AlolaPrimaryV01HalaProbe.action(:festival_already_lent)
        HA.need(opening.fetch(:SPARKLINGSTONE,0)==1 && T.real_loan?(owner) &&
          REWARD.inventory==opening.reject { |id,_| id==:SPARKLINGSTONE },
          "Hala did not get exactly one stone before the tutorial")
        walk("from-iki")
        # Overworld walking can update the real party independently of the demo.
        party_state=$player.party.map { |p| [p.object_id,Marshal.dump(p)] }
        money=$player.money
        dex=$player.owned?(:GRUBBIN)
        before=REWARD.inventory
        preserved=proc do |label|
          HA.need($player.party.map { |p| [p.object_id,Marshal.dump(p)] }==party_state,"#{label}: real party changed")
          HA.need($player.money==money,"#{label}: real money changed")
          HA.need($player.owned?(:GRUBBIN)==dex,"#{label}: Pokédex ownership changed")
          HA.need($bag.equal?(real_bag),"#{label}: real Bag not restored")
        end
        invoice=record(H::FESTIVAL_FIELD)
        $PokemonGlobal.instance_variable_set(H::FESTIVAL_FIELD,nil)
        action(:unavailable)
        preserved.call("pre-invitation")
        HA.need(demo_count==0 && lines.empty? && REWARD.inventory==before,"demo before invitation")
        $PokemonGlobal.instance_variable_set(H::FESTIVAL_FIELD,invoice)
        self.force_potion_full=true
        action(:bag_full)
        preserved.call("demo and full Bag")
        HA.need(demo_count==1 && REWARD.inventory==before && record(T::DEMO) && !record(T::GIFT),
          "full Bag left a partial grant or no demo")
        self.force_potion_full=false
        action(:granted)
        preserved.call("gift")
        action(:already_granted)
        preserved.call("repeat")
        expected=before.merge(POKEBALL:before.fetch(:POKEBALL,0)+10,POTION:before.fetch(:POTION,0)+5)
        HA.need(demo_count==1 && lines.size==2,"tutorial repeated its dialogue or demonstration (#{demo_count}/#{lines.size})")
        HA.need(REWARD.inventory==expected,"tutorial awarded a wrong item or quantity")
        HA.need(record(T::DEMO)==record(T::GIFT),"tutorial reward has no matching demo receipt")
        HA.need(!File.exist?("Data/Map6029.rxdata"),"tutorial opened Ruins early")
      end
      HA.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "unexpected tutor save write")
      marker=MARK
    else
      HA.need(phase=="kukui_v01_cold" && HA.position==T::SITE &&
        T.real_loan?(H.loan_owner) && T.gift_owned?(H.loan_owner),
        "tutorial records did not reload")
      bag=REWARD.inventory
      PROBE.scene(fence) { action(:already_granted) }
      HA.need(REWARD.inventory==bag && lines.empty? && demo_count==0 && Dir.empty?(fence) &&
        File.binread(slot)==bytes,"cold tutorial granted again")
      marker=REOPEN
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6010,1].join(","))
    puts marker
  ensure
    self.force_potion_full=false
    self.real_bag=nil
  end
end
