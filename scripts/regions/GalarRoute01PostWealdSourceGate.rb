# Detached source module. No callbacks, page activation, Dex grants or storage.
# The exact G01V and G01H binding hashes remain mandatory in a future mount.
module BlueGalarRoute01PostWealdSourceGate
  WEALD="galar.story.initial-weald-return.v1".freeze
  MOM="galar.story.post-weald-mom-balls.v1".freeze
  KEYS=[:milestone,:owner_id,:schema,:starter_personal_id].freeze

  # Use this callback for G01H read_weald_receipt at the future, independently
  # authenticated mount. Return the genuine Weald object, not a rewritten Mom
  # receipt; Mom must already have given the five Poké Balls in this same slot.
  # The current inventory does not prove eligibility or revoke it after use.
  def self.weald_after_mom(meta)
    return nil unless meta && meta.equal?($PokemonGlobal) && $player &&
      defined?(BlueRegions) && BlueRegions.snapshot&.fetch("current",nil)=="GALAR" &&
      defined?(BlueGalarApprovedOpening) && BlueGalarApprovedOpening.phase==:granted &&
      defined?(BlueGalarWealdChapter)
    owner=$player.id
    starter=BlueGalarApprovedOpening.starter_receipt
    return nil unless owner.is_a?(Integer) && starter && starter[:owner_id].eql?(owner)
    pid=starter[:personal_id]
    return nil unless pid.is_a?(Integer) && pid.between?(0,0xffff_ffff)
    weald=BlueGalarWealdChapter.read_weald(meta)
    mom=BlueGalarWealdChapter.read_mom(meta)
    return nil unless genuine?(weald,WEALD,owner,pid) && genuine?(mom,MOM,owner,pid)
    weald
  end

  # Sonia's future signed G01I binding must expose this explicit read-only
  # predicate from its validated record AND live regional Pokédex. .stage,
  # has_pokedex or a general flag alone do not prove her grant.
  def self.wooloo_state(meta)
    return :not_started unless weald_after_mom(meta)
    c=defined?(BlueGalarWedgehurstChapter) && BlueGalarWedgehurstChapter.active
    return :released if c && c.respond_to?(:route1_wooloo_release?) && c.route1_wooloo_release? == true
    :detour
  end

  def self.genuine?(receipt,milestone,owner,pid)
    receipt.is_a?(Hash) && receipt.size==KEYS.size && KEYS.all?{|k|receipt.key?(k)} &&
      receipt[:schema].eql?(1) && receipt[:milestone]==milestone &&
      receipt[:owner_id].eql?(owner) && receipt[:starter_personal_id].eql?(pid)
  end
  private_class_method :genuine?
end
