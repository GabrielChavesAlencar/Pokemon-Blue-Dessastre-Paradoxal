# A battle decision only advances one of these scopes when the battle engine ran
# with the approved opposing trainer and observed the entire opposing party faint.
module PaldeaProgramacao
  BATTLE_KEY = :paldea_programacao_battle

  def self.fight(trainer)
    return nil if Thread.current[BATTLE_KEY] || BattleCreationHelperMethods.skip_battle?
    token = {trainer: trainer, map: $game_map, temp: $game_temp, won: false}
    begin
      Thread.current[BATTLE_KEY] = token
      result = yield
      return result unless result == 1
      token[:won] && $game_map.equal?(token[:map]) && $game_temp.equal?(token[:temp]) &&
        !$game_temp.player_transferring ? result : nil
    ensure
      Thread.current[BATTLE_KEY] = nil
    end
  end

  module Witness
    def pbStartBattle(*args, &block)
      token = Thread.current[PaldeaProgramacao::BATTLE_KEY]
      result = super
      if token && trainerBattle? && Array(opponent) == [token[:trainer]]
        foes = pbParty(1).compact
        token[:won] = result == 1 && !foes.empty? && foes.all?(&:fainted?) &&
          !BattleCreationHelperMethods.skip_battle?
      end
      result
    end
  end

  module ExactGym
    def play(trainer, &block)
      return super unless owner?(trainer.trainer_type)
      PaldeaProgramacao.fight(trainer) { super(trainer, &block) }
    end
  end

  module ExactStar
    def run(map_id, trainer, &block)
      return super unless $game_map && $game_map.map_id == map_id &&
        PaldeaIntegrated.approved?(map_id) &&
        (PaldeaKofuExactDuel::SEGIN_GROUPS.key?(map_id) ||
          PaldeaAndroidStarFinaleScope.finale_owner?(trainer))
      PaldeaProgramacao.fight(trainer) { super(map_id, trainer, &block) }
    end
  end

  def self.install!
    return false unless BlueKalosAndroidBoot.owned? &&
      Battle.method_defined?(:pbStartBattle) &&
      PaldeaAndroidGymDuel.respond_to?(:play) && PaldeaKofuExactDuel.respond_to?(:run)
    Battle.prepend(Witness) unless Battle.ancestors.include?(Witness)
    gym = PaldeaAndroidGymDuel.singleton_class
    star = PaldeaKofuExactDuel.singleton_class
    gym.prepend(ExactGym) unless gym.ancestors.include?(ExactGym)
    star.prepend(ExactStar) unless star.ancestors.include?(ExactStar)
    true
  end
end
