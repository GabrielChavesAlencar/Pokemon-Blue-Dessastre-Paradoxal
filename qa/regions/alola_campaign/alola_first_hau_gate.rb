# frozen_string_literal: true

require_relative "alola_starter_transaction"

# AL01h: first USUM Hau only (not the Iki festival). The native observer must
# report both the callback and the terminal decision for the same battle.
class AlolaFirstHauGate
  TYPE = :ALOLAN_USUM_HAU
  MATCH = "alola:usum:route_01:first_hau"
  APPROACH = [6010,7,5].freeze
  PRIMARY_APPROACH = [6010,9,10].freeze
  FACING = 6
  EXPECTED = {
    "ROWLET" => [:POPPLIO,5,1,:TORRENT,nil,[:POUND,:WATERGUN,:GROWL].freeze].freeze,
    "LITTEN" => [:ROWLET,5,0,:OVERGROW,nil,[:TACKLE,:LEAFAGE,:GROWL].freeze].freeze,
    "POPPLIO" => [:LITTEN,5,0,:BLAZE,nil,[:SCRATCH,:EMBER,:GROWL].freeze].freeze
  }.freeze
  OUTCOMES = {1=>"win", 2=>"loss"}.freeze

  attr_reader :result

  def initialize(owner:, edition:, starter_receipt:, prior: nil, layout: :legacy)
    @owner,@edition=owner,edition
    @approach=({legacy: APPROACH, primary: PRIMARY_APPROACH})[layout]
    @retry_on_loss=(layout==:primary)
    @starter=starter_receipt.is_a?(Hash) ? starter_receipt["species"] : nil
    @valid=!@approach.nil? && owner.is_a?(String) && !owner.empty? && AlolaStarterTransaction::EDITIONS.include?(edition) &&
      starter_receipt.is_a?(Hash) && starter_receipt.size==4 &&
      starter_receipt["owner"]==owner && starter_receipt["edition"]==edition &&
      starter_receipt["key"]==AlolaStarterTransaction::RECEIPT_KEY && EXPECTED.key?(@starter)
    @owner=owner.dup.freeze if @valid
    @edition=edition.dup.freeze if @valid
    @starter=@starter.dup.freeze if @valid
    @result=prior.nil? ? nil : validate_prior(prior)
    @valid=false if !prior.nil? && @result.nil?
    @state=@valid ? (@result ? :complete : :idle) : :invalid
  end

  def offer(position:, facing:, accepted:, owned_actor:)
    return :unavailable unless @valid && position==@approach && facing==FACING && owned_actor.equal?(true)
    return :already_completed if @result
    return :unavailable unless @state==:idle
    return :declined unless accepted.equal?(true)

    @state=:accepted
    :accepted
  end

  # These triples come from the same native party before and after Kukui heals.
  def witness_heal(before, after)
    return false unless @state==:accepted && before.is_a?(Array) && after.is_a?(Array) &&
      before.length.between?(1,6) && before.length==after.length &&
      (before+after).all? { |v| v.is_a?(Array) && v.size==3 } &&
      before.map { |row| row[0].object_id }.uniq.length==before.length &&
      before.zip(after).all? { |a,b| a.size==3 && b.size==3 && a[0] && a[0].equal?(b[0]) &&
        [a[1],a[2],b[1],b[2]].all? { |v| v.is_a?(Integer) } &&
        a[2].positive? && a[1].between?(0,a[2]) && a[2]==b[1] && b[1]==b[2] }
    @state=:healed
    true
  end

  def expected_party
    @valid ? EXPECTED[@starter] : nil
  end

  def witness_start(battle, trainer_type, party, can_lose)
    return false unless @state==:healed && battle && trainer_type==TYPE &&
      party==[expected_party] && can_lose.equal?(true)
    @battle=battle
    @state=:fighting
    true
  end

  def witness_callback(battle, decision, position)
    return false unless @state==:fighting && @battle.equal?(battle) &&
      OUTCOMES.key?(decision) && position==@approach
    @decision=decision
    @state=:callback
    true
  end

  def witness_return(battle, decision, position, blackout:)
    return nil unless @state==:callback && @battle.equal?(battle) && decision==@decision &&
      position==@approach && blackout.equal?(false)
    if @retry_on_loss && decision==2
      @battle=@decision=nil
      @state=:idle
      return :retry
    end
    @result={"key"=>MATCH,"owner"=>@owner,"edition"=>@edition,"starter"=>@starter,
      "outcome"=>OUTCOMES.fetch(decision)}.freeze
    @battle=nil
    @state=:complete
    @result
  end

  # Clear unconfirmed outcomes without minting a receipt. Does not heal or
  # advance the campaign. Native event integration determines player recovery.
  def reset_unconfirmed
    return false unless [:accepted,:healed,:fighting,:callback].include?(@state)
    @battle=@decision=nil
    @state=:idle
    true
  end

  private

  def validate_prior(value)
    return nil unless @valid && value.is_a?(Hash) && value.size==5 && value["key"]==MATCH &&
      value["owner"]==@owner && value["edition"]==@edition && value["starter"]==@starter &&
      OUTCOMES.value?(value["outcome"]) && (!@retry_on_loss || value["outcome"]=="win")
    value.transform_values { |v| v.dup.freeze }.freeze
  end
end
