# Actor release candidate; load from current production preload only after approved clone QA.
module MapIDGalarFirstActorBoot
  extend self
  ROOT="Data/blue-galar-post-g5"
  PINS={"FirstActorSourceData.rb"=>"906f0ba0a26654fee6d650ce8e0a2199a18ddbf9f7b7b5e7b76d6c528749280d","FirstActorOverlayNative.rb"=>"e6e5027f2e5aabb6aa6e1181fb4b867f5924f18c0d0f5adf519c6b4a6a35b9ca","FirstActorOverlayRuntime.rb"=>"ea332dc073d7e258409db07cde056815c42d80566f3d44c0896d3f357caeb501","FirstActorLifecycle.rb"=>"3132611ad5d8021709e7303a1e8ae51ed6f8abb7187d38e53d757c2464e16194"}.freeze
  def activate!
    return true if @ready
    return false if @busy || !defined?(MapIDGalarSelectedEncounterRuntime) || !MapIDGalarSelectedEncounterRuntime.bound?
    @busy=true
    begin
      PINS.each{|name,digest|path="#{ROOT}/#{name}";raise "actor release pin mismatch" unless MapIDGalarEncounterBridge.validate_file(path,digest);load path}
      MapIDGalarFirstActorOverlayRuntime.setup_verified!(approved_data_sha256:"5282a2ec42d75387c163e650945709fc538a6fee45f429743efa26198fbcee5b")
      MapIDGalarFirstActorLifecycle.install!
      @ready=true
      Paldea02.note("MAPID_GALAR_FIRST_ACTOR_READY static,visible; base350") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_FIRST_ACTOR_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Hook
    def note(message)
      r=super
      MapIDGalarFirstActorBoot.activate! if message.to_s.start_with?("MAPID_GALAR_SELECTED_ENCOUNTERS_READY")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarFirstActorBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarFirstActorBoot::Hook)
MapIDGalarFirstActorBoot.activate!
