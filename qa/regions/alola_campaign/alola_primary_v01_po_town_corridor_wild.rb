# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_corridor"
module BlueAlolaV01PoCorridorWild
  T=BlueAlolaV01PoTownCorridor
  MEADOW,ROAD=6068,6026
  READ={
    meadow:{day:[[:LEDIAN,0,20]],night:[[:ARIADOS,0,20]]},
    road:{
      day:[[:FEAROW,0,20],[:LEDIAN,0,20],[:SCRAGGY,0,40],[:GUMSHOOS,0,20]],
      night:[[:RATICATE,1,20],[:FEAROW,0,30],[:ARIADOS,0,20],[:SCRAGGY,0,30]],
    },
  }.freeze
  COMMON=[[:FLOETTE,0,20],[:ORICORIO,0,20],[:RIBOMBEE,0,20]].freeze
  VARIANT={"ULTRA_SUN"=>[:COTTONEE,0,20],"ULTRA_MOON"=>[:PETILIL,0,20]}.freeze
  class << self
    def install!
      @rows={}
      [MEADOW,ROAD].each do |mid|
        VARIANT.each do |edition,fit|
          [:day,:night].each do |t|
            a=mid==MEADOW ? (READ[:meadow][t]+COMMON+[fit]) : READ[:road][t]
            raise "Ula'ula ecology rate not 100" unless a.sum(&:last)==100
            @rows[[mid,edition,t]]=a.map do |species,form,w|
              v=GameData::Species.get_species_form(species,form)
              raise "Missing Ula'ula species #{species}/#{form}" unless v && v.species==species && v.form==form
              [w,v.id,33,36].freeze
            end.freeze
          end
        end
      end
      @rows.freeze
      PokemonEncounters.prepend(Override) unless PokemonEncounters.ancestors.include?(Override)
    end
    def owns?; $game_map && [MEADOW,ROAD].include?($game_map.map_id); end
    def period; PBDayNight.isNight? ? :night : :day; end
    def habitat?(m,x,y)
      return false unless [m.width,m.height]==(m.map_id==MEADOW ? [52,43] : [48,38]) &&
        (1...m.width-1).cover?(x) && (1...m.height-1).cover?(y) && m.data[x,y,1]==0 && m.data[x,y,2]==0 &&
        !m.events.values.any? { |e| e.x==x && e.y==y }
      t=m.data[x,y,0]
      m.map_id==MEADOW ? t==415 : ([390,391].include?(t) && (x<29 || y>25))
    end
    def contract
      return nil unless owns? && @rows && T.ready? && $game_player && !$PokemonGlobal.surfing &&
        !$game_system.encounter_disabled && !$game_temp.player_transferring && !$game_temp.in_menu && !pbMapInterpreterRunning?
      m=$game_map
      return nil unless habitat?(m,$game_player.x,$game_player.y)
      st=BlueAlolaV01MeadowPath.state
      st && @rows[[m.map_id,st["edition"],period]]
    end
  end
  module Override
    def encounter_possible_here?
      return super unless BlueAlolaV01PoCorridorWild.owns?
      !!blue_alola_v01_bind_po_corridor
    end
    def encounter_type
      return super unless BlueAlolaV01PoCorridorWild.owns?
      blue_alola_v01_bind_po_corridor
    end
    def choose_wild_pokemon(type,rolls=1)
      return super unless BlueAlolaV01PoCorridorWild.owns?
      type==:Land && blue_alola_v01_bind_po_corridor ? super : nil
    end
    def encounter_triggered?(type,repel=false,step=true)
      return super unless BlueAlolaV01PoCorridorWild.owns?
      type==:Land && blue_alola_v01_bind_po_corridor ? super : false
    end
    private
    def blue_alola_v01_bind_po_corridor
      pool=BlueAlolaV01PoCorridorWild.contract
      if pool
        @step_chances[:Land]=18
        @encounter_tables[:Land]=pool.map(&:dup)
        return :Land
      end
      @step_chances.delete(:Land)
      @encounter_tables.delete(:Land)
      nil
    end
  end
end
