# Localized Team Star messages may originate in frozen source literals.
# Essentials mutates its input with gsub!, so only this quest gets a mutable copy.
module PaldeaQASeginDialogCompat
  def self.mutable(message)
    message.is_a?(String) && message.frozen? ? message.dup : message
  end

  module Entry
    private
    def pbMessage(message,*args,**kw,&block)
      owned=message.is_a?(String) && message.frozen?
      message=PaldeaQASeginDialogCompat.mutable(message)
      Paldea02.note("STAR_QA_DIALOG_COPY") if owned
      super(message,*args,**kw,&block)
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall)
    frozen="O tempo acabou. Recomece pelas primeiras ondas.".freeze
    mutable_text=mutable(frozen)
    raise "message still frozen" unless !mutable_text.frozen? && mutable_text==frozen && !mutable_text.equal?(frozen)
    raise "normal messages changed" unless mutable(mutable_text).equal?(mutable_text) && mutable(nil).nil?
    PaldeaStarfall.singleton_class.prepend(Entry) unless PaldeaStarfall.singleton_class.ancestors.include?(Entry)
    Paldea02.note("STAR_QA_DIALOG_COMPAT_OK")
    true
  rescue StandardError=>e
    Paldea02.fail_at("STAR_QA_DIALOG_COMPAT_FAIL",e)
    false
  end
end
PaldeaQASeginDialogCompat.bind!
