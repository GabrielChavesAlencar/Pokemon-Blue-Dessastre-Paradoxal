# Inactive until explicit production lifecycle release append.
module MapIDGalarDryVisibleBatch01Boot
  extend self
  ROOT="Data/blue-galar-post-g5"
  PINS={"DryVisibleBatch01SourceData.rb"=>"0555f71b7efa0952b5aec0175978a2cbce2ad67b242b9f94408491e394302280","DryVisibleBatch01Catalog.rb"=>"8abe381eeaec828786e04af778ffea7f4d88d3a51d6d77200b97b90e790d8d29","DryVisibleBatch01Runtime.rb"=>"1508b56e2a863f0d763a7f8d66f4208750fc0ae43628b6b3a0c2d297b126a27e"}.freeze
  def activate!
    return true if @ready
    return false if @busy || !defined?(MapIDGalarFirstActorOverlayRuntime) || !MapIDGalarFirstActorOverlayRuntime.configured?
    @busy=true
    begin
      PINS.each{|name,digest|path="#{ROOT}/#{name}";raise "dry-visible batch file SHA" unless MapIDGalarEncounterBridge.validate_file(path,digest);load path}
      MapIDGalarDryVisibleBatch01Runtime.setup_verified!(release_sha256:"cbd3fd20a1b4901127d86c71272703436dc7cfc18ffe294f54cfc88442b56e8d")
      @ready=true
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH01_READY actual climate contexts; base350") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH01_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Hook
    def note(message)
      r=super
      MapIDGalarDryVisibleBatch01Boot.activate! if message.to_s.start_with?("MAPID_GALAR_FIRST_ACTOR_READY")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarDryVisibleBatch01Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarDryVisibleBatch01Boot::Hook)
MapIDGalarDryVisibleBatch01Boot.activate!
