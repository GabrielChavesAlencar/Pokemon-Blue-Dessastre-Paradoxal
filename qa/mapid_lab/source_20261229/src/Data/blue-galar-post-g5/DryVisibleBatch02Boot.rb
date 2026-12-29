# Inactive until explicit production lifecycle release append.
module MapIDGalarDryVisibleBatch02Boot
  extend self
  ROOT="Data/blue-galar-post-g5"
  PINS={"DryVisibleBatch02SourceData.rb"=>"ca65491360dbfb7cecd1be5c30d33f9f50002a2bb2c46c5beb970b72c3edd9b4","DryVisibleBatch02Catalog.rb"=>"31144f214050d39c50ea7086d1b9cee258521bae19f3508a701d529d3561132d","DryVisibleBatch02Runtime.rb"=>"c1d53ac6bff278e3d784b9d99f0722bab77cb37ef10c7708489a9f7ff5e350a3"}.freeze
  def activate!
    return true if @ready
    return false if @busy || !defined?(MapIDGalarFirstActorOverlayRuntime) || !MapIDGalarFirstActorOverlayRuntime.configured? || !defined?(MapIDGalarDryVisibleBatch01Runtime) || MapIDGalarDryVisibleBatch01Runtime.source_tables_count!=22
    @busy=true
    begin
      PINS.each{|name,digest|path="#{ROOT}/#{name}";raise "dry-visible batch file SHA" unless MapIDGalarEncounterBridge.validate_file(path,digest);load path}
      MapIDGalarDryVisibleBatch02Runtime.setup_verified!(release_sha256:"3283aff7c1b47ffd495dfa2c399038af6e927d3acdceef6f4af392b6ebdec372")
      @ready=true
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH02_READY actual climate contexts; base350") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_DRY_VISIBLE_BATCH02_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Hook
    def note(message)
      r=super
      MapIDGalarDryVisibleBatch02Boot.activate! if message.to_s.start_with?("MAPID_GALAR_DRY_VISIBLE_BATCH01_READY")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarDryVisibleBatch02Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarDryVisibleBatch02Boot::Hook)
MapIDGalarDryVisibleBatch02Boot.activate!
