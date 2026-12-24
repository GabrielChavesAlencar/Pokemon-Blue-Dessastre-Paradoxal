# The host _INTL clones a frozen template and then interpolates it with gsub!.
# Preserve native lookup and replacement, but allocate mutable text before interpolation.
module PaldeaQAStarLocalizedReward
  module Scope
    def present_gift(crew=nil)
      super
    rescue StandardError, ScriptError=>e
      Paldea02.fail_at("STAR_QA_REWARD_CAUSE",e)
      raise
    end

    private
    def _INTL(message,*args)
      return super if args.empty?
      localized=super(message)
      return localized unless localized.is_a?(String)
      rendered=localized.dup
      args.each_with_index {|v,i| rendered.gsub!(/\{#{i+1}\}/,v.to_s) }
      Paldea02.note("STAR_QA_LOCALIZE_MUTABLE")
      rendered
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall) && defined?(PaldeaQAStarNativeTMs)
    owner=PaldeaStarfall.singleton_class
    owner.prepend(Scope) unless owner.ancestors.include?(Scope)
    Paldea02.note("STAR_QA_REWARD_LOCALE_COMPAT_OK")
    true
  rescue StandardError=>e
    Paldea02.fail_at("STAR_QA_REWARD_LOCALE_FAIL",e)
    false
  end
end
PaldeaQAStarLocalizedReward.bind!
