# Detached Nuvema event handler; not loaded or enabled by the installer.
module BlueUnovaMapIDPhysicalGift
  REGION = "UNOVA".freeze
  SPECIES = [:SNIVY,:TEPIG,:OSHAWOTT].freeze
  MAP,EVENT = 4000,2
  GIFT = [8,5].freeze
  APPROACH = [8,6,8].freeze

  def self.eligible?
    return false unless defined?(BlueMapIDLabRegionalStart) && defined?(BlueRegions) &&
                        BlueMapIDLabRegionalStart.prologue_pending?(REGION)
    snap = BlueRegions.snapshot
    return false unless snap.is_a?(Hash) && snap.values_at("initial","current")==[REGION,REGION]
    return false unless $game_map && $game_map.map_id==MAP && $game_player &&
                        [$game_player.x,$game_player.y,$game_player.direction]==APPROACH &&
                        $player && $player.party.is_a?(Array) && !$player.party.frozen? && $player.party.empty?
    event=$game_map.events[EVENT]
    runner=pbMapInterpreter
    event && runner && runner.instance_variable_get(:@event_id)==EVENT &&
      [event.x,event.y]==GIFT && event.trigger==0 &&
      event.list.count { |cmd| cmd.code==355 && cmd.parameters==["BlueUnovaMapIDPhysicalGift.play"] }==1
  end

  def self.play
    return false if @playing || !eligible?
    @playing=true
    begin
      options=SPECIES.map { |pokemon| GameData::Species.get(pokemon).name }
      picked=pbMessage(_INTL("A professora Juniper deixou um presente para você."),options+[_INTL("Voltar")],3)
      return false unless picked.is_a?(Integer) && picked.between?(0,2) && eligible?
      mon=Pokemon.new(SPECIES.fetch(picked),5)
      party=$player.party
      party << mon
      unless BlueMapIDLabRegionalStart.record_prologue_starter!(REGION,mon)
        party.delete_if { |entry| entry.equal?(mon) }
        return false
      end
      $player.pokedex.register(mon)
      $player.pokedex.set_owned(mon.species)
      true
    ensure
      @playing=false
    end
  end
end
