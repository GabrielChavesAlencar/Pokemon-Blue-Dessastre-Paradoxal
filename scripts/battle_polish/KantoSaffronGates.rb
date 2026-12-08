# Kanto only. The pinned FRLG 1.1 gate rooms ship as geometry-only previews
# in Blue. These small authored overlays restore their doors at runtime,
# including for a save already inside one. No MapID or Map*.rxdata changes.
module BlueKantoSaffronGates
  # gate source => [outer route source, return trigger and landing,
  #   city trigger and landing, guard, city entrances and gate landing].
  # Coordinates compared against the pinned donor's static native warps;
  # Blue IDs are only resolved from its installed Kanto manifest.
  GATES = {
    57 => [56, [4,1],  [25,32], [4,10], [28,4],  [1,5], [[28,3],[29,3]],  [4,9]],
    62 => [61, [4,10], [28,5],  [4,1],  [28,44], [7,5], [[28,45],[29,45]], [4,2]],
    108 => [107,[12,5],[3,25],  [0,5],  [52,25], [6,2], [[53,25]],       [1,5]],
    112 => [111,[0,5], [15,25], [12,5], [2,25],  [6,2], [[1,25]],        [11,5]]
  }.freeze
  CITY = 168
  CLEAR = "pilot_saffron_tea_delivered".freeze
  PREFIX = "Blue Kanto Saffron ".freeze
  EVENT_BASE = 4100
  # Only these exact K06 temporary authored events may be superseded.
  K06_GATE_SOURCES = [108, 112].freeze
  K06_LAB_MAPS = {56=>322,57=>323,61=>327,62=>328,107=>365,108=>366,111=>369,112=>370,168=>402}.freeze
  K06_PLACEHOLDER_ID = 2
  K06_PLACEHOLDER_SCRIPT = 'pbMessage(BlueKantoPilot.t("The gate to Saffron is closed. Use the Underground Path.", "A portaria de Saffron esta fechada. Use a Passagem Subterranea."))'.freeze
  SCOPE_PATHS = ["Data/blue-kanto-install.json", "Kanto pilot.json"].freeze
  SPRITES = ["FRLG_Pilot_NPC 01", "NPC 01", "NPC_HGSS_Gatehouse_Employee_Man"].freeze

  def self.kanto?
    defined?(BlueKantoPilot) && BlueKantoPilot.kanto_current?
  end

  def self.index
    return {} unless kanto?
    path = SCOPE_PATHS.find { |candidate| File.file?(candidate) }
    return {} unless path
    stat = File.stat(path)
    stamp = [path, stat.mtime, stat.size]
    unless @stamp == stamp
      data = {}
      ids = [CITY, *GATES.keys, *GATES.values.map(&:first)]
      ids.each do |source|
        target = BlueKantoPilot.kanto_map_id(source)
        return {} unless target.is_a?(Integer) && target > 0 &&
          File.file?(format("Data/Map%03d.rxdata", target)) && !data.value?(target)
        data[source] = target
      end
      @scope = data.freeze
      @k06_lab = false
      if path == SCOPE_PATHS.first && !File.symlink?(path) && data == K06_LAB_MAPS
        manifest = File.binread(path, 65537)
        @k06_lab = manifest.bytesize <= 65536 &&
          manifest.match?(/"lab_only"\s*:\s*true(?=\s*[,}])/) &&
          manifest.match?(/"mapid_runtime"\s*:\s*"BlueMapIDLabWindows-v1"(?=\s*[,}])/) &&
          manifest.match?(/"content_stage"\s*:\s*"K06_CELADON_SERVICES_CI"(?=\s*[,}])/)
      end
      @stamp = stamp
    end
    @scope
  rescue IOError, SystemCallError
    {}
  end

  def self.message(en, pt)
    pbMessage(BlueKantoPilot.t(en, pt))
  end

  def self.guard
    return false unless kanto?
    if BlueKantoPilot.progress[CLEAR] == true
      message("Guard: The way to Saffron is open.", "Guarda: O caminho para Saffron está livre.")
    elsif $bag && $bag.has?(:TEA)
      message("Guard: That's Tea! Try the door to Saffron.", "Guarda: É Chá! Vá até a porta de Saffron.")
    else
      message("Guard: Saffron is closed for now. Try the Tea at Celadon Mansion. The way back is open.",
              "Guarda: Saffron está fechada por enquanto. Procure o Chá na Mansão de Celadon. A volta está livre.")
    end
    false
  end

  # The original doors can be wall tiles. Essentials triggers their Player
  # Touch page from the preceding tile when walking into the doorway.
  def self.at_door?(player, point)
    return true if [player.x, player.y] == point
    dx, dy = STEP[player.direction]
    dx && [player.x+dx, player.y+dy] == point
  end

  # Called only by the Saffron-side door event, never from the return door.
  # Progress belongs to Kanto, not the donor's global switch 97.
  def self.enter_city?(source)
    return false unless kanto? && $game_map && $game_player &&
      GATES.key?(source) && index[source] == $game_map.map_id &&
      at_door?($game_player, GATES[source][3])
    state = BlueKantoPilot.progress
    return true if state[CLEAR] == true
    unless $bag && $bag.has?(:TEA)
      guard
      return false
    end
    return false unless $bag.remove(:TEA, 1)
    state[CLEAR] = true
    message("Guard: Thank you for the Tea! You can enter Saffron from any gate now.",
            "Guarda: Obrigado pelo Chá! Agora você pode entrar em Saffron por qualquer portaria.")
    true
  end

  def self.transfer(map_id, point, indent = 0)
    RPG::EventCommand.new(201, indent, [0, map_id, point[0], point[1], 0, 1])
  end

  def self.command(code, indent = 0, args = [])
    RPG::EventCommand.new(code, indent, args)
  end

  def self.door(id, name, point, destination, landing, gate = nil)
    event = RPG::Event.new(*point)
    event.id = id
    event.name = PREFIX + name
    page = event.pages[0]
    page.trigger = 1
    page.through = true
    page.list = if gate
      [command(111, 0, [12, "BlueKantoSaffronGates.enter_city?(#{gate})"]),
       transfer(destination, landing, 1), command(412), command(0)]
    else
      [transfer(destination, landing), command(0)]
    end
    event
  end

  def self.guard_event(id, point)
    event = RPG::Event.new(*point)
    event.id = id
    event.name = PREFIX + "Guard"
    page = event.pages[0]
    page.trigger = 0
    page.direction_fix = true
    graphic = SPRITES.find { |name| pbResolveBitmap("Graphics/Characters/#{name}") }
    page.graphic.character_name = graphic if graphic
    page.graphic.direction = 2
    page.list = [command(355, 0, ["BlueKantoSaffronGates.guard"]), command(0)]
    event
  end

  def self.k06_lab_scope?
    # The standalone K06 pilot intentionally keeps these exact gates shut.
    # Only the MapID namespace created by runtime_kanto owns this migration;
    # the original compatibility overlay is unchanged.
    !File.file?(SCOPE_PATHS.last) && index == K06_LAB_MAPS && @k06_lab == true
  end

  def self.k06_placeholder?(source, event)
    return false unless K06_GATE_SOURCES.include?(source) && event && k06_lab_scope? &&
      event.id == K06_PLACEHOLDER_ID && event.trigger == 1 &&
      [event.x,event.y] == GATES.fetch(source)[3] && event.respond_to?(:list)
    list = event.list
    list.is_a?(Array) && list.length == 2 &&
      [list[0].code,list[0].indent,list[0].parameters] == [355,0,[K06_PLACEHOLDER_SCRIPT]] &&
      [list[1].code,list[1].indent,list[1].parameters] == [0,0,[]]
  end

  def self.managed_door?(source, event)
    return false unless DOOR_NAMES.include?(event.name) && event.trigger == 1
    return true if event.id >= EVENT_BASE
    # Keep the legacy event ID stable for existing saves. Only the exact
    # replacement city-door page may use the low-ID touch retry.
    K06_GATE_SOURCES.include?(source) && event.id == K06_PLACEHOLDER_ID && k06_lab_scope? &&
      event.name == PREFIX + "City entrance" && [event.x,event.y] == GATES.fetch(source)[3] &&
      event.respond_to?(:list) && event.list.is_a?(Array) && event.list.size == 4 &&
      [event.list[0].code,event.list[0].indent,event.list[0].parameters] ==
        [111,0,[12,"BlueKantoSaffronGates.enter_city?(#{source})"]]
  end

  def self.install(map)
    return false unless map && kanto? && map.events.is_a?(Hash) &&
      defined?(RPG::Event) && defined?(RPG::EventCommand) && defined?(Game_Event)
    scope = index
    source = scope.key(map.map_id)
    return false unless GATES.key?(source) || source == CITY
    specs = []
    if source == CITY
      GATES.each do |gate, row|
        row[6].each do |at|
          specs << door(EVENT_BASE + specs.length, "City return", at, scope.fetch(gate), row[7])
        end
      end
    else
      route, outside, back, inside, arrival, guard, _entries, _gate_arrival = GATES.fetch(source)
      specs = [door(EVENT_BASE, "Route return", outside, scope.fetch(route), back),
               door(EVENT_BASE + 1, "City entrance", inside, scope.fetch(CITY), arrival, source),
               guard_event(EVENT_BASE + 2, guard)]
    end
    added = false
    specs.each do |raw|
      next unless raw.x >= 0 && raw.y >= 0 && raw.x < map.width && raw.y < map.height
      # Only the two exact source-authored K06 "temporarily closed" entries
      # are replaced. All other occupied IDs and coordinates still win.
      next if map.events[raw.id]
      occupants = map.events.values.select { |live| [live.x,live.y] == [raw.x,raw.y] }
      if raw.id == EVENT_BASE + 1 && source != CITY && occupants.length == 1 &&
         map.events[K06_PLACEHOLDER_ID].equal?(occupants.first) &&
         k06_placeholder?(source, occupants.first)
        raw.id = K06_PLACEHOLDER_ID
      else
        next unless occupants.empty?
      end
      map.events[raw.id] = Game_Event.new(map.map_id, raw, map)
      added = true
    end
    added
  end

  # The source also contains seamless visual borders touching Saffron.
  # Deny only unguarded inbound steps before Tea. Leaving the city (including
  # a legacy save on the wrong side) never requires Tea or a prior receipt.
  module BorderGuard
    def isPassableFromEdge?(x, y)
      passable = super
      return passable unless passable && $game_map && !$game_map.valid?(x, y) &&
                            BlueKantoSaffronGates.kanto?
      city = BlueKantoSaffronGates.index[BlueKantoSaffronGates::CITY]
      return passable if city.nil? || city == $game_map.map_id
      destination = getNewMap(x, y, $game_map.map_id)
      return passable unless destination && destination[0].map_id == city
      BlueKantoPilot.progress[BlueKantoSaffronGates::CLEAR] == true
    end
  end

  DOOR_NAMES = ["Route return", "City entrance", "City return"].map { |name| PREFIX + name }.freeze
  STEP = {2=>[0,1], 4=>[-1,0], 6=>[1,0], 8=>[0,-1]}.freeze

  # Essentials checks over_trigger? on a failed step, but over_trigger?
  # checks direction 0. Directional collision can make the same invisible
  # door neither step-triggerable nor bump-triggerable. Retry only our exact
  # authored door in front of the player, via the native event start.
  module DoorTouch
    def check_event_trigger_touch(dir)
      native = super
      return native if native || self != $game_player || !$game_map || !$game_system ||
        $game_system.map_interpreter.running?
      offset = BlueKantoSaffronGates::STEP[dir]
      return native unless offset
      source = BlueKantoSaffronGates.index.key($game_map.map_id)
      gates = BlueKantoSaffronGates::GATES
      return native unless gates.key?(source) || source == BlueKantoSaffronGates::CITY
      wanted_x, wanted_y = x + offset[0], y + offset[1]
      door = $game_map.events.values.find { |event|
        BlueKantoSaffronGates.managed_door?(source,event) &&
          !event.jumping? && event.at_coordinate?(wanted_x, wanted_y) }
      return native unless door
      door.start unless door.starting
      door.starting
    end
  end

  module MapSetup
    def setup(*args)
      result = super
      BlueKantoSaffronGates.install(self)
      result
    end
  end
  module SaveLoad
    def createSingleSpriteset(*args)
      maps = $map_factory && $map_factory.respond_to?(:maps) ? $map_factory.maps : nil
      target = maps && args[0].is_a?(Integer) ? maps[args[0]] : nil
      BlueKantoSaffronGates.install(target || $game_map)
      super
    end

    def createSpritesets(*args)
      maps = $map_factory && $map_factory.respond_to?(:maps) ? Array($map_factory.maps) : []
      (maps + [$game_map]).compact.uniq.each { |map| BlueKantoSaffronGates.install(map) }
      super
    end
  end
end

Game_Player.prepend(BlueKantoSaffronGates::DoorTouch) if defined?(Game_Player)
Game_Map.prepend(BlueKantoSaffronGates::MapSetup) if defined?(Game_Map)
Scene_Map.prepend(BlueKantoSaffronGates::SaveLoad) if defined?(Scene_Map)
PokemonMapFactory.prepend(BlueKantoSaffronGates::BorderGuard) if defined?(PokemonMapFactory)
