# Geosenge's per-save legendary choice. This source is not mounted on any map.
# The future approved adapter must provide a verified binding for the physical
# chamber. This file invokes no battle, performs no transfer, and awards no item.
module BlueKalosFlareLegendary
  KEY = "kalos_flare_legendary_v1".freeze
  SPECIES = %w[XERNEAS YVELTAL].freeze
  SITE_FIELDS = %w[site_key map_id event_id event_name x y].freeze
  Ticket = Struct.new(:local, :record, :site, :stage, :map, :actor, :player,
                      :storage, :container, :pokemon, :global)
  private_constant :Ticket

  def self.flags
    return nil unless defined?(BlueKalosFlareHQ) && BlueKalosFlareHQ.perimeter_clear?
    local = BlueKalosFlareHQ.flags
    local if local.is_a?(Hash)
  end

  def self.site_fields_valid?(site)
    return false unless site.is_a?(Hash) && site.keys.sort_by(&:to_s) == SITE_FIELDS.sort &&
                        site["site_key"].is_a?(String) && !site["site_key"].empty? &&
                        site["event_name"].is_a?(String) && !site["event_name"].empty?
    %w[map_id event_id].all? { |key| site[key].is_a?(Integer) && site[key] > 0 } &&
      %w[x y].all? { |key| site[key].is_a?(Integer) && site[key] >= 0 }
  end

  def self.copy_site(site)
    site.transform_values { |value| value.is_a?(String) ? value.dup : value }
  end

  def self.site_contact
    return nil unless defined?(BlueKalosFlareLegendarySite) &&
                      BlueKalosFlareLegendarySite.respond_to?(:verified_binding)
    # No generic default, no inference from the current map ID. This provider
    # must authenticate installed assets and supply the exact authored event.
    site = BlueKalosFlareLegendarySite.verified_binding
    return nil unless site_fields_valid?(site)
    map, actor = $game_map, $game_player
    return nil unless map && map.map_id == site["map_id"] && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[site["event_id"]]
    return nil unless event && event.id == site["event_id"] && event.map_id == site["map_id"] &&
                      event.name == site["event_name"] && [event.x, event.y] == [site["x"], site["y"]] &&
                      actor.pbFacingEvent(true).equal?(event)
    copy_site(site)
  end

  def self.other(choice)
    SPECIES.find { |species| species != choice } if SPECIES.include?(choice)
  end

  def self.record(local)
    return nil unless local
    row = local[KEY]
    return nil unless row.is_a?(Hash) && row["schema"] == 1 && SPECIES.include?(row["choice"]) &&
                      site_fields_valid?(row["site"])
    return nil unless [nil, row["choice"]].include?(row["climax"]) &&
                      [nil, other(row["choice"])].include?(row["revisit"])
    return nil if row["revisit"] && !row["climax"]
    pending = row["pending_review"]
    return nil unless pending.nil? ||
                      (pending == "climax" && !row["climax"]) ||
                      (pending == "revisit" && row["climax"] && !row["revisit"])
    row
  end

  # The authored Hall's local archive persists independently of the active
  # attempt. It proves Diantha and the captured party from the same run.
  # AZ, a global champion flag and victories in other Leagues are irrelevant.
  def self.kalos_league_cleared?(local)
    return false unless local && flags.equal?(local) && defined?(BlueKalosLeagueHall)
    !!BlueKalosLeagueHall.archive(local)
  end

  def self.choose(species)
    local, site = flags, site_contact
    return false unless local && site && SPECIES.include?(species) && !local.key?(KEY)
    local[KEY] = {"schema" => 1, "choice" => species.dup, "site" => site,
                  "climax" => nil, "revisit" => nil, "pending_review" => nil}
    true
  end

  def self.stage(local, row, site)
    return nil unless row && site && row["site"] == site && !row["pending_review"]
    return "climax" unless row["climax"]
    return nil if row["revisit"] || !kalos_league_cleared?(local)
    "revisit"
  end

  def self.species_for(row, current_stage)
    return row["choice"] if current_stage == "climax"
    return other(row["choice"]) if current_stage == "revisit"
    nil
  end

  def self.species_here
    local, site = flags, site_contact
    row = record(local)
    current_stage = stage(local, row, site)
    species_for(row, current_stage)
  end

  # An active region storage wrapper may change the underlying shared
  # container. Do not use an identity or capacity from a different region.
  def self.container_for(storage)
    return nil unless storage
    current = storage.respond_to?(:getCurrentStorage) ? storage.getCurrentStorage : storage
    current if current && current.respond_to?(:maxBoxes) &&
               current.respond_to?(:maxPokemon) && current.respond_to?(:[])
  end

  def self.inventory(player, container, pokemon)
    return nil unless player && player.respond_to?(:party_full?) &&
                      player.respond_to?(:party) && player.party.is_a?(Array) && container
    full = player.party_full?
    return nil unless [true, false].include?(full)
    boxes = container.maxBoxes
    return nil unless boxes.is_a?(Integer) && boxes.between?(1, 200)
    count = player.party.count { |member| member.equal?(pokemon) }
    space = !full
    boxes.times do |box|
      slots = container.maxPokemon(box)
      return nil unless slots.is_a?(Integer) && slots.between?(1, 200)
      slots.times do |index|
        member = container[box, index]
        count += 1 if member.equal?(pokemon)
        space = true if member.nil?
      end
    end
    {count: count, space: space}
  rescue ArgumentError, IndexError, NoMethodError, TypeError
    nil
  end

  def self.begin_attempt(pokemon)
    return nil if @ticket
    local, site = flags, site_contact
    row = record(local)
    current_stage = stage(local, row, site)
    expected = species_for(row, current_stage)
    return nil unless expected && pokemon && pokemon.respond_to?(:species) &&
                      pokemon.species.to_s == expected
    player, storage = $player, $PokemonStorage
    container = container_for(storage)
    observed = inventory(player, container, pokemon)
    return nil unless observed && observed[:space] && observed[:count] == 0
    # Ticket is volatile and owned by this module. It is never serialized.
    @ticket = Ticket.new(local, row, site, current_stage, $game_map, $game_player,
                         player, storage, container, pokemon, $PokemonGlobal).freeze
  end

  def self.ticket_context?(ticket)
    return false unless @ticket && @ticket.equal?(ticket) && flags.equal?(ticket.local) &&
                        record(ticket.local).equal?(ticket.record) &&
                        $game_map.equal?(ticket.map) && $game_player.equal?(ticket.actor) &&
                        $player.equal?(ticket.player) && $PokemonGlobal.equal?(ticket.global) &&
                        $PokemonStorage.equal?(ticket.storage) &&
                        container_for(ticket.storage).equal?(ticket.container)
    site = site_contact
    site == ticket.site && stage(ticket.local, ticket.record, site) == ticket.stage &&
      ticket.pokemon.species.to_s == species_for(ticket.record, ticket.stage)
  end

  # The future adapter calls this immediately before starting the native
  # encounter. It must still own the same site, player, party/Box context.
  def self.authorize_native(ticket)
    return false unless ticket_context?(ticket) && !@authorized
    current = inventory(ticket.player, ticket.container, ticket.pokemon)
    return false unless current && current[:space] && current[:count] == 0
    @authorized = ticket
    true
  end

  def self.abort(ticket)
    return false unless @ticket && @ticket.equal?(ticket)
    @ticket = nil
    @authorized = nil
    true
  end

  def self.mark_for_review(ticket)
    return unless $PokemonGlobal.equal?(ticket.global) &&
                  record(ticket.local).equal?(ticket.record) && ticket.record[ticket.stage].nil?
    ticket.record["pending_review"] = ticket.stage
  end

  def self.finish_attempt(ticket, result)
    return :unbound unless @ticket && @ticket.equal?(ticket)
    begin
      return :unbound unless @authorized.equal?(ticket)
      current = inventory(ticket.player, ticket.container, ticket.pokemon)
      unless result.is_a?(Integer) && result == 4
        return :retry unless current && current[:count] > 0
        mark_for_review(ticket)
        return :review
      end
      # A battle reporting capture without reliable custody must not create
      # a second Pokémon. Keep the stage incomplete for review, never guess
      # the result or begin another encounter from that save automatically.
      unless ticket_context?(ticket) && current && current[:count] == 1
        mark_for_review(ticket)
        return :review
      end
      ticket.record[ticket.stage] = species_for(ticket.record, ticket.stage).dup
      :captured
    ensure
      abort(ticket)
    end
  end
end
