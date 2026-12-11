# frozen_string_literal: true
require_relative "alola_primary_v01_eclipse_native"
require_relative "alola_primary_v01_outskirts"

module AlolaPrimaryV01OutskirtsProbe
  O=BlueAlolaV01Outskirts
  A=BlueAlolaFirstHauPrimary
  H=BlueAlolaPrimaryHalaHandoff
  S=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_OUTSKIRTS_TRAINERS_ITEM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_OUTSKIRTS_REOPEN_OK"
  IDS=[1,2,3,4,5,6,7,8,9,10,101,102,103].freeze
  ITEM=[6010,55,43].freeze

  class << self
    attr_accessor :item_messages,:item_calls,:observed,:next_roster
  end

  module ItemInput
    def pbMessage(*args, **k,&b)
      queue=AlolaPrimaryV01OutskirtsProbe.item_messages
      return super unless queue
      queue << args.first
      0
    end
    def pbItemBall(item,*args,**k,&b)
      x=super
      AlolaPrimaryV01OutskirtsProbe.item_calls << x if item==:AWAKENING && AlolaPrimaryV01OutskirtsProbe.item_calls
      x
    end
    private :pbMessage, :pbItemBall
  end

  module RosterEvidence
    def pbStartBattle(battle)
      p=AlolaPrimaryV01OutskirtsProbe
      team=battle.pbParty(1).compact
      species,gender,type=p.next_roster
      trainer=Array(battle.opponent).first
      actual=team.map { |mon| [mon.species,mon.gender,mon.item_id,mon.level] }
      A.need(trainer && trainer.trainer_type==type,"wrong native trainer type #{trainer&.trainer_type.inspect}; expected #{type}")
      A.need(team.size==1 && team.first.species==species && team.first.gender==gender &&
        !team.first.item_id && team.first.level.is_a?(Integer),
        "wrong native trainer team #{actual.inspect}; expected #{species}/#{gender}/no held item")
      p.observed << [species,gender,type,team.first.level]
      super
    end
  end

  module InputAdapter
    def create_battle_scene
      scene=super
      if O.active?
        scene.extend(AlolaPrimaryV01HauProbe::SceneInput)
        scene.extend(RosterEvidence)
      end
      scene
    end
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-outskirts-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6010,x,y])
    end
  end

  def self.owned_records; $PokemonGlobal.instance_variable_get(O::V); end

  def self.action(id,at,face,active=true)
    A.need(A.position==at && N.idle? && $game_map.events.keys.sort==IDS,"bad outskirts approach")
    actor=$game_map.events.fetch(id)
    $game_player.turn_generic(face)
    A.need($game_player.check_event_trigger_there([0])==active,"outskirts Action did not match #{id}")
    elapsed=System.uptime+85
    stable=0
    loop do
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<elapsed,"outskirts Action timed out #{id}")
      stable=(A.position==at && N.idle?) ? stable+1 : 0
      break if stable>=3
    end
  end

  def self.trainer(i,result)
    _,_,_,x,y,d,_,type,species,_,gender=O::ROWS.fetch(i)
    self.next_roster=[species,gender,type]
    action(i,[6010,x,y],d)
    A.need(O.outcome==result,"trainer #{i}: expected #{result}, got #{O.outcome.inspect}")
  end

  def self.item(active,calls)
    self.item_messages=[]
    self.item_calls=[]
    action(103,ITEM,6,active)
    A.need(item_calls==calls,"Awakening did not use the native bag (#{item_calls.inspect})")
  ensure
    self.item_messages=self.item_calls=nil
  end

  def self.hidden?
    $game_self_switches[[6010,103,"A"]]==true && $game_map.events[103].character_name.empty?
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"bad outskirts fixture path")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"bad outskirts source save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    Object.prepend(ItemInput)
    BattleCreationHelperMethods.singleton_class.prepend(InputAdapter)
    self.observed=[]
    S.commands=0
    A.need(BlueAlolaV01Eclipse.witnessed? && O.activate? && !File.exist?("Data/Map6029.rxdata"),
      "missing actual story progress")
    if phase=="outskirts_v01"
      A.need(A.position==BlueAlolaPrimaryV01Lab::OUT && owned_records.nil?,"bad outskirts start")
      accepted=false
      O.define_singleton_method(:ask) { |_| accepted }
      S.scene(fence) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        walk("lab-kevin")
        trainer(8,:declined)
        A.need(observed.empty? && !owned_records,"declining Kevin started a battle")
        mon=$player.party.first
        mon.level=1
        mon.calc_stats
        S.move=:GROWL
        mon.moves=[Pokemon::Move.new(S.move)]
        accepted=true
        trainer(8,:retry)
        A.need(!owned_records && observed.length==1,"loss marked a trainer defeated")
        S.move=:THUNDERBOLT
        # A level-50 fixture evolves ordinary trainers through native Blue balance.
        # An early-game player level proves the authored species without bypassing it.
        mon.level=18
        mon.calc_stats
        mon.moves=[Pokemon::Move.new(S.move)]
        mon.heal
        trainer(8,:won)
        trainer(8,:already_won)
        walk("kevin-item")
        A.need($bag.quantity(:AWAKENING)==0 && !hidden?,"Awakening was present before pickup")
        pocket=GameData::Item.get(:AWAKENING).pocket
        stock=H::REWARD.inventory.select { |k,_| GameData::Item.get(k).pocket==pocket }
        stock.each { |k,v| A.need($bag.remove(k,v),"could not isolate the disposable medicine pocket") }
        N.with_full_pocket(:AWAKENING) do |cap|
          item(true,[false])
          A.need($bag.quantity(:AWAKENING)==cap && !hidden?,"Awakening disappeared with a full bag")
        end
        stock.each { |k,v| A.need($bag.add(k,v),"could not restore medicine pocket") }
        item(true,[true])
        A.need($bag.quantity(:AWAKENING)==1 && hidden?,"Awakening was not collected once")
        item(false,[])
        walk("item-madison")
        mon.heal
        trainer(9,:won)
        trainer(9,:already_won)
        walk("madison-natasha")
        mon.heal
        trainer(10,:won)
        trainer(10,:already_won)
        A.need(owned_records.keys.sort==[8,9,10] && observed.map(&:first)==[:INKAY,:INKAY,:YUNGOOS,:WINGULL] &&
          S.commands>0 && $bag.quantity(:AWAKENING)==1,"incorrect trainer progress or item duplication")
      end
      A.need(Dir.empty?(fence) && File.binread(slot)==bytes && Game.save("File A",safe:true),"outskirts did not save isolated")
      marker=MARK
    else
      A.need(phase=="outskirts_v01_cold" && owned_records&.keys&.sort==[8,9,10] && $bag.quantity(:AWAKENING)==1,
        "outskirts proof missing after reload")
      O.define_singleton_method(:ask) { |_| raise "completed trainer offered a rematch" }
      S.scene(fence) do
        trainer(10,:already_won)
        walk("natasha-item")
        A.need(hidden?,"taken Awakening reappeared")
        item(false,[])
      end
      A.need(observed.empty? && Dir.empty?(fence) && File.binread(slot)==bytes,"outskirts replay changed progress")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6010,1].join(","))
    puts marker
  end
end
