# Galar opening candidate; deliberately not added to the installer or Scripts.rxdata.
# Gameplay hooks are opt-in after the actual art/collision/map-event preflight.
module BlueGalarApprovedOpening
  extend self

  STATE_IVAR = :@blue_galar_approved_opening_v1
  SLOT = "galar.postwick.starter.v1".freeze
  ACTOR_NAMES = { meeting: "GALAR_B01_LEON_STATION", yard: "GALAR_B01_LEON_STARTER_YARD" }.freeze
  MAP_SIZES = { 7000 => [51,33].freeze, 7011 => [30,26].freeze, 7001 => [56,47].freeze }.freeze
  # on_leave_map runs when a cardinal connection steps one tile beyond the map;
  # on_enter_map sees the new map and the native landing coordinates.
  CROSSINGS = {
    opening:     [[7000,32,-1,8].freeze, [7011,14,25].freeze, :outbound].freeze,
    outbound:    [[7011,17,-1,8].freeze, [7001,16,46].freeze, :at_station].freeze,
    met_leon:    [[7001,16,47,2].freeze, [7011,17,0].freeze, :inbound].freeze,
    inbound:     [[7011,14,26,2].freeze, [7000,32,0].freeze, :at_yard].freeze
  }.freeze
  PHASES = [:opening, :outbound, :at_station, :met_leon, :inbound, :at_yard, :granted].freeze
  LEVEL = 5
  MOVES = {
    GROOKEY: [:SCRATCH, :GROWL].freeze,
    SCORBUNNY: [:TACKLE, :GROWL].freeze,
    SOBBLE: [:POUND, :GROWL].freeze
  }.freeze

  # The runner fixture creates bindings only in its isolated test process.
  # The product has no caller for this method yet. A future mount must verify
  # event IDs/sprites, collision and reciprocal edges on actual compiled files.
  def attach!(meeting:, yard:, scope_ready: -> { true })
    raise ArgumentError, "invalid opening scope" unless scope_ready.is_a?(Proc)
    raise ArgumentError, "already attached" if @actors
    built = { meeting: checked_binding(meeting,7001), yard: checked_binding(yard,7000) }.freeze
    EventHandlers.add(:on_leave_map, :blue_galar_b01_depart,
                      proc { |target_id, target_map| left(target_id,target_map) })
    EventHandlers.add(:on_enter_map, :blue_galar_b01_arrive,
                      proc { |previous_id| entered(previous_id) })
    @scope_ready = scope_ready
    @actors = built
  end

  # Wire only from the genuine Galar New Game flow, after it creates the house
  # map and player/global metadata. Do not call from agent travel or Continue.
  def start_prologue!
    return false unless @actors && @scope_ready&.call == true && $game_map && $game_map.map_id == 7021 &&
                        $player && $player.party.empty? && $PokemonGlobal &&
                        !$PokemonGlobal.instance_variable_defined?(STATE_IVAR)
    write_state(:opening,nil)
    true
  end

  def phase
    s = state
    s && s.fetch(:phase)
  end

  # Call from the Action page of Leon at the station after his local scene.
  def meet_leon!(interpreter)
    return false unless phase == :at_station && valid_contact?(interpreter,:meeting)
    write_state(:met_leon,nil)
    true
  end

  # Call from the Action page in Hop's yard. Normal Essentials menus are used.
  def offer_starter!(interpreter)
    return :wrong_scene unless valid_contact?(interpreter,:yard)
    return :already_granted if phase == :granted
    return :not_ready unless phase == :at_yard && !@granting
    return :party_full if $player.party_full? || $player.party.length >= 6
    original_player,original_metadata = $player,$PokemonGlobal
    commands = MOVES.keys.map { |species| GameData::Species.get(species).name }
    commands << _INTL("Agora não")
    idx = pbMessage(_INTL("Leon: Escolha seu primeiro parceiro de Galar."),commands,-1)
    return :declined unless idx.is_a?(Integer) && idx >= 0 && idx < MOVES.size
    return :declined unless pbConfirmMessage(_INTL("Escolher {1}?",commands.fetch(idx)))
    return :wrong_scene unless $player.equal?(original_player) &&
      $PokemonGlobal.equal?(original_metadata) && valid_contact?(interpreter,:yard)
    grant!(MOVES.keys.fetch(idx))
  end

  def starter_receipt
    s = state
    (s && s[:phase] == :granted) ? s[:starter].dup.freeze : nil
  end

  # Immediate after-grant/cold-Continue proof, not the gate for repeat grants:
  # moving, evolving or releasing the partner must not let the player claim
  # another. QA should use this before changing their party.
  def starter_in_current_party?
    r = starter_receipt
    r && $player.party.count { |pkmn| pkmn.personalID == r[:personal_id] &&
      pkmn.owner.id == r[:owner_id] && pkmn.species == r[:species] } == 1
  end

  private

  def checked_binding(row,map)
    raise ArgumentError, "wrong actor map" unless row.is_a?(Hash) && row[:map] == map &&
      row[:id].is_a?(Integer) && row[:id] > 0 && row[:xy].is_a?(Array) && row[:approach].is_a?(Array)
    xy, approach = row.values_at(:xy,:approach).map(&:dup)
    w,h = MAP_SIZES.fetch(map)
    [xy,approach].each do |p|
      raise ArgumentError, "actor coordinate outside map" unless p.length == 2 &&
        p.all? { |v| v.is_a?(Integer) } && p[0].between?(0,w-1) && p[1].between?(0,h-1)
    end
    vector = {2 => [0,1],4 => [-1,0],6 => [1,0],8 => [0,-1]}[row[:direction]]
    raise ArgumentError, "actor not adjacent in facing direction" unless vector &&
      xy == [approach[0]+vector[0],approach[1]+vector[1]]
    {map: map,id: row[:id],xy: xy.freeze,approach: approach.freeze,direction: row[:direction]}.freeze
  end

  def valid_contact?(interpreter, key)
    return false unless @actors && $game_map && $game_player && $game_system &&
                        interpreter && interpreter.equal?($game_system.map_interpreter) && interpreter.running?
    a = @actors.fetch(key)
    return false unless current_map?(a[:map]) &&
      [$game_player.x,$game_player.y] == a[:approach] && $game_player.direction == a[:direction]
    native_event = $game_map.events[a[:id]]
    return false unless native_event && native_event.equal?(interpreter.get_self)
    native_event.name == ACTOR_NAMES.fetch(key) && native_event.map_id == a[:map] &&
      native_event.trigger == 0 && [native_event.x,native_event.y] == a[:xy]
  end

  def current_map?(id)
    $game_map && $game_map.map_id == id &&
      [$game_map.width,$game_map.height] == MAP_SIZES.fetch(id)
  end

  def left(target_id,target_map)
    @pending = nil
    s = state
    spec = s && CROSSINGS[s[:phase]]
    return unless @actors && spec && $game_player && current_map?(spec[0][0])
    return unless [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction] == spec[0]
    return unless target_map && target_map.map_id == target_id && target_id == spec[1][0] &&
                  [target_map.width,target_map.height] == MAP_SIZES.fetch(target_id)
    @pending = [s,$player,$PokemonGlobal,target_map]
  end

  def entered(previous_id)
    pending, @pending = @pending,nil
    s = state
    return unless pending && s.equal?(pending[0]) && $player.equal?(pending[1]) &&
                  $PokemonGlobal.equal?(pending[2]) && $game_map.equal?(pending[3]) && $game_player
    src,dst,next_phase = CROSSINGS.fetch(s[:phase])
    return unless previous_id == src[0] && current_map?(dst[0]) &&
                  [$game_map.map_id,$game_player.x,$game_player.y] == dst
    write_state(next_phase,nil)
  end

  def state
    return nil unless @scope_ready&.call == true && $PokemonGlobal && $player &&
                      $PokemonGlobal.instance_variable_defined?(STATE_IVAR)
    s = $PokemonGlobal.instance_variable_get(STATE_IVAR)
    return nil unless s.is_a?(Hash) && s.size == 4 && [:owner_id,:phase,:schema,:starter].all? { |k| s.key?(k) } &&
                      s[:schema] == 1 && s[:owner_id] == $player.id && PHASES.include?(s[:phase])
    if s[:phase] == :granted
      r = s[:starter]
      return nil unless r.is_a?(Hash) && r.size == 5 && [:level,:owner_id,:personal_id,:slot,:species].all? { |k| r.key?(k) } &&
                        r[:slot] == SLOT && r[:owner_id] == $player.id && r[:level] == LEVEL &&
                        MOVES.key?(r[:species]) && r[:personal_id].is_a?(Integer) &&
                        r[:personal_id].between?(0,0xffff_ffff)
    else
      return nil unless s[:starter].nil?
    end
    s
  end

  def write_state(phase,starter)
    raise "invalid player id" unless $player.id.is_a?(Integer)
    $PokemonGlobal.instance_variable_set(STATE_IVAR,
      {schema: 1,owner_id: $player.id,phase: phase,starter: starter}.freeze)
  end

  def grant!(choice)
    return :not_ready unless phase == :at_yard && !@granting
    return :party_full if $player.party_full? || $player.party.length >= 6
    expected = MOVES.fetch(choice)
    expected.each { |move| GameData::Move.get(move) }
    trainer,metadata = $player,$PokemonGlobal
    party = trainer.party
    before = party.dup
    partner = Pokemon.new(choice,LEVEL,trainer,false)
    partner.forget_all_moves
    expected.each { |move| partner.learn_move(move) }
    pid = partner.personalID
    return :bad_pokemon unless partner.species == choice && partner.level == LEVEL &&
      partner.moves.map(&:id) == expected && partner.owner.id == trainer.id &&
      pid.is_a?(Integer) && pid.between?(0,0xffff_ffff) &&
      before.none? { |mon| mon.personalID == pid && mon.owner.id == trainer.id }
    @granting = true
    begin
      added = pbAddToPartySilent(partner)
      # Essentials 21.1 appends synchronously. The helper must never box it or
      # replace a member. Commit only when the actual new party object exists.
      raise "starter helper changed the loaded slot" unless $player.equal?(trainer) &&
        $PokemonGlobal.equal?(metadata) && trainer.party.equal?(party)
      unchanged = before.each_with_index.all? { |p,i| party[i].equal?(p) }
      return :not_added if !added && unchanged && party.length == before.length
      raise "unexpected native party mutation" unless added && unchanged &&
        party.length == before.length+1 && party.last.equal?(partner) &&
        partner.personalID == pid && partner.owner.id == trainer.id &&
        partner.species == choice && partner.level == LEVEL
      write_state(:granted,{slot:SLOT,species:choice,level:LEVEL,personal_id:pid,owner_id:trainer.id}.freeze)
    rescue StandardError
      party.replace(before) if trainer.party.equal?(party)
      raise
    ensure
      @granting = false
    end
    :granted
  end
end
