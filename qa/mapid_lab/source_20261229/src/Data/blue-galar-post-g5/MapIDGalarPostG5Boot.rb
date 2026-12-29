# INACTIVE release candidate. Append-load only after installed G4 + G5
# modules and all signed runtime geometry assets. No QA hooks or save writes.
module MapIDGalarPostG5Boot
  extend self
  def activate!
    return true if defined?(MapIDGalarPostG5Bridge) && MapIDGalarPostG5Bridge.bound?
    return false if @busy
    return false unless defined?(MapIDGalarFifthGym) && MapIDGalarFifthGym.ready?
    @busy=true
    begin
      load File.join(File.realpath("."),"Data/blue-galar-post-g5/PostG5Bridge.rb") unless defined?(MapIDGalarPostG5Bridge)
      id=BlueRegions.info("GALAR")["milestones"][5]
      raise "Unexpected Galar sixth milestone" unless id=="ROCK_ICE"
      raise "Galar integrated bind refused" unless MapIDGalarPostG5Bridge.bind!(badge6:id,enable_finale:true,enable_bay_overlay:true)
      # Separate selected encounter release; base remains available on refusal.
      begin
        runtime="Data/blue-galar-post-g5/SelectedEncounterRuntime.rb"
        raise "selected runtime SHA mismatch" unless File.file?(runtime) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(runtime))=="198412271df83de277ff8b72017f3dd60eaa39b0275e38d5a97a5736e51d3f05"
        load runtime
        MapIDGalarSelectedEncounterRuntime.bind!(release_data_sha256:"ba392a90ee932dcdbab06807332890b8408ba9f994c6577fbfd4cf7a699a9cc2",pending_data_sha256:"64034746d6f455bfe08c6c15179bd6d84419a1c7a326fb7a58e2f3cea43a7f0c",native_adapter_sha256:"80b5f841d0df3a9807995026356d5b824f7bb046bcbb432d7c23d44e7c28bf82")
        Paldea02.note("MAPID_GALAR_SELECTED_ENCOUNTERS_READY 39 masks 350 bindings") if defined?(Paldea02)
      rescue StandardError,ScriptError=>e
        Paldea02.note("MAPID_GALAR_SELECTED_ENCOUNTERS_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      end
      Paldea02.note("MAPID_GALAR_POST_G5_READY 40 maps; Finale lazy; encounter approval separate") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_POST_G5_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Boot
    def note(message)
      r=super
      MapIDGalarPostG5Boot.activate! if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarPostG5Boot::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarPostG5Boot::Boot)
