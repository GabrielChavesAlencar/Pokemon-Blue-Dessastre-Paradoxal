# QA compatibility for the shipped Advanced AI Illusion source (SHA256 1a52bc3c...eb3199).
# The Android require "set" can return without defining Set. Scope fallback to this plugin.
module PaldeaQASeginBattleDiagnostics
  module TimedEvent
    def challenge(role,crew,**opts)
      return super unless role==:bell && crew==:segin &&
        PaldeaStarfall.owned?(role,crew,opts[:map],opts[:event],opts[:id],opts[:player])
      waves=0
      fight=opts.fetch(:battle)
      traced=opts.merge(battle:->(tag,team) do
        waves+=1
        verdict=fight.call(tag,team)
        Paldea02.note("SEGIN_QA_WAVE_END count=#{waves} verdict=#{verdict.inspect}")
        verdict
      end)
      result=super(role,crew,**traced)
      Paldea02.note("SEGIN_QA_BARRAGE_RESULT #{result.inspect} waves=#{waves}")
      result
    end

    def on_event(id,event,role,crew=nil)
      watched=$game_map && $game_map.map_id==8058 && id==2 && role==:bell && crew==:segin
      super
    rescue StandardError, ScriptError=>e
      Paldea02.fail_at("SEGIN_QA_EVENT_CAUSE",e) if watched
      raise
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(AdvancedAI::IllusionPerception)
    owner=AdvancedAI::IllusionPerception
    # Ruby can report an autoload as defined although Android cannot load it.
    # Resolve it and recover only inside the plugin namespace.
    begin
      set=owner.const_get(:Set,false)
    rescue NameError, LoadError
      set=nil
    end
    unless set
      begin
        set=Object.const_get(:Set,false)
      rescue NameError, LoadError
        set=nil
      end
      unless set.respond_to?(:new)
        set=Class.new do
          def initialize; @members={}; end
          def <<(entry); @members[entry]=true; self; end
          def include?(entry); @members.key?(entry); end
        end
      end
      owner.const_set(:Set,set)
    end
    temp=set.new
    raise "broken Illusion Set" unless (temp << 5 << 5).equal?(temp) && temp.include?(5) && !temp.include?(6)
    battle=Object.new
    actor=Struct.new(:battle,:pokemon).new(battle,Struct.new(:personalID).new(171717))
    begin
      raise "unexpected Illusion mark" if owner.exposed?(actor)
      owner.mark_exposed(actor)
      raise "missing Illusion mark" unless owner.exposed?(actor)
    ensure
      owner.clear_for_battle(battle)
    end
    raise "Illusion mark leaked" if owner.exposed?(actor)
    PaldeaStarfall.singleton_class.prepend(TimedEvent) unless PaldeaStarfall.singleton_class.ancestors.include?(TimedEvent)
    Paldea02.note("SEGIN_QA_ILLUSION_SET_OK")
    true
  rescue StandardError=>e
    Paldea02.fail_at("SEGIN_QA_COMPAT_FAIL",e)
    false
  end
end
PaldeaQASeginBattleDiagnostics.bind!
