# Exact encounter-only Malignant Chain effect. No GameData edits.
module PaldeaAndroidMochiMoveScope
  KEY=:paldea_android_mochi_pecharunt
  def self.safe_donor?
    entry=GameData::Move.try_get(:MALIGNANTCHAIN)
    entry && entry.id==:MALIGNANTCHAIN && entry.function_code=="BadPoisonTarget" &&
      entry.type==:POISON && entry.category==1 && entry.power==100 && entry.accuracy==100 &&
      [15,50].include?(entry.effect_chance) && Battle::Move.method_defined?(:pbAdditionalEffectChance)
  end

  def self.with_native_foe(mon,ctx)
    return nil unless safe_donor? && !Thread.current[KEY] && mon &&
      PaldeaMochiMayhem.exact_mon?(mon) && PaldeaMochiMayhem.at?(:pecharunt,ctx) &&
      PaldeaMochiMayhem.eligible?(ctx[:global])
    return nil unless PaldeaMochiMayhem.state(ctx[:global])&.fetch(:next)==
      PaldeaMochiMayhem::ORDER.index(:pecharunt)
    Battle::Move.prepend(EffectChance) unless Battle::Move.ancestors.include?(EffectChance)
    token={opponent:mon,map:ctx[:map],temp:$game_temp}.freeze
    Thread.current[KEY]=token
    begin
      yield
    ensure
      Thread.current[KEY]=nil if Thread.current[KEY].equal?(token)
    end
  end

  def self.owned?(id,user,battle)
    token=Thread.current[KEY]
    return false unless token && id==:MALIGNANTCHAIN && $game_map.equal?(token[:map]) &&
      $game_temp.equal?(token[:temp]) && battle && battle.wildBattle? && user && user.opposes?
    user.pokemon.equal?(token[:opponent])
  end

  module EffectChance
    def pbAdditionalEffectChance(user,target,effect_chance=0)
      if PaldeaAndroidMochiMoveScope.owned?(id,user,@battle)
        # Native path still enforces Shield Dust, Covert Cloak, and normal modifiers.
        return super(user,target,50)
      end
      super
    end
  end
end
