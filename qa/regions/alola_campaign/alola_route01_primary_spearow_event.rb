# frozen_string_literal: true
require_relative "alola_route01_primary_nebby_event"

# Scope the unscaled wild battle to the exact persisted Lillie event and native
# instance. This candidate stops before the rescue sequence and holds no item.
module BlueAlolaPrimarySpearow
  ENTRY=BlueAlolaPrimaryNebbyEntry
  HA=BlueAlolaFirstHauPrimary
  PLACE=AlolaNebbyRescue::PRIMARY_APPROACH
  HANDLER=:blue_alola_primary_spearow

  class << self
    def active?; !!@rule; end
    def completed?
      win=HA.receipt
      win && @issued && @issued[0].equal?($PokemonGlobal) && @issued[1].equal?(win)
    end

    def take_rescue
      return nil unless completed? && ENTRY.owned? && HA.position==ENTRY.place &&
        @rescue && pbMapInterpreter.get_self.equal?(@rescue[2]) &&
        @rescue[0].stage==:sequence && @rescue[3].equal?($game_map)
      work=@rescue.take(2)
      @rescue=nil
      work.freeze
    end

    def play(rule,scene,actor)
      return :unavailable unless ENTRY.owned? && pbMapInterpreter.get_self.equal?(actor) &&
        HA.position==ENTRY.place && rule.stage==:healed &&
        !$DEBUG && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
      @rule,@scene,@actor=rule,scene,actor
      @seed=Pokemon.new(:SPEAROW,4)
      @seed.gender=1
      @seed.ability=:KEENEYE
      @seed.shiny=false
      @seed.item=nil
      @seed.moves=[:LEER,:PURSUIT].map { |move| Pokemon::Move.new(move) }
      setBattleRule("single","canlose","noexp","nomoney","noanims","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |d,can_lose| callback(d,can_lose) })
      raw=WildBattle.start_core(@seed)
      HA.need(@callback==raw && HA.position==ENTRY.place && !$game_temp.player_transferring,
        "wrong narrative battle return or map transfer")
      won=rule.battle_result(battle:@battle,foe:@foe,callback:@callback,
        returned:raw,defeated:@foe.fainted?)
      if won
        @issued=[$PokemonGlobal,HA.receipt]
        @rescue=[rule,scene,actor,$game_map].freeze
        return :spearow_won
      end
      HA.need(rule.stage==:unresolved,"Spearow loss or exit did not close the sequence")
      :spearow_retry
    ensure
      if @rule.equal?(rule)
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
        @rule=@scene=@actor=@seed=@fixed=@battle=@foe=@ended=@callback=nil
      end
    end

    def keep_fixed_spearow?(battle,args)
      return false unless active? && ENTRY.owned? && HA.position==ENTRY.place &&
        pbMapInterpreter.get_self.equal?(@actor) && args[4].nil? &&
        args[2].is_a?(Array) && args[2].length==1 && args[2][0].equal?(@seed) &&
        $game_temp.battle_rules["canLose"].equal?(true)
      HA.need(!@fixed,"narrative wild scaling guard used twice")
      @fixed=battle
      true
    end

    def started(battle)
      opponents=battle.pbParty(1).compact
      HA.need(battle.equal?(@fixed) && battle.wildBattle? && !battle.trainerBattle? &&
        opponents.one? && HA.position==ENTRY.place,"wrong exact wild battle owner")
      @foe=opponents[0]
      HA.need(@foe.equal?(@seed) || @foe.personalID==@seed.personalID,"wrong Spearow individual")
      profile=[@foe.species,@foe.level,@foe.ability_id,@foe.moves.map(&:id),@foe.item_id,@foe.shiny?]
      gender={0=>:male,1=>:female}.fetch(@foe.gender)
      HA.need(@rule.start_spearow(scene:@scene,site:AlolaNebbyRescue::SITE,actor: :SPEAROW,
        battle:battle,foe:@foe,profile:profile,gender:gender),"Spearow differs from the authored role")
      @battle=battle
    end

    def ended(battle,decision)
      HA.need(battle.equal?(@battle) && decision==battle.decision,"unowned Spearow terminal decision")
      @ended=decision
    end

    def callback(decision,can_lose)
      HA.need(can_lose.equal?(true) && HA.position==ENTRY.place && @ended==decision && @callback.nil?,
        "unowned Spearow native callback")
      @callback=decision
    end
  end

  module Witness
    def pbStartBattle(battle)
      super
      BlueAlolaPrimarySpearow.started(battle)
    end
    def pbEndBattle(result)
      BlueAlolaPrimarySpearow.ended(@battle,result)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaPrimarySpearow.active?
      scene
    end
  end
end

BattleCreationHelperMethods.singleton_class.prepend(BlueAlolaPrimarySpearow::SceneHook)
