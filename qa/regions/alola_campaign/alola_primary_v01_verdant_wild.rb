# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_post_recon"

module BlueAlolaV01VerdantWild
  J=BlueAlolaV01VerdantPostRecon
  MAP=6032
  FLOOR=666
  RATE=10 # Native pacing, not a claim about the 3DS step chance.
  LEVELS=8..11
  ROWS=[[:ZUBAT,0,35].freeze,[:DIGLETT,1,35].freeze,[:NOIBAT,0,30].freeze].freeze
  NARRATIVE=[[15,27],[20,5],[19,5],[21,5],[20,6],[29,22],[23,6],[23,7],
             [20,15],[5,15],[7,9]].map(&:freeze).freeze
  class << self
    def install!
      raise "invalid USUM Verdant cave rates" unless ROWS.sum { |_,_,weight| weight }==100
      @slots=ROWS.map do |species,form,weight|
        mon=GameData::Species.get_species_form(species,form)
        raise "missing Verdant wild species/form #{species}/#{form}" unless mon && mon.species==species && mon.form==form
        [weight,mon.id,LEVELS.begin,LEVELS.end].freeze
      end.freeze
      @owned_map=nil
      PokemonEncounters.prepend(Cave) unless PokemonEncounters.ancestors.include?(Cave)
    end

    def owns_map?
      m=$game_map
      m && m.map_id==MAP
    end

    def floor?(m,x,y)
      (1..34).cover?(x) && (1..27).cover?(y) && !NARRATIVE.include?([x,y]) &&
        [m.data[x,y,0],m.data[x,y,1],m.data[x,y,2]]==[FLOOR,0,0] &&
        !m.events.values.any? { |e| e.x==x && e.y==y }
    end

    def rows_here
      m=$game_map
      return nil unless @slots && owns_map? && [m.width,m.height]==[36,29] && $game_player && !$PokemonGlobal&.surfing
      state=J.state
      return nil unless state && state["seen"]
      unless @owned_map.equal?(m)
        return nil unless BlueAlolaV01VerdantOffer.verified_gallery?
        @owned_map=m
      end
      return nil unless floor?(m,$game_player.x,$game_player.y)
      @slots
    end
  end

  module Cave
    def encounter_possible_here?
      return super unless BlueAlolaV01VerdantWild.owns_map?
      blue_alola_v01_sync_verdant && super
    end

    def encounter_type
      return super unless BlueAlolaV01VerdantWild.owns_map?
      blue_alola_v01_sync_verdant ? super : nil
    end

    def choose_wild_pokemon(enc_type,chance_rolls=1)
      return super unless BlueAlolaV01VerdantWild.owns_map?
      return nil unless enc_type==:Cave && blue_alola_v01_sync_verdant
      super
    end

    def encounter_triggered?(enc_type,repel_active=false,triggered_by_step=true)
      return super unless BlueAlolaV01VerdantWild.owns_map?
      return false unless enc_type==:Cave && blue_alola_v01_sync_verdant
      super
    end

    private

    def blue_alola_v01_sync_verdant
      rows=BlueAlolaV01VerdantWild.rows_here
      if rows
        @step_chances[:Cave]=BlueAlolaV01VerdantWild::RATE
        @encounter_tables[:Cave]=rows.map(&:dup)
        return true
      end
      @step_chances.delete(:Cave)
      @encounter_tables.delete(:Cave)
      false
    end
  end
end
