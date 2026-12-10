# Frozen scope: staging diagnostic only. Merely loading this source installs nothing.
# Call install explicitly from the authenticated provider of a disposable Verify export.
module MapIDAndroidGraphicsEntryProbe
  TARGETS = {
    276  => [28, "FRLG_Preview_Outside", 256, 16064],
    2000 => [48, "BlueLab_hoenn_RSE_Outside", 256, 28160],
    9077 => [25, "Outside", 256, 32928]
  }.freeze

  @inside_agent = 0
  @completed_agent = false
  @seen = {}
  @sink = nil

  def self.install(scene_class, travel_module, sink)
    return false if @sink || !sink.respond_to?(:call)
    return false unless scene_class.method_defined?(:createSpritesets) &&
                        scene_class.method_defined?(:map_renderer) &&
                        travel_module.respond_to?(:perform)
    @sink = sink
    scene_class.prepend(SceneObserver)
    travel_module.singleton_class.prepend(AgentObserver)
    true
  end

  def self.int(value)
    value.is_a?(Integer) && value >= 0 ? value.to_s : "-"
  end

  def self.safe(callable)
    callable.call
  rescue StandardError
    nil
  end

  def self.measure(scene, phase)
    return unless @sink && scene
    map = $game_map
    return unless map && TARGETS.key?(map.map_id)
    id = map.map_id
    slot, atlas, source_width, source_height = TARGETS[id]
    return unless map.tileset_id == slot && map.tileset_name == atlas
    renderer = scene.map_renderer
    return unless renderer && renderer.respond_to?(:tilesets)
    cache = renderer.tilesets
    return unless cache
    bitmaps = cache.instance_variable_get(:@bitmaps)
    wraps = cache.instance_variable_get(:@bitmap_wraps)
    counts = cache.instance_variable_get(:@load_counts)
    return unless bitmaps.is_a?(Hash) && wraps.is_a?(Hash) && counts.is_a?(Hash)
    bitmap = bitmaps[atlas]
    return unless bitmap
    bitmap_width = safe(-> { bitmap.width })
    bitmap_height = safe(-> { bitmap.height })
    mega = safe(-> { bitmap.mega? })
    flag = wraps[atlas]
    gpu_limit = safe(-> { Bitmap.max_size })
    wrapper_limit = safe(-> { TilemapRenderer::TilesetWrapper::MAX_TEX_SIZE })
    # Image space origin and dimensions only; no player coords, file paths, or state.
    flags = [flag, mega].map { |v| v == true ? "yes" : v == false ? "no" : "-" }
    owners = [safe(-> { cache.method(:add).owner == TilemapRenderer::TilesetBitmaps }),
              safe(-> { cache.method(:set_src_rect).owner == TilemapRenderer::TilesetBitmaps })]
    flag_owners = owners.map { |v| v == true ? "yes" : v == false ? "no" : "-" }
    values = [id, slot, source_width, source_height, bitmap_width, bitmap_height,
              gpu_limit, wrapper_limit, counts[atlas], renderer.object_id]
    output = ["MAPID_GRAPHICS_ENTRY_V1", phase, atlas, *values.map { |v| int(v) }, *flags, *flag_owners]
    key = [phase, id]
    return if @seen[key]
    @seen[key] = true
    @sink.call(output.join("\t"))
  rescue StandardError
    # A diagnostic cannot change movement, rendering, or the original exception.
    nil
  end

  def self.scene_done(scene)
    return unless @inside_agent == 0
    measure(scene, @completed_agent ? "post_agent_walk" : "no_agent_seen")
  end

  def self.agent_before
    @inside_agent += 1
  end

  def self.agent_after(result)
    @inside_agent -= 1
    return unless @inside_agent == 0 && result == true
    @completed_agent = true
    measure($scene, "after_agent")
  end

  module SceneObserver
    def createSpritesets(*args, **kwargs, &block)
      result = super
      MapIDAndroidGraphicsEntryProbe.scene_done(self)
      result
    end
  end

  module AgentObserver
    def perform(*args, **kwargs, &block)
      MapIDAndroidGraphicsEntryProbe.agent_before
      result = super
    ensure
      MapIDAndroidGraphicsEntryProbe.agent_after(result)
    end
  end
end
