# Only the existing story-owned Titan battle constructor uses this QA scaling.
module PaldeaQATitanLevel
  def self.strongest_level(party)
    return nil unless party.is_a?(Array)
    max=GameData::GrowthRate.max_level
    party.select { |m| m.is_a?(Pokemon) && !m.egg? }
         .map(&:level).select { |lv| lv.is_a?(Integer) && lv.between?(1,max) }.max
  end

  def self.base_hp(mon)
    mon.calcHP(mon.baseStats.fetch(:HP),mon.level,mon.calcIV.fetch(:HP),mon.ev.fetch(:HP))
  end

  def self.adjust!(mon,level)
    normal_before=base_hp(mon)
    old=mon.totalhp
    return nil unless normal_before.is_a?(Integer) && normal_before>0 &&
      old.is_a?(Integer) && mon.hp==old && (old==normal_before || old==normal_before*2)
    multiplier=old/normal_before
    old_level=mon.level
    mon.level=level
    mon.calc_stats
    normal_after=base_hp(mon)
    raise "Titan max HP recalculation mismatch" unless mon.level==level && mon.totalhp==normal_after
    total=normal_after*multiplier
    mon.instance_variable_set(:@totalhp,total)
    mon.hp=total
    raise "Titan did not start at full HP" unless mon.hp==total && mon.totalhp==total
    [old_level,level,normal_after,total,multiplier]
  end

  module Owner
    def start(mon)
      map=$game_map
      return super unless map && mon.is_a?(Pokemon) && !mon.egg? &&
        MapIDPaldeaTitan::OWNERS.fetch(map.map_id,[]).include?(mon.species)
      return super unless @scope.nil? && $game_temp && $player &&
        !BattleCreationHelperMethods.skip_battle?
      party=$player.party
      return nil unless party.is_a?(Array) && party.none? { |p| p.equal?(mon) }
      target=PaldeaQATitanLevel.strongest_level(party)
      return nil unless target
      stats=PaldeaQATitanLevel.adjust!(mon,target)
      unless stats
        Paldea02.note("TITAN_LEVEL_QA_UNEXPECTED_HP #{map.map_id} #{mon.species}")
        return nil
      end
      old,lv,base,total,mul=stats
      Paldea02.note("TITAN_LEVEL_QA #{map.map_id} #{mon.species} level=#{old}->#{lv} basehp=#{base} fullhp=#{total} x#{mul}")
      super
    end
  end
end
MapIDPaldeaTitan.singleton_class.prepend(PaldeaQATitanLevel::Owner) if BlueKalosAndroidBoot.owned?
