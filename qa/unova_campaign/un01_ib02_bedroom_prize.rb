# Bridge the no-prize opening battles to the existing campaign payout hook.
# Scope is the objects built by these exact handlers in the Unova QA overlay.
module BlueUnovaBedroomPrize
  module ZeroMoney
    def base_money
      0
    end
  end

  module BuildWithoutPrize
    def build_foe(species)
      foe=super
      accepted=[["Bianca",:UNOVAIAN_B1W1_BIANCA],["Cheren",:UNOVAIAN_B1W1_CHEREN]]
      raise "unexpected Unova bedroom trainer" unless accepted.include?([foe.name,foe.trainer_type])
      foe.extend(ZeroMoney)
      foe
    end
  end

  module BuildNWithoutPrize
    def build_foe
      foe=super
      raise "unexpected Unova opening N trainer" unless foe.name=="N" && foe.trainer_type==BlueUnovaFirstN::TYPE
      foe.extend(ZeroMoney)
      foe
    end
  end

  module BuildRoute2WithoutPrize
    def build_foe(starter)
      foe=super
      return nil unless foe
      raise "unexpected Route 2 Bianca trainer" unless foe.name=="Bianca" && foe.trainer_type==BlueUnovaRoute2Bianca::TYPE
      foe.extend(ZeroMoney)
      foe
    end
  end

  module KeepScriptedNoPrize
    def prepare_battle(battle)
      result=super
      # Shared campaign preparation enables money rewards. Preserve the explicit
      # no-money rule only for one opponent built by this overlay, on its map.
      foes=Array(battle.opponent)
      if $game_map && [4000,4005,4047].include?($game_map.map_id) &&
         battle.trainerBattle? && foes.size==1 && foes.first.is_a?(ZeroMoney)
        battle.moneyGain=false
      end
      result
    end
  end

  def self.install
    prep=BattleCreationHelperMethods.singleton_class
    prep.prepend(KeepScriptedNoPrize) unless prep.ancestors.include?(KeepScriptedNoPrize)
    route2=BlueUnovaRoute2Bianca.singleton_class
    route2.prepend(BuildRoute2WithoutPrize) unless route2.ancestors.include?(BuildRoute2WithoutPrize)
    sc=BlueUnovaFirstN.singleton_class
    sc.prepend(BuildNWithoutPrize) unless sc.ancestors.include?(BuildNWithoutPrize)
    [BlueUnovaFirstBianca,BlueUnovaFirstCheren].each do |handler|
      sc=handler.singleton_class
      sc.prepend(BuildWithoutPrize) unless sc.ancestors.include?(BuildWithoutPrize)
    end
  end
end
