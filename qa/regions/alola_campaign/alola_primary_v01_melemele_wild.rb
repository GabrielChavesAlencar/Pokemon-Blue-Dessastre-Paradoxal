# frozen_string_literal: true
require_relative "alola_primary_v01_seaward_rescue"

module BlueAlolaV01MelemeleWild
  M=BlueAlolaV01MeadowPath
  SEAWARD=BlueAlolaV01SeawardRescue
  PATH="Data/alola-primary-v01-melemele-encounters.csv"
  ACTIVE={6012=>[:north,:Land,18],6036=>[:meadow,:Land,18],6037=>[:seaward,:Cave,10]}.freeze
  EDITIONS=%w[ULTRA_SUN ULTRA_MOON].freeze
  SIZE={6012=>[43,44],6036=>[48,36],6037=>[34,27]}.freeze
  SAFE={6012=>[[1,13],[21,18]],6036=>[[46,10],[43,10],[8,30]],6037=>[[2,8],[5,8],[25,20],[29,20]]}.freeze
  class << self
    def install!
      loaded={}
      File.readlines(PATH,chomp:true).each do |line|
        area,edition,name,variant,pct,lo,hi=line.split(",")
        key=[area.to_sym,edition]
        raise "invalid Melemele encounter profile" unless ACTIVE.values.any? { |a,_,_| a==key[0] } && EDITIONS.include?(edition)
        species=name.to_sym
        form=Integer(variant)
        slot=GameData::Species.get_species_form(species,form)
        raise "missing Melemele encounter species/form #{species}/#{form}" unless slot && slot.species==species && slot.form==form
        (loaded[key]||=[]) << [Integer(pct),slot.id,Integer(lo),Integer(hi)].freeze
      end
      expected=ACTIVE.values.map(&:first).product(EDITIONS)
      raise "incomplete Melemele encounter profiles" unless loaded.keys.sort==expected.sort &&
        loaded.values.all? { |rows| rows.sum(&:first)==100 &&
          rows.all? { |chance,_,lo,hi| chance.positive? && (9..12).cover?(lo) && lo<=hi && hi==12 } }
      @tables=loaded.transform_values(&:freeze).freeze
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
    end

    def owns_map?
      $game_map && ACTIVE.key?($game_map.map_id)
    end

    def patch?(map,x,y)
      id=map.map_id
      w,h=SIZE.fetch(id)
      return false unless (1...w-1).cover?(x) && (1...h-1).cover?(y) &&
        !SAFE.fetch(id).include?([x,y]) && !map.events.values.any? { |e| e.x==x && e.y==y }
      cells=[map.data[x,y,0],map.data[x,y,1],map.data[x,y,2]]
      case id
      when 6012
        y<25 && [390,391].include?(cells[0]) && cells[1,2]==[0,0]
      when 6036
        cells==[415,0,0]
      when 6037
        cells==[612,0,0]
      end
    end

    def contract
      return nil unless @tables && owns_map? && $game_player && !$PokemonGlobal.surfing && M.ready? &&
        !$game_system.encounter_disabled && !$game_temp.player_transferring &&
        !$game_temp.in_menu && !pbMapInterpreterRunning?
      map=$game_map
      id=map.map_id
      return nil unless [map.width,map.height]==SIZE.fetch(id) && patch?(map,$game_player.x,$game_player.y)
      mark=M.state
      return nil unless mark && (id!=6037 || mark["asked_lillie"])
      area,type,rate=ACTIVE.fetch(id)
      [type,rate,@tables.fetch([area,mark["edition"]])]
    end
  end

  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01MelemeleWild.owns_map?
      !!blue_alola_v01_sync_melemele
    end

    def encounter_type
      return super unless BlueAlolaV01MelemeleWild.owns_map?
      blue_alola_v01_sync_melemele
    end

    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01MelemeleWild.owns_map?
      expected=blue_alola_v01_sync_melemele
      return nil unless expected && type==expected
      super
    end

    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01MelemeleWild.owns_map?
      expected=blue_alola_v01_sync_melemele
      return false unless expected && type==expected
      super
    end

    private

    def blue_alola_v01_sync_melemele
      contract=BlueAlolaV01MelemeleWild.contract
      if contract
        type,rate,rows=contract
        @step_chances[type]=rate
        @encounter_tables[type]=rows.map(&:dup)
        return type
      end
      data=BlueAlolaV01MelemeleWild::ACTIVE[$game_map.map_id]
      if data
        @step_chances.delete(data[1])
        @encounter_tables.delete(data[1])
      end
      nil
    end
  end
end
