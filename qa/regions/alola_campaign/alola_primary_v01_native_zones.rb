# frozen_string_literal: true
# QA-only scoped adapter reproducing the two currently unambiguous USUM zones.
require_relative "alola_starter_event"

module AlolaPrimaryZones
  MAP = 6010
  TYPES = %w[west_and_near_iki outskirts].freeze
  # Essentials' usual land trigger baseline; not presented as a 3DS rate.
  TRIGGER = 21

  def self.load_table(path)
    @cells = {}
    @rows = {}
    File.readlines(path, chomp:true).each do |line|
      kind, *f = line.split(",")
      if kind == "C" && f.length == 3
        x, y = f.first(2).map { |v| Integer(v,10) }
        zone = f[2]
        raise "unexpected patch coordinate" unless x.between?(0,67) && y.between?(0,64) &&
            TYPES.include?(zone) && !@cells.key?([x,y])
        @cells[[x,y]] = zone
      elsif kind == "E" && f.length == 7
        zone,time,spec,form,weight,lo,hi = f
        raise "unexpected encounter row" unless TYPES.include?(zone) && %w[day night].include?(time)
        form,weight,lo,hi = [form,weight,lo,hi].map { |v| Integer(v,10) }
        mon = GameData::Species.get_species_form(spec.to_sym,form)
        raise "incorrect or missing species form: #{spec}/#{form}" unless mon && mon.form == form
        (@rows[[zone,time]] ||= []) << [weight,mon.id,lo,hi]
      else
        raise "unrecognized zone row"
      end
    end
    raise "unexpected encounter coverage" unless @cells.size == 78 && @rows.size == 4 &&
         @rows.values.all? { |rows| rows.sum { |r| r[0] } == 100 }
  end

  def self.owns_map?
    AlolaStarterEvent.primary_layout?
  end

  def self.starter_selected?
    return false unless $PokemonGlobal && $player
    journey = $PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    return false unless journey.is_a?(Hash) && journey["trainer"] == $player.id
    status, _ = AlolaStarterTransaction.plan(owner:journey["owner"],edition:journey["edition"],
      entry: :new_game,region: :alola,map_id:MAP,event: :route_01_starter_choice,
      receipt:AlolaStarterEvent.receipt, party_size:$player.party.size,capacity:6,choice:nil)
    status == :already_granted
  end

  def self.night?
    PBDayNight.isNight?(pbGetTimeNow)
  end

  def self.current_land_rows
    return nil unless @cells && owns_map? && $game_player && !$PokemonGlobal&.surfing && starter_selected?
    x,y = $game_player.x,$game_player.y
    zone = @cells[[x,y]]
    return nil unless zone && $game_map.terrain_tag(x,y).land_wild_encounters
    @rows.fetch([zone,night? ? "night" : "day"])
  end

  module LandOverlay
    # The stock engine still owns cadence, Repel, charm/abilities and selection.
    # No Water/Surf table or fallback Land table is added to Map6010.
    def encounter_possible_here?
      return super unless AlolaPrimaryZones.owns_map?
      blue_alola_sync_land && super
    end

    def encounter_type
      return super unless AlolaPrimaryZones.owns_map?
      blue_alola_sync_land ? super : nil
    end

    def choose_wild_pokemon(enc_type, chance_rolls = 1)
      return super unless AlolaPrimaryZones.owns_map?
      return nil unless enc_type == :Land && blue_alola_sync_land
      super
    end

    private

    def blue_alola_sync_land
      rows = AlolaPrimaryZones.current_land_rows
      if rows
        @step_chances[:Land] = AlolaPrimaryZones::TRIGGER
        @encounter_tables[:Land] = rows.map(&:dup)
      else
        @step_chances.delete(:Land)
        @encounter_tables.delete(:Land)
        return false
      end
      true
    end
  end

  def self.install!
    PokemonEncounters.prepend(LandOverlay) unless PokemonEncounters.ancestors.include?(LandOverlay)
  end
end
