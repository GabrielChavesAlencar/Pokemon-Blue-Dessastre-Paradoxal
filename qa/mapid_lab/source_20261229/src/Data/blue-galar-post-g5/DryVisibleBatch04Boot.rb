# Inactive until explicit production lifecycle release append.
module MapIDGalarDryVisibleBatch04Boot
  extend self
  ROOT="Data/blue-galar-post-g5"
  PINS={"DryVisibleBatch04SourceData.rb"=>"af78c3d79e4f48d53ac9e8461685b57b3844cc210f716e9e7f03fdfbd9e83386","DryVisibleBatch04Catalog.rb"=>"a15b95373eb33f4f0a984cc207f693b9a64156dbe7c14edfbe394660fc72cc53","DryVisibleBatch04Runtime.rb"=>"124530b65d1c3cd157c2d56aff12f1542ebc417230f6de99ecc77e80c5259dc9"}.freeze
  def activate!
    return true if @ready
    return false if @busy || !defined?(MapIDGalarFirstActorOverlayRuntime) || !MapIDGalarFirstActorOverlayRuntime.configured? || !defined?(MapIDGalarDryVisibleBatch01Runtime) || MapIDGalarDryVisibleBatch01Runtime.source_tables_count!=22 || !defined?(MapIDGalarDryVisibleBatch03Runtime) || MapIDGalarDryVisibleBatch03Runtime.source_tables_count<=0
    @busy=true
    begin
      PINS.each{|name,digest|path="#{ROOT}/#{name}";raise "dry-visible batch file SHA" unless MapIDGalarEncounterBridge.validate_file(path,digest);load path}
      MapIDGalarDryVisibleBatch04Runtime.setup_verified!(release_sha256:"a9d0d77700c7252d38bbbbf7c850de3976c888d1aabd7a1d555cddaddc7cbfe0")
      @ready=true
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH04_READY actual climate contexts; base350") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH04_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Hook
    def note(message)
      r=super
      MapIDGalarDryVisibleBatch04Boot.activate! if message.to_s.start_with?("MAPID_GALAR_DRY_VISIBLE_BATCH03_READY")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarDryVisibleBatch04Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarDryVisibleBatch04Boot::Hook)
MapIDGalarDryVisibleBatch04Boot.activate!
