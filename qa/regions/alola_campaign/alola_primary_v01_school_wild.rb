# frozen_string_literal: true
# Isolated 6030 projection of USUM Schoolyard Land encounter rules.
# The native engine still handles cadence, Repel, species selection and capture.
module BlueAlolaV01SchoolWild
  MAP=6030
  RATE=21
  ROWS=[[:MEOWTH,1,50],[:MAGNEMITE,0,10],[:GRIMER,1,10],[:ZORUA,0,30]].map(&:freeze).freeze
  class << self
    def load_coordinates(file, reserved:)
      raise "Schoolyard footprint count invalid" unless reserved.is_a?(Array) && reserved.uniq.size==reserved.size
      paths=File.readlines(file,chomp:true).map do |line|
        a=line.split(",")
        raise "invalid School grass coordinate" unless a.size==2
        p=a.map { |v| Integer(v,10) }
        raise "School grass outside its approved zone" unless p[0].between?(2,5) && p[1].between?(11,24)
        p.freeze
      end
      raise "School native grass proof invalid" unless paths.uniq.length==paths.length &&
        paths.size+reserved.size==50 && (paths & reserved).empty?
      entries=ROWS.map do |species,form,weight|
        mon=GameData::Species.get_species_form(species,form)
        raise "School encounter form not installed: #{species}/#{form}" unless mon && mon.form==form
        [weight,mon.id,5,8].freeze
      end
      @land=entries.freeze
      @coords=paths.to_h { |xy| [xy,true] }.freeze
    end
    def owns_map?
      $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[36,29]
    end
    def rows_here
      return nil unless @coords && $game_player && !$PokemonGlobal&.surfing &&
        BlueAlolaV01School.welcomed?
      x,y=$game_player.x,$game_player.y
      return nil unless @coords[[x,y]] && $game_map.terrain_tag(x,y).land_wild_encounters
      @land
    end
    def install!
      PokemonEncounters.prepend(SchoolLand) unless PokemonEncounters.ancestors.include?(SchoolLand)
    end
  end

  module SchoolLand
    def encounter_possible_here?
      return super unless BlueAlolaV01SchoolWild.owns_map?
      sync_school_land && super
    end

    def encounter_type
      return super unless BlueAlolaV01SchoolWild.owns_map?
      sync_school_land ? super : nil
    end

    def choose_wild_pokemon(enc_type,chance_rolls=1)
      return super unless BlueAlolaV01SchoolWild.owns_map?
      return nil unless enc_type==:Land && sync_school_land
      super
    end

    private
    def sync_school_land
      table=BlueAlolaV01SchoolWild.rows_here
      if table
        @step_chances[:Land]=BlueAlolaV01SchoolWild::RATE
        @encounter_tables[:Land]=table.map(&:dup)
        return true
      end
      @step_chances.delete(:Land)
      @encounter_tables.delete(:Land)
      false
    end
  end
end
