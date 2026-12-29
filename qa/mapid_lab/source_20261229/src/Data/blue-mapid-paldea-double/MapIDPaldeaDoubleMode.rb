# Adapt only conventional Paldea trainer battles which would otherwise be
# single, using the actual effective Battle parties after existing scaling.
module MapIDPaldeaDoubleMode
  def self.eligible?(battle,rules)
    return false unless $game_map && (8000..8999).include?($game_map.map_id)
    return false unless $PokemonSystem && $PokemonSystem.respond_to?(:battlesize) && $PokemonSystem.battlesize==1
    return false unless battle.trainerBattle? && Array(battle.player).size==1 && Array(battle.opponent).size==1
    return false unless [nil,"single","1v1"].include?(rules["size"])
    # Midbattle protocols and locked guardian encounters must retain their
    # authored format. Wild/titan/raid never enter this trainer-only branch.
    return false if rules["midbattleScript"] || rules["canSwitch"]==false ||
      rules["captureTutorial"] || rules["controlPlayer"] || rules["autoBattle"]
    return false unless $player && $player.able_pokemon_count>=2
    [0,1].all?{|side| battle.pbParty(side).count{|p|p && !p.egg? && !p.fainted?}>=2}
  end
  module Preparation
    def prepare_battle(battle)
      rules=$game_temp && $game_temp.battle_rules
      return super unless rules && MapIDPaldeaDoubleMode.eligible?(battle,rules)
      # Set only size; native prepare, animation and participant allocation
      # then consume the same explicit double as any conventional trainer.
      setBattleRule("double")
      super
    end
  end
  def self.ready?
    defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.singleton_class.ancestors.include?(Preparation)
  end
  def self.install!
    return true if ready?
    return false unless defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:prepare_battle)
    BattleCreationHelperMethods.singleton_class.prepend(Preparation)
    Paldea02.note("MAPID_PALDEA_DOUBLE_READY")
    true
  end
  module Boot
    def note(message)
      result=super
      MapIDPaldeaDoubleMode.install! if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
      result
    end
  end
  def self.install_boot!
    target=Paldea02.singleton_class
    target.prepend(Boot) unless target.ancestors.include?(Boot)
    true
  end
end
