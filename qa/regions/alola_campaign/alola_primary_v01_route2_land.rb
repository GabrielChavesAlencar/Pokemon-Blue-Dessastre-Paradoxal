# frozen_string_literal: true
# USUM normal Land tables only, scoped to certified approved Route 2 cells.
require_relative "alola_primary_v01_hauoli_north"
module BlueAlolaV01Route2Land
  MAP=6011
  RATE=21 # Native cadence, not represented as the 3DS encounter rate.
  CELLS={
    south: [[15,24],[15,25],[16,24],[16,25],[16,26],[17,23],[17,24],[17,25],[17,26],[17,27]],
    center_southwest: [[23,7],[28,12],[29,12]],
    north: [[34,3],[37,2]]
  }.each_with_object({}) do |(zone,around),h|
    around.each do |xy|
      raise "overlapping Route2 zone" if h.key?(xy)
      h[xy.freeze]=zone
    end
  end.freeze
  AUTHORED={
    [:south,:day] => [6,9,[[:EKANS,0,20],[:MEOWTH,1,10],[:ABRA,0,10],[:DROWZEE,0,10],[:SMEARGLE,0,10],[:MAKUHITA,0,20],[:FURFROU,0,10],[:YUNGOOS,0,10]]],
    [:south,:night] => [6,9,[[:RATTATA,1,10],[:EKANS,0,20],[:MEOWTH,1,10],[:ABRA,0,10],[:DROWZEE,0,20],[:SMEARGLE,0,10],[:MAKUHITA,0,10],[:FURFROU,0,10]]],
    [:center_southwest,:day] => [7,10,[[:SPEAROW,0,10],[:EKANS,0,20],[:GROWLITHE,0,10],[:DROWZEE,0,10],[:SMEARGLE,0,10],[:MAKUHITA,0,20],[:YUNGOOS,0,10],[:CUTIEFLY,0,10]]],
    [:center_southwest,:night] => [7,10,[[:RATTATA,1,10],[:SPEAROW,0,10],[:EKANS,0,20],[:GROWLITHE,0,10],[:DROWZEE,0,20],[:SMEARGLE,0,10],[:MAKUHITA,0,10],[:CUTIEFLY,0,10]]],
    [:north,:day] => [7,10,[[:SPEAROW,0,30],[:GROWLITHE,0,10],[:SMEARGLE,0,10],[:YUNGOOS,0,20],[:CUTIEFLY,0,30]]],
    [:north,:night] => [7,10,[[:RATTATA,1,20],[:SPEAROW,0,30],[:GROWLITHE,0,10],[:SMEARGLE,0,10],[:CUTIEFLY,0,30]]]
  }.freeze

  class << self
    def install!
      raise "invalid Route2 zone coverage" unless CELLS.size==15 && AUTHORED.size==6
      @land=AUTHORED.to_h do |key,(lo,hi,entries)|
        raise "invalid Route2 source percentages" unless entries.map { |e| e[2] }.sum==100
        [key.freeze,entries.map do |species,form,weight|
          mon=GameData::Species.get_species_form(species,form)
          raise "wrong or missing Route2 species form #{species}/#{form}" unless mon && mon.form==form
          [weight,mon.id,lo,hi].freeze
        end.freeze]
      end.freeze
      PokemonEncounters.prepend(Land) unless PokemonEncounters.ancestors.include?(Land)
    end

    def owns_map?
      $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[40,36]
    end

    def night?
      PBDayNight.isNight?(pbGetTimeNow)
    end

    def rows_here
      return nil unless @land && owns_map? && $game_player && !$PokemonGlobal&.surfing &&
        BlueAlolaV01HauoliNorth.ready?
      xy=[$game_player.x,$game_player.y]
      zone=CELLS[xy]
      return nil unless zone && $game_map.terrain_tag(*xy).land_wild_encounters
      @land.fetch([zone,night? ? :night : :day])
    end
  end

  module Land
    def encounter_possible_here?
      return super unless BlueAlolaV01Route2Land.owns_map?
      blue_alola_v01_sync_route2 && super
    end

    def encounter_type
      return super unless BlueAlolaV01Route2Land.owns_map?
      blue_alola_v01_sync_route2 ? super : nil
    end

    def choose_wild_pokemon(enc_type,chance_rolls=1)
      return super unless BlueAlolaV01Route2Land.owns_map?
      return nil unless enc_type==:Land && blue_alola_v01_sync_route2
      super
    end

    private
    def blue_alola_v01_sync_route2
      rows=BlueAlolaV01Route2Land.rows_here
      if rows
        @step_chances[:Land]=BlueAlolaV01Route2Land::RATE
        @encounter_tables[:Land]=rows.map(&:dup)
        return true
      end
      @step_chances.delete(:Land)
      @encounter_tables.delete(:Land)
      false
    end
  end
end
