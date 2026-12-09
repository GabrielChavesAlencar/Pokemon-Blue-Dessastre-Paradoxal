# frozen_string_literal: true
require_relative "alola_starter_event"
require_relative "alola_first_hau_gate"
require_relative "alola_hau_scaler_exemption"

# Candidate campaign event; loaded once by the regional bootstrap.
module BlueAlolaFirstHauPrimary
  SITE=AlolaFirstHauGate::PRIMARY_APPROACH
  ACTOR_NAME="Alola: primeiro Hau"
  CHARACTER="NPC_USUM_Hau"
  CALLBACK="BlueAlolaFirstHauPrimary.interact"
  RECEIPT=:@blue_alola_primary_first_hau
  HANDLER=:blue_alola_primary_first_hau
  TYPE=AlolaFirstHauGate::TYPE

  class << self
    attr_reader :last_result
    def position; [$game_map&.map_id,$game_player&.x,$game_player&.y]; end
    def active?; !!@gate; end
    def receipt; $PokemonGlobal&.instance_variable_get(RECEIPT); end
    def clear; @last_result=nil; end
    def need(ok,error); raise error unless ok; end

    def owned?(map,player,interpreter,event)
      return false unless map&.map_id==6010 && [map.width,map.height]==[68,65] &&
        player && [map.map_id,player.x,player.y]==SITE && player.direction==6 &&
        event && event.id==2 && event.equal?(map.events[2]) && event.name==ACTOR_NAME &&
        [event.x,event.y]==[10,10] && event.character_name==CHARACTER && event.trigger==0 &&
        interpreter.running? && interpreter.get_self.equal?(event)
      cmd=event.list
      cmd && cmd.map(&:code)==[355,0] && cmd.first.parameters==[CALLBACK] && cmd.last.parameters==[]
    end

    def ask
      pbConfirmMessage("Quer batalhar com Hau?")
    end

    def interact
      @last_result=play
    end

    def play
      return :unavailable if active?
      interpreter=pbMapInterpreter
      actor=interpreter.get_self
      return :unavailable unless owned?($game_map,$game_player,interpreter,actor)
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      gift=AlolaStarterEvent.receipt
      return :visitor unless journey.is_a?(Hash) && journey["trainer"]==$player.id && gift.is_a?(Hash)
      owner,edition=journey.values_at("owner","edition")
      starter=gift["species"]
      gate=AlolaFirstHauGate.new(owner:owner,edition:edition,starter_receipt:gift,prior:receipt,layout: :primary)
      return :unavailable unless gate.expected_party
      return :already_completed if gate.result
      return :unavailable if $player.party.empty? || !GameData::TrainerType.exists?(TYPE) ||
        !BlueStory.story? || !BlueCampaign.active? || BattleCreationHelperMethods.skip_battle?
      response=gate.offer(position:position,facing:$game_player.direction,accepted:ask,owned_actor:true)
      return response unless response==:accepted
      battle(gate,edition,starter,interpreter,actor)
    end

    def battle(gate,edition,starter,interpreter,actor)
      rules=$game_temp.battle_rules.dup
      return :unavailable unless rules.empty?
      before=$player.party.map { |p| [p,p.hp,p.totalhp] }
      $player.party.each(&:heal)
      need(gate.witness_heal(before,$player.party.map { |p| [p,p.hp,p.totalhp] }),"Hau heal mismatch")
      species,level,gender,ability,item,moves=gate.expected_party
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.item=item
      mon.moves=moves.map { |id| Pokemon::Move.new(id) }
      @foe=NPCTrainer.new("Hau",TYPE,AlolaStarterTransaction::STARTERS.index(starter))
      @foe.party=[mon]
      @foe.lose_text="Boa batalha!"
      @gate=gate
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |decision,can_lose| callback(decision,can_lose) })
      attempt=AlolaFirstHauRoster::Attempt.new(match:AlolaFirstHauRoster::MATCH,edition:edition.to_sym,
        starter:starter.to_sym,status: :first_rival_pending,receipt:nil,accepted:true,owner_event:actor,used:false)
      raw=AlolaFirstHauRoster.with_attempt(map:$game_map,player:$game_player,interpreter:interpreter,
        event:actor,attempt:attempt,trainer:@foe) { TrainerBattle.start_core(@foe) }
      need(attempt.used && !Thread.current[AlolaFirstHauRoster::STATE_KEY],"Hau roster scope missing")
      result=gate.witness_return(@battle,raw,position,
        blackout:($game_temp.player_transferring || $player.party.all?(&:fainted?)))
      return :retry if result==:retry
      need(result.equal?(gate.result) && result.is_a?(Hash) && result["outcome"]=="win","Hau result not authenticated")
      $PokemonGlobal.instance_variable_set(RECEIPT,result)
      :win
    ensure
      if @gate.equal?(gate)
        EventHandlers.remove(:on_end_battle,HANDLER)
        @battle=@gate=@foe=@finished=nil
        $game_temp.clear_battle_rules
        rules.each { |k,v| $game_temp.battle_rules[k]=v }
      end
    end

    def start(battle)
      scope=Thread.current[AlolaFirstHauRoster::STATE_KEY]
      party=battle.pbParty(1).compact.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
      need(scope && scope.battle.equal?(battle) && scope.layers.sort==[:campaign,:story] &&
        Array(battle.opponent)==[@foe] && @gate.witness_start(battle,TYPE,party,true),
        "Hau native start or owned two-layer roster failed")
      @battle=battle
    end

    def finish(battle,decision)
      need(@battle.equal?(battle) && decision==battle.decision && [1,2].include?(decision),"unowned Hau decision")
      @finished=decision
    end

    def callback(raw,can_lose)
      need(can_lose.equal?(true) && raw==@finished &&
        @gate.witness_callback(@battle,raw,position),"Hau native callback missing or changed")
    end
  end

  module PrimaryRoster
    def actor_owned?(map,player,interpreter,event)
      return super unless map&.map_id==6010 && [map.width,map.height]==[68,65]
      BlueAlolaFirstHauPrimary.owned?(map,player,interpreter,event)
    end
  end

  module Witness
    def pbStartBattle(battle)
      super
      BlueAlolaFirstHauPrimary.start(battle)
    end
    def pbEndBattle(decision)
      BlueAlolaFirstHauPrimary.finish(@battle,decision)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaFirstHauPrimary.active?
      scene
    end
  end
end

AlolaFirstHauRoster.singleton_class.prepend(BlueAlolaFirstHauPrimary::PrimaryRoster)
BattleCreationHelperMethods.singleton_class.prepend(BlueAlolaFirstHauPrimary::SceneHook)
