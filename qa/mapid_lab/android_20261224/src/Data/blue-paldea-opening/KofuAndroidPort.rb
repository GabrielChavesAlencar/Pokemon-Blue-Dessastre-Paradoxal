# Kofu/West Android dry-run bridge. The production bootstrap is not modified.
# Only append Cortondo event 11 after the regional maps and scripts validate.
module PaldeaKofuAndroidPort
  NEW_MAPS = [8006, 8007, 8018, 8034].freeze
  CORTONDO = 8003
  DOOR_ID = 11
  STANCE = [1, 23].freeze
  POSITION = [0, 23].freeze
  LANDING = [0, 8018, 100, 62, 4, 0].freeze
  NAME = "Paldea: Cortondo road to West Province One [QA]".freeze
  GUARD = "PaldeaWestOneFromCortondo.guard?(@event_id,get_character(0))".freeze
  # These cells are exactly the verified Windows donor path, excluding
  # the five cells already walkable in the current Android map.
  WEST_WALK = [
    [1,23], [1,24], [2,24], [3,24], [4,24], [5,24], [6,24],
    [7,24], [8,24], [9,24], [10,24], [11,24], [12,24], [13,24],
    [14,24], [15,24], [16,24], [17,24], [18,24], [19,24], [20,24],
    [20,25], [20,26], [20,27], [21,27], [22,27], [22,28], [23,28],
    [23,29], [24,29], [24,30], [25,30], [26,30], [26,31], [27,31],
    [28,31], [29,31], [30,31]
  ].map(&:freeze).freeze

  def self.loaded?(id)
    defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(id)
  end

  def self.port_active?
    @mounted == true && NEW_MAPS.all? { |id| loaded?(id) }
  end

  def self.event_shape(event)
    [event.id, event.name, event.x, event.y,
     event.pages.map { |page| [page.trigger, page.list.map { |entry|
       [entry.code, entry.indent, entry.parameters]
     }] }]
  end

  def self.build_door
    event = RPG::Event.new(*POSITION)
    event.id = DOOR_ID
    event.name = NAME
    page = event.pages.fetch(0)
    page.trigger = 0
    page.list = [[111,0,[12,GUARD]], [201,1,LANDING.dup], [412,0,[]], [0,0,[]]].map { |spec|
      RPG::EventCommand.new(*spec)
    }
    event
  end

  def self.merge_cortondo_door!(map)
    return map unless port_active?
    raise "Kofu Android Cortondo dimensions changed" unless [map.width, map.height] == [110, 50]
    expected = build_door
    occupied = map.events.values.any? { |entry|
      [entry.x, entry.y] == POSITION && entry.id != DOOR_ID
    }
    raise "Kofu Android Cortondo gate tile now occupied" if occupied
    current = map.events[DOOR_ID]
    if current && event_shape(current) != event_shape(expected)
      raise "Kofu Android Cortondo event 11 identity conflict"
    end
    raw = map.data
    changes = WEST_WALK.select { |(x,y)|
      layers = (0..2).map { |z| raw[x,y,z] }
      unless layers == [384,0,0] || layers == [385,0,0]
        raise "Kofu Android Cortondo west route tile changed"
      end
      layers.first == 384
    }
    changes.each { |(x,y)| raw[x,y,0] = 385 }
    map.events[DOOR_ID] = expected unless current
    map
  end

  module NativeCortondo
    def read_owned_map(id, &reader)
      map = super
      id == CORTONDO ? PaldeaKofuAndroidPort.merge_cortondo_door!(map) : map
    end
  end

  # Invoke only in the disposable Android candidate, once the game's own
  # database and the sealed Kofu modules are loaded. Fail closed on conflicts.
  def self.mount!(approved_copy:)
    return false unless approved_copy.equal?(true)
    return port_active? if @mounted
    return false unless loaded?(CORTONDO) && NEW_MAPS.all? { |id| loaded?(id) }
    return false unless defined?(PaldeaKofuAdmission) && PaldeaKofuAdmission.preflight?
    return false unless defined?(PaldeaWestOneFromCortondo) && defined?(PaldeaKofuMarket) &&
                        defined?(PaldeaCascarrafaKofu) && defined?(PaldeaLegendsTrail) && defined?(PaldeaAsadoTitan)
    return false unless defined?(GameData::TerrainTag) && defined?(PaldeaWestTerrain)
    return false unless PaldeaWestTerrain.activate!(GameData::TerrainTag, approved_copy: true)
    # Essentials normalizes bag contents against GameData. Register only the
    # definitions, before Continue can inspect a save from this test profile.
    # Neither call grants the wallet or TM, nor touches the player's bag.
    return false unless PaldeaKofuMarket.item && PaldeaCascarrafaKofu.prepare_tm
    return false unless PaldeaKofuExactDuel.install!
    eigenclass = BluePocoPaldeaNative.singleton_class
    eigenclass.prepend(NativeCortondo) unless eigenclass.ancestors.include?(NativeCortondo)
    @mounted = true
    true
  end
end
