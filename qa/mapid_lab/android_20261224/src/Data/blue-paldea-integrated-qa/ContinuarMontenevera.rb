# The underlying map may have been serialized before the R2 pavement edit.
# Only the current map of an explicitly admitted West Road 8011 is eligible.
module PaldeaMonteneveraRetainedPavement
  MID = 8011
  PATH = "Data/blue-paldea-campaign-android/Map8011.rxdata".freeze
  MARKER = "41f895d8ef4bf390165c638e26b4d643e3bbb7eb9977ecfe".freeze
  PIN = "d3a122b62c8cc9bfecdf35ea3f56183117d63f87647c103cc0df3a6612ce3f22".freeze
  SIZE = [96, 53].freeze
  CELLS = [[18,21],[18,28],[19,22],[19,23],[19,24],[19,26],[19,29],[19,30],
           [19,32],[19,33],[19,36],[20,23],[20,26],[21,23],[22,23]].map(&:freeze).freeze
  SOLID = [384, 0, 0].freeze
  OPEN = [385, 0, 0].freeze

  def self.layers(table, x, y)
    [table[x,y,0], table[x,y,1], table[x,y,2]]
  end

  def self.sync(factory)
    return unless factory.is_a?(PokemonMapFactory)
    live = factory.map
    return unless live.is_a?(Game_Map) && live.map_id == MID
    return unless BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(MID)
    row = PaldeaWestRoadDraftProfile.row(MID)
    return unless row && row[:map] == PATH && row[:size] == SIZE
    return unless factory.maps.is_a?(Array) &&
      factory.maps.select { |m| m.is_a?(Game_Map) && m.map_id == MID } == [live]

    cached = live.instance_variable_get(:@map)
    return unless cached.is_a?(RPG::Map) && [cached.width, cached.height] == SIZE &&
      cached.tileset_id == row[:role].id && live.events.is_a?(Hash)
    return if live.events.values.any? { |event| CELLS.include?([event.x, event.y]) }
    existing = CELLS.map { |x,y| layers(cached.data, x, y) }
    return unless existing.all? { |cell| cell == SOLID || cell == OPEN }
    pending = CELLS.zip(existing).filter_map { |xy, cell| xy if cell == SOLID }
    return if pending.empty?

    guard = PaldeaAndroidDisposableProfile
    guard.assert_copy!(BlueKalosAndroidBoot::ROOT, MARKER)
    source = Marshal.load(guard.verify!(PATH, PIN, BlueMapIDKalosStartSeal.crypto, 1_000_000))
    return unless source.is_a?(RPG::Map) && [source.width, source.height] == SIZE &&
      source.tileset_id == row[:source_role] && source.events.is_a?(Hash) &&
      source.events.values.none? { |event| CELLS.include?([event.x, event.y]) } &&
      CELLS.all? { |x,y| layers(source.data, x, y) == OPEN }

    applied = []
    begin
      pending.each do |x,y|
        applied << [x,y]
        cached.data[x,y,0] = OPEN[0]
      end
    rescue StandardError
      applied.reverse_each { |x,y| cached.data[x,y,0] = SOLID[0] }
      raise
    end
    true
  rescue StandardError, ScriptError
    false
  end

  def load_map(*args, **kwargs, &block)
    PaldeaMonteneveraRetainedPavement.sync($map_factory)
    super(*args, **kwargs, &block)
  end

  def self.install!
    return false unless BlueKalosAndroidBoot.owned? && PaldeaIntegrated.approved?(MID)
    target = Game.singleton_class
    return false unless target.method_defined?(:load_map)
    target.prepend(self) unless target.ancestors.include?(self)
    true
  end
end
