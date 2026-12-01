# Candidate compatibility bridge, explicitly installed only for Johto R36.
# Preserve JohtoGoldenrod's own prerequisites and never install a global alias.
module BlueJohtoR36SudowoodoNative
  def self.install!(story)
    return false unless defined?(BlueJohtoGoldenrod) && story.equal?(BlueJohtoGoldenrod)
    return false if story.respond_to?(:pbWildBattle,true)
    story.singleton_class.prepend(self)
    true
  end

  private

  def pbWildBattle(species,level)
    return false unless species==:SUDOWOODO && level.is_a?(Integer) && level==20
    return false unless defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        defined?($player) && $player && $player.respond_to?(:able_pokemon_count) &&
                        $player.able_pokemon_count>0 && BattleCreationHelperMethods.skip_battle? == false
    # Stock Boolean start also returns true for escaping. The integer outcome
    # of start_core is specific; its synthetic skip path was rejected above.
    decision=WildBattle.start_core(species,level)
    decision.is_a?(Integer) && (decision==1 || decision==4)
  end
end
