# A03 source seam only. No save registration, actor placement, inventory, Game.exe or live event.
module PaldeaFirstPartnerFact
  KEY="paldea.sv.first_partner".freeze
  SCHEMA="paldea-sv-first-partner-1".freeze
  MAP=8000
  OWNER="paldea:sv:cabo_poco:clavell:first_partner".freeze
  SCENE="nemona_house_exterior".freeze
  SPECIES=%w[SPRIGATITO FUECOCO QUAXLY].map(&:freeze).freeze
  FACT_KEYS=%w[schema species origin map].sort.freeze

  Owner=Struct.new(:role,:map,:scene,:phase,:native_event,keyword_init:true)
  Attempt=Struct.new(:owner,:event,:selection,:used,keyword_init:true)
  Confirmed=Struct.new(:attempt,:event,:species,keyword_init:true)
  PreparedGrant=Struct.new(:attempt,:event,:species,:native_award,:destination,keyword_init:true)
  Bundle=Struct.new(:campaign_state,:prepared_native_grant,:status,keyword_init:true)

  def self.fact_species(rows)
    return nil unless rows.is_a?(Hash) && rows.key?(KEY)
    fact=rows.fetch(KEY)
    unless fact.is_a?(Hash) && fact.keys.all? { |k| k.is_a?(String) } &&
           fact.keys.sort==FACT_KEYS && fact["schema"]==SCHEMA && fact["origin"]==OWNER &&
           fact["map"].is_a?(Integer) && fact["map"]==MAP && SPECIES.include?(fact["species"])
      raise ArgumentError,"unknown or malformed Paldea first-partner fact; no inference"
    end
    fact.fetch("species")
  end

  def self.correct_owner?(o)
    o.instance_of?(Owner) && o.role==OWNER && o.map==MAP && o.scene==SCENE &&
      o.phase==:initial_offer_pending && !o.native_event.nil?
  end

  def self.begin_attempt(rows,owner)
    return nil unless correct_owner?(owner) && rows.is_a?(Hash) && fact_species(rows).nil?
    Attempt.new(owner:owner,event:owner.native_event,selection:nil,used:false)
  end

  def self.owns?(attempt,owner)
    attempt.instance_of?(Attempt) && attempt.owner.equal?(owner) && correct_owner?(owner) &&
      attempt.event.equal?(owner.native_event) && attempt.used.equal?(false)
  end

  def self.confirm_native_option(attempt,owner,species)
    return nil unless owns?(attempt,owner) && attempt.selection.nil?
    # No: close the offered attempt. The event may offer anew but not reuse this callback.
    unless SPECIES.include?(species)
      attempt.used=true
      return nil
    end
    exact=SPECIES.fetch(SPECIES.index(species))
    receipt=Confirmed.new(attempt:attempt,event:attempt.event,species:exact).freeze
    attempt.selection=receipt
    receipt
  end

  def self.stage(rows,attempt,owner,choice,grant)
    return nil unless rows.is_a?(Hash) && fact_species(rows).nil? && owns?(attempt,owner) &&
      choice.instance_of?(Confirmed) && attempt.selection.equal?(choice) &&
      choice.attempt.equal?(attempt) && choice.event.equal?(attempt.event) &&
      grant.instance_of?(PreparedGrant) && grant.attempt.equal?(attempt) &&
      grant.event.equal?(attempt.event) && grant.species==choice.species &&
      grant.destination==:starting_party && !grant.native_award.nil?
    # Invalidate the menu frame before returning the proposed transaction. This does not grant
    # any monster or mutate a campaign. Future owner must atomically consume this *pair*.
    attempt.used=true
    fact={"schema"=>SCHEMA,"species"=>choice.species,"origin"=>OWNER,"map"=>MAP}.freeze
    Bundle.new(campaign_state:rows.merge(KEY=>fact).freeze,
               prepared_native_grant:grant.native_award,status: :awaiting_atomic_native_commit).freeze
  end
end
