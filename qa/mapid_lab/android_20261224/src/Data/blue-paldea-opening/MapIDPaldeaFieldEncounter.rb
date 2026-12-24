# Keep the encounter actually rolled by the coordinate-owned Paldea habitat.
module MapIDPaldeaFieldEncounter
  def self.step
    entry=BluePaldeaHabitat.here
    return yield if @scope || !entry
    @scope={map:$game_map,hero:$game_player,temp:$game_temp,
            xy:[$game_player.x,$game_player.y],method:entry[0],rolls:[],foes:[]}
    begin
      yield
    ensure
      @scope=nil
    end
  end

  def self.live?
    @scope && $game_map.equal?(@scope[:map]) && $game_player.equal?(@scope[:hero]) &&
      $game_temp.equal?(@scope[:temp]) && [$game_player.x,$game_player.y]==@scope[:xy] &&
      $game_temp.encounter_type==@scope[:method]
  end

  def self.exact_roll?(kind,pair)
    return false unless pair.is_a?(Array) && pair.length==2
    entry=BluePaldeaHabitat.here
    return false unless entry && entry[0]==kind
    species, level=pair
    entry[2].any? { |_,id,lo,hi| species==id && level.is_a?(Integer) && level.between?(lo,hi) }
  end

  def self.rolled(kind,pair)
    if live? && @scope[:method]==kind && exact_roll?(kind,pair)
      data=GameData::Species.get(pair[0])
      @scope[:rolls]<<[data,pair[1]]
    end
    pair
  end

  def self.generate(species,level,roaming)
    return unless !roaming && live?
    index=@scope[:rolls].index { |data,roll| data.id==species && roll==level }
    return unless index
    data,=@scope[:rolls].delete_at(index)
    mon=yield
    if [mon.species,mon.form,mon.level]!=[data.species,data.form,level]
      mon.species=data.species
      mon.form=data.form
      mon.level=level
      mon.reset_moves
      mon.calc_stats
      mon.heal
    end
    @scope[:foes]<<mon
    mon
  end

  def self.owns_authored_foe?(mon)
    live? && @scope[:foes].any? { |p| p.equal?(mon) }
  end

  module NativeTrigger
    def pbBattleOnStepTaken(repel_active)
      MapIDPaldeaFieldEncounter.step { super(repel_active) }
    end
    private :pbBattleOnStepTaken
  end
end
Object.prepend(MapIDPaldeaFieldEncounter::NativeTrigger)
