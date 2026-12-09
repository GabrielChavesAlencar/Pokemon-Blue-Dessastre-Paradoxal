# frozen_string_literal: true
require_relative "alola_route01_primary_nebby_native"
require_relative "alola_route01_primary_spearow_event"

module AlolaPrimarySpearowProbe
  HA=BlueAlolaFirstHauPrimary
  ENTRY=BlueAlolaPrimaryNebbyEntry
  MARK="ALOLA_PRIMARY_SPEAROW_LIVE_OK"
  COLD="ALOLA_PRIMARY_SPEAROW_COLD_OK"
  class << self
    attr_accessor :move,:inputs,:scenes
  end

  module Inputs
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbFightMenu(index,*)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==AlolaPrimarySpearowProbe.move }
      HA.need(!slot.nil? && (yield slot),"native Spearow command missing")
      AlolaPrimarySpearowProbe.inputs+=1
    end
  end

  module Adapter
    def create_battle_scene
      scene=super
      if BlueAlolaPrimarySpearow.active?
        AlolaPrimarySpearowProbe.scenes+=1
        scene.extend(Inputs)
      end
      scene
    end
  end

  module Trial
    def action_wait; 150; end
    def inventory_after_win?(bag); Marshal.dump($bag)==bag; end
    def after_win_response; :battle_complete; end
    def prove_acceptance(actor,mon,original,bag)
      AlolaPrimarySpearowProbe.inputs=AlolaPrimarySpearowProbe.scenes=0
      level,moves=mon.level,mon.moves.dup
      attack={ROWLET: :LEAFAGE,LITTEN: :SCRATCH,POPPLIO: :WATERGUN}.fetch(mon.species)
      self.accept=true
      mon.level=1
      mon.calc_stats
      mon.hp=1
      AlolaPrimarySpearowProbe.move=:GROWL
      mon.moves=[Pokemon::Move.new(:GROWL)]
      action(:spearow_retry,actor)
      loss_inputs=AlolaPrimarySpearowProbe.inputs
      HA.need(ENTRY.stage==:unresolved && !BlueAlolaPrimarySpearow.completed? && loss_inputs.positive? &&
        AlolaPrimarySpearowProbe.scenes==1 && Marshal.dump($bag)==bag,"loss advanced the rescue or altered the bag")

      mon.level=50
      mon.calc_stats
      mon.hp=1
      AlolaPrimarySpearowProbe.move=attack
      mon.moves=[Pokemon::Move.new(attack)]
      action(:spearow_won,actor)
      HA.need(ENTRY.stage==:sequence && BlueAlolaPrimarySpearow.completed? &&
        AlolaPrimarySpearowProbe.inputs>loss_inputs && AlolaPrimarySpearowProbe.scenes==2 &&
        $player.party==[mon] && HA.receipt.equal?(original) && inventory_after_win?(bag),
        "Spearow victory did not unlock just the sequence")
      action(after_win_response,actor)
      HA.need(prompts==3 && AlolaPrimarySpearowProbe.scenes==2,"repeat prompt restarted Spearow")
    ensure
      if level && moves
        mon.level=level
        mon.moves=moves
        mon.calc_stats
      end
    end
  end

  module Markers
    def win_marker; AlolaPrimarySpearowProbe::MARK; end
    def cold_marker; AlolaPrimarySpearowProbe::COLD; end
  end
end

BattleCreationHelperMethods.singleton_class.prepend(AlolaPrimarySpearowProbe::Adapter)
AlolaPrimaryNebbyProbe.singleton_class.prepend(AlolaPrimarySpearowProbe::Trial)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimarySpearowProbe::Markers)
