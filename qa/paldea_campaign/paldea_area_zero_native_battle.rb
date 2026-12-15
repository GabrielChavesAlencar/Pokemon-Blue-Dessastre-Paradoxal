# frozen_string_literal: true
# Opt-in, physical Zero Lab QA adapter. It needs the signed finale map and
# two registered portraits before using the stock battle engine.
module PaldeaAreaZeroFinale
  class NativeBridge
    KITS={
      Scarlet:{
        type: :PALDEA_QA_ZERO_SADA, flag:"BluePaldeaZeroSada", gender:1, label:"IA Sada",
        enemy: %i[GIGAIMPACT BULKUP TAUNT FLAMETHROWER].freeze, item: :HEATROCK,
        ally:%i[FLAMETHROWER COLLISIONCOURSE ENDURE TERABLAST].freeze, tera: :FIGHTING,
      }.freeze,
      Violet:{
        type: :PALDEA_QA_ZERO_TURO, flag:"BluePaldeaZeroTuro", gender:0, label:"IA Turo",
        enemy: %i[HYPERBEAM CHARGE TAUNT POWERGEM].freeze, item: :TERRAINEXTENDER,
        ally:%i[POWERGEM ELECTRODRIFT ENDURE TERABLAST].freeze, tera: :ELECTRIC,
      }.freeze,
    }.freeze

    module LockedBag
      def pbItemMenu(*_args, &_block)
        pbDisplay("O Protocolo de Proteção bloqueou o acesso à Bolsa.")
        false
      end
    end

    def initialize(arrival:)
      raise ArgumentError, "Missing signed Area Zero arrival dispatcher" unless arrival.respond_to?(:call)
      @arrival=arrival
    end

    def professor(edition, team)
      kit=KITS[edition]
      return :unavailable unless kit && ready_map? && valid_hud?(kit) && defined?(PaldeaGymBattleKit)
      return :unavailable unless PaldeaGymBattleKit.register(kit[:type],kit[:flag],kit[:label],kit[:gender])
      rows=team.map do |species,level,ability,moves,_,tera|
        # Essentials trainer data requires the genderless numeric enum for paradox species.
        [species,level,ability,moves,2,tera]
      end
      return :retry unless PaldeaGymBattleKit.battle(kit[:type],kit[:label],rows)==1
      :won
    end

    def protocol(edition, guardian, ability, foe_level, ally_level)
      kit=KITS[edition]
      profile=EDITIONS[edition]
      return :unavailable unless kit && profile && ready_map? && valid_hud?(kit) &&
                                defined?(PaldeaGymBattleKit) && profile[:guardian]==guardian &&
                                profile[:ability]==ability && foe_level==72 && ally_level==68
      return :unavailable if @protocol_running || BattleCreationHelperMethods.skip_battle? ||
                             !$game_temp.battle_rules.empty?
      return :unavailable unless PaldeaGymBattleKit.register(kit[:type],kit[:flag],kit[:label],kit[:gender])
      return :unavailable unless GameData::Species.exists?(guardian) && GameData::Ability.exists?(ability) &&
        GameData::Item.exists?(kit[:item]) && (kit[:enemy]+kit[:ally]).all? { |m| GameData::Move.exists?(m) }
      opponent=Pokemon.new(guardian,foe_level)
      companion=Pokemon.new(guardian,ally_level)
      [[opponent,kit[:enemy]],[companion,kit[:ally]]].each do |pkmn,moves|
        pkmn.ability=ability
        pkmn.moves.clear
        moves.each { |m| pkmn.learn_move(m) }
        return :unavailable unless pkmn.moves.map(&:id)==moves && pkmn.ability_id==ability
      end
      opponent.item=kit[:item]
      companion.tera_type=kit[:tera] if companion.respond_to?(:tera_type=)
      foe=NPCTrainer.new(kit[:label],kit[:type])
      foe.party=[opponent]
      foe.items=[]
      scene=BattleCreationHelperMethods.create_battle_scene
      return :unavailable unless scene.respond_to?(:pbItemMenu) && scene.respond_to?(:pbDisplay)
      scene.singleton_class.prepend(LockedBag)
      result=0
      begin
        @protocol_running=true
        %w[single canLose cannotRun cannotSwitch noExp noMoney noPartner disablePokeBalls].each { |rule| setBattleRule(rule) }
        # Neither this setup nor recovery assigns or temporarily swaps $player.party.
        fight=Battle.new(scene,[companion],[opponent],[$player],[foe])
        fight.party1starts=[0]
        fight.party2starts=[0]
        fight.ally_items=[[]]
        fight.items=[[]]
        BattleCreationHelperMethods.prepare_battle(fight)
        $game_temp.clear_battle_rules
        pbBattleAnimation(pbGetTrainerBattleBGM([foe]),1,[foe]) do
          pbSceneStandby { result=fight.pbStartBattle }
        end
      ensure
        @protocol_running=false
        $game_temp.clear_battle_rules
      end
      Input.update
      result==1 ? :won : :retry
    end

    def farewell(edition)
      @arrival.call(edition)==:arrived ? :arrived : :retry
    end

    private

    def ready_map?
      $game_map && $game_map.map_id==MAP && $player && $game_temp
    end

    def valid_hud?(kit)
      key=kit[:type]
      pbResolveBitmap("Graphics/Trainers/#{key}") && pbResolveBitmap("Graphics/Characters/trainer_#{key}")
    end
  end
end
