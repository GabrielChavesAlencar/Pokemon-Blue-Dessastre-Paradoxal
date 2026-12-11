# frozen_string_literal: true
require_relative "alola_route01_primary_hala_event"

module BlueAlolaPrimaryFestivalBattle
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  F=AlolaIkiFestival
  REWARD=BlueAlolaPrimaryNebbyReward
  PLACE=[6000,14,9].freeze
  NAME="Alola: Hau no festival"
  CALL="BlueAlolaPrimaryFestivalBattle.interact"
  FIELD=HALA::VICTORY_FIELD
  HANDLER=:blue_alola_primary_festival_battle

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end
    def active?; !!@rule; end
    def interact; @last_result=play; end
    def ask; pbConfirmMessage("Hau: Vamos batalhar para Tapu Koko?"); end

    def owned?
      map=$game_map
      return false unless map&.map_id==6000 && $game_player.direction==6 && pbMapInterpreter.running?
      place,actor_x,actor_y=case [map.width,map.height]
      when [29,27] then [PLACE,15,9]
      when [40,38] then [[6000,17,14],18,14]
      else return false
      end
      return false unless HA.position==place
      actor=map.events[5]
      return false unless actor && pbMapInterpreter.get_self.equal?(actor) &&
        [actor.id,actor.name,actor.character_name,actor.x,actor.y,actor.trigger]==[5,NAME,HA::CHARACTER,actor_x,actor_y,0]
      list=actor.list
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[]
    end

    def roster(party)
      party.map { |mon| [mon.species,mon.level,mon.gender,mon.ability_id,mon.item_id,mon.moves.map(&:id)] }
    end

    def tutorial_complete?(owner)
      return false unless owner
      return true if [$game_map.width,$game_map.height]==[29,27]
      defined?(BlueAlolaV01KukuiTutorial) && BlueAlolaV01KukuiTutorial.gift_owned?(owner)
    end

    def play
      return :unavailable if active? || HA.active? || !owned? || !$bag ||
        $bag.quantity(REWARD::STONE)!=0
      owner=HALA.loan_owner
      loan=$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)
      return :unavailable unless tutorial_complete?(owner) && loan==owner.merge("stage"=>"lent")
      victory=owner.merge("stage"=>"won").freeze
      saved=$PokemonGlobal.instance_variable_get(FIELD)
      return (saved==victory ? :already_won : :unavailable) if saved
      return :unavailable if $player.party.empty? || !GameData::TrainerType.exists?(HA::TYPE) ||
        !BlueStory.story? || !BlueCampaign.active? || BattleCreationHelperMethods.skip_battle?
      report=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      inventory=REWARD.inventory
      rule=F.new(owner:owner["owner"],edition:owner["edition"],starter:owner["starter"],
        handoff:report,authentic_handoff:report)
      return :unavailable unless rule.lend_stone(handoff:report,actor: :HALA,
        before:inventory.merge(F::STONE=>1),after:inventory)
      return :declined unless ask
      return :unavailable unless owned? && HALA.loan_owner==owner && tutorial_complete?(owner) &&
        $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD).equal?(loan) && REWARD.inventory==inventory
      battle(rule,victory,inventory)
    end

    def battle(rule,victory,inventory)
      rules=$game_temp.battle_rules.dup
      return :unavailable unless rules.empty?
      @foe=NPCTrainer.new("Hau",HA::TYPE,10+F::PARTNER.keys.index(victory["starter"]))
      @foe.party=rule.roster.map do |species,level,gender,ability,item,moves|
        mon=Pokemon.new(species,level)
        mon.gender=gender
        mon.ability=ability
        mon.item=item
        mon.moves=moves.map { |id| Pokemon::Move.new(id) }
        mon
      end
      @foe.lose_text="Boa batalha!"
      @layers=[]
      @rule=rule
      $player.party.each(&:heal)
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |decision,can_lose| callback(decision,can_lose) })
      before_position=HA.position
      raw=TrainerBattle.start_core(@foe)
      HA.need(raw==@decision && REWARD.inventory==inventory && HA.position==before_position &&
        !$game_temp.player_transferring,"festival battle return changed the owned scene")
      return :retry if @rule.stage==:loss_observed
      HA.need(@rule.stage==:won,"festival battle did not emit a native victory")
      $PokemonGlobal.instance_variable_set(FIELD,victory)
      :win
    ensure
      if @rule.equal?(rule)
        EventHandlers.remove(:on_end_battle,HANDLER)
        @rule=@layers=@foe=@battle=@decision=@native_decision=nil
        $game_temp.clear_battle_rules
        rules.each { |key,value| $game_temp.battle_rules[key]=value }
      end
    end

    def keep_fixed?(layer,battle,args)
      return false unless active? && [:campaign,:story].include?(layer) && !@layers.include?(layer) &&
        battle && (!@battle || @battle.equal?(battle)) && owned? && args.length>=5 &&
        args[4].is_a?(Array) && args[4]==[@foe] && args[2].is_a?(Array) &&
        args[2].length==2 && args[2].zip(@foe.party).all? { |a,b| a.equal?(b) } &&
        roster(@foe.party)==@rule.roster
      @battle=battle
      @layers << layer
      true
    end

    def start(battle)
      HA.need(@battle.equal?(battle) && @layers.sort==[:campaign,:story] &&
        Array(battle.opponent)==[@foe] &&
        @rule.start_battle(match:F::MATCH,actor: :HAU,battle:battle,
          observed_party:roster(battle.pbParty(1).compact)), "wrong native festival roster or scope")
    end

    def finish(battle,decision)
      HA.need(@battle.equal?(battle) && decision==battle.decision && [1,2].include?(decision),
        "not the owned festival result")
      @native_decision=decision
    end

    def callback(raw,can_lose)
      HA.need(can_lose.equal?(true) && @rule.observe_finish(battle:@battle,
        decision:@native_decision,callback:raw), "festival callback mismatch")
      @decision=raw
    end
  end

  module ScopedRoster
    def keep_fixed?(layer,battle,args)
      return super unless BlueAlolaPrimaryFestivalBattle.active?
      BlueAlolaPrimaryFestivalBattle.keep_fixed?(layer,battle,args)
    end
  end

  module NativeWitness
    def pbStartBattle(battle)
      super
      BlueAlolaPrimaryFestivalBattle.start(battle)
    end
    def pbEndBattle(decision)
      BlueAlolaPrimaryFestivalBattle.finish(@battle,decision)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(NativeWitness) if BlueAlolaPrimaryFestivalBattle.active?
      scene
    end
  end
end

AlolaFirstHauRoster.singleton_class.prepend(BlueAlolaPrimaryFestivalBattle::ScopedRoster)
BattleCreationHelperMethods.singleton_class.prepend(BlueAlolaPrimaryFestivalBattle::SceneHook)
