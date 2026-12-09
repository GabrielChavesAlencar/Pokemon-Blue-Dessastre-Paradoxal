# frozen_string_literal: true

# Source-level contract only; no maps, live item registration, saves, or inputs.
# This is the festival match, not the first Hau on Route 1 or Hau on Route 3.
class AlolaIkiFestival
  MATCH="alola:usum:iki_town:festival_hau"
  EDITIONS=%w[ULTRA_SUN ULTRA_MOON].freeze
  LEAD=[:PICHU,6,0,:STATIC,nil,[:THUNDERSHOCK,:CHARM,:TAILWHIP].freeze].freeze
  PARTNER={
    "ROWLET"=>[:POPPLIO,7,1,:TORRENT,nil,[:POUND,:WATERGUN,:GROWL].freeze].freeze,
    "LITTEN"=>[:ROWLET,7,0,:OVERGROW,nil,[:TACKLE,:LEAFAGE,:GROWL].freeze].freeze,
    "POPPLIO"=>[:LITTEN,7,0,:BLAZE,nil,[:SCRATCH,:EMBER,:GROWL].freeze].freeze
  }.freeze
  STONE=:SPARKLINGSTONE
  # Logical name in this isolated contract, not a claim about the compiled ID.
  RING=:ALOLA_FESTIVAL_Z_POWER_RING

  attr_reader :stage

  def initialize(owner:,edition:,starter:,handoff:,authentic_handoff:)
    @stage=:closed
    return unless owner.is_a?(String) && !owner.empty? && EDITIONS.include?(edition) &&
      PARTNER.key?(starter) && handoff && authentic_handoff.equal?(handoff)
    @owner,@edition,@starter=[owner,edition,starter].map { |key| key.dup.freeze }
    @handoff=handoff
    @stage=:reported
  end

  def roster
    PARTNER.key?(@starter) ? [LEAD,PARTNER.fetch(@starter)].freeze : nil
  end

  def lend_stone(handoff:,actor:,before:,after:)
    return false unless @stage==:reported && @handoff.equal?(handoff) &&
      actor==:HALA && before.is_a?(Hash) && before[STONE]==1 && !before.key?(RING) &&
      after==before.reject { |id,_| id==STONE }
    @stage=:lent
    true
  end

  def start_battle(match:,actor:,battle:,observed_party:)
    return false unless @stage==:lent && match==MATCH && actor==:HAU && battle &&
      observed_party==roster
    @battle=battle
    @stage=:battle
    true
  end

  def observe_finish(battle:,decision:,callback:)
    return false unless @stage==:battle && @battle.equal?(battle) &&
      decision==callback && [1,2].include?(decision)
    @battle=nil
    # Victory is the documented proof path. A confirmed loss is recorded
    # separately; the live campaign's loss policy is not implemented here.
    @stage=decision==1 ? :won : :loss_observed
    true
  end

  def grant_ring(actor:,before:,after:)
    return false unless @stage==:won && actor==:HALA && before.is_a?(Hash) &&
      !before.key?(STONE) && !before.key?(RING) && after==before.merge(RING=>1)
    @stage=:complete
    true
  end
end
