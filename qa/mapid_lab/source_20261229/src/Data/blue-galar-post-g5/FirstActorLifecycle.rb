# Explicit lifecycle adapter for a future actor release. Inactive on load.
# Only production approved actor registry, no QA interpreter drain.
module MapIDGalarFirstActorLifecycle
  extend self
  def install!
    raise "actor approved registry absent" unless MapIDGalarFirstActorOverlayRuntime.configured?
    raise "duplicate actor lifecycle" if @installed
    raise "actual native save serialization API missing" unless SaveData.respond_to?(:save_to_file)
    Scene_Map.prepend(SceneHook)
    SaveData.singleton_class.prepend(SaveHook)
    @installed=true
  end
  module SceneHook
    def update(*a,&b)
      result=super
      MapIDGalarFirstActorOverlayRuntime.scene_frame!(self)
      result
    end
    def dispose(*a,&b)
      MapIDGalarFirstActorOverlayRuntime.title_exit! if $game_temp&&$game_temp.title_screen_calling
      super
    end
  end
  module SaveHook
    def save_to_file(*a,**k,&b)
      MapIDGalarFirstActorOverlayRuntime.without_transient_actor_for_save{super(*a,**k,&b)}
    end
  end
end
