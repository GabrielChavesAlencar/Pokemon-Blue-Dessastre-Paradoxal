# frozen_string_literal: true
require_relative "alola_primary_v01_hala_native"
require_relative "alola_route01_primary_festival_battle"
require_relative "alola_primary_v01_kukui_native"

module AlolaPrimaryV01FestivalProbe
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  F=BlueAlolaPrimaryFestivalBattle
  REWARD=BlueAlolaPrimaryNebbyReward
  PROBE=AlolaPrimaryV01HauProbe
  MARK="ALOLA_PRIMARY_V01_FESTIVAL_RING_NATIVE_OK"
  REOPEN="ALOLA_PRIMARY_V01_FESTIVAL_RING_REOPEN_OK"

  module InputAdapter
    def create_battle_scene
      scene=super
      scene.extend(PROBE::SceneInput) if F.active?
      scene
    end
  end

  def self.record(field); $PokemonGlobal.instance_variable_get(field); end

  def self.action(expected)
    ev=$game_map.events[5]
    HA.need(HA.position==[6000,17,14] && ev && $game_map.events.keys.sort==[1,2,3,4,5,6],
      "wrong festival scene")
    F.clear
    $game_player.turn_generic(6)
    HA.need($game_player.check_event_trigger_there([0]) && ev.starting,"native festival action failed")
    limit=System.uptime+100
    while ev.starting || pbMapInterpreter.running?
      Graphics.update
      ::Input.update
      $scene.update
      HA.need(System.uptime<limit,"festival action timed out")
    end
    HA.need(F.last_result==expected && HA.position==[6000,17,14] && AlolaHomeNative.idle?,
      "festival expected #{expected}, got #{F.last_result.inspect}")
  end

  def self.walk(leg)
    rows=File.readlines("Data/alola-primary-v01-festival-#{leg}.csv",chomp:true)
    HA.need(rows.size==12,"wrong festival path size")
    rows.each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      AlolaHomeNative.step(d,[6000,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase &&
      Dir.children(saves)==[File.basename(slot)],"wrong festival save boundary")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(save),"invalid festival save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    prior_place=phase=="festival_v01" ? AlolaPrimaryV01KukuiProbe::T::SITE : [6000,17,2]
    HA.need(HA.position==prior_place && HALA.loan_owner && !File.exist?("Data/Map6029.rxdata"),
      "festival lost the invitation, arrival or Ruins lock")
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    HALA.define_singleton_method(:announce) { |line| lines << line }
    talk=AlolaPrimaryV01HalaProbe
    owner=HALA.loan_owner
    if phase=="festival_v01"
      accepted=false
      F.define_singleton_method(:ask) { accepted }
      BattleCreationHelperMethods.singleton_class.prepend(InputAdapter)
      PROBE.commands=0
      PROBE.scene(fence) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        AlolaPrimaryV01KukuiProbe.walk("return-to-iki")
        tutorial=AlolaPrimaryV01KukuiProbe::T
        before=REWARD.inventory
        loan=record(HALA::LOAN_FIELD)
        HA.need(tutorial.real_loan?(owner) && tutorial.gift_owned?(owner) && !before.key?(HALA::RING),
          "wrong authenticated loan or tutorial delivery before festival")
        walk("go")
        gift=record(tutorial::GIFT)
        [nil,gift.merge("owner"=>"foreign QA witness")].each do |wrong|
          $PokemonGlobal.instance_variable_set(tutorial::GIFT,wrong)
          action(:unavailable)
          HA.need(REWARD.inventory==before && record(HALA::LOAN_FIELD).equal?(loan) &&
            !record(F::FIELD) && PROBE.commands==0,"festival admitted a battle without an authenticated tutorial")
        end
        $PokemonGlobal.instance_variable_set(tutorial::GIFT,gift)
        net=before
        action(:declined)
        HA.need(PROBE.commands==0 && !record(F::FIELD),"decline created a battle")
        mon=$player.party.first
        mon.level=1
        mon.calc_stats
        PROBE.move=:GROWL
        mon.moves=[Pokemon::Move.new(PROBE.move)]
        accepted=true
        action(:retry)
        HA.need(!record(F::FIELD) && !record(HALA::RING_FIELD) && PROBE.commands>0,"loss minted a reward")
        loss_commands=PROBE.commands
        mon.level=50
        mon.calc_stats
        PROBE.move=:WATERGUN
        mon.moves=[Pokemon::Move.new(PROBE.move)]
        action(:win)
        won=record(F::FIELD)
        action(:already_won)
        HA.need(won==owner.merge("stage"=>"won") && won.equal?(record(F::FIELD)) &&
          PROBE.commands>loss_commands && REWARD.inventory==net,"rematch did not win exactly once")
        walk("back")
        talk.action(:festival_ring_delivered)
        ring=record(HALA::RING_FIELD)
        talk.action(:festival_ring_claimed)
        HA.need(ring==owner.merge("stage"=>"ring_delivered") && ring.equal?(record(HALA::RING_FIELD)) &&
          REWARD.inventory==net.merge(HALA::RING=>1) && lines==[HALA::RING_TEXT],"ring did not grant exactly once")
      end
      HA.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "unexpected festival save write")
      marker=MARK
    else
      HA.need(phase=="festival_v01_cold" && BlueAlolaPrimaryIkiPokedex.owned_record? && F.tutorial_complete?(owner) && record(F::FIELD)==owner.merge("stage"=>"won") &&
        record(HALA::LOAN_FIELD)==owner.merge("stage"=>"lent") &&
        record(HALA::RING_FIELD)==owner.merge("stage"=>"ring_delivered") &&
        $bag.quantity(HALA::RING)==1 && $bag.quantity(:SPARKLINGSTONE)==0,"cold save lost the loan or ring")
      F.define_singleton_method(:ask) { raise "festival reopened an already-won duel" }
      PROBE.scene(fence) do
        talk.action(:festival_ring_claimed)
        walk("go")
        action(:already_won)
        walk("back")
      end
      HA.need(lines.empty? && Dir.empty?(fence) && File.binread(slot)==bytes,"cold festival rewrote the save")
      marker=REOPEN
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,1].join(","))
    puts marker
  end
end
