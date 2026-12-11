# frozen_string_literal: true

require_relative "alola_first_hau_gate"

# Detached USUM progression. No MapID, bridge event, teleport, save or item grant.
# Runtime integration must supply observations from the owned scene and battle.
class AlolaNebbyRescue
  SITE = :mahalo_plank_bridge
  IKI = :iki_town
  STONE = :SPARKLINGSTONE
  SEQUENCE = [
    [:shake_1, :BRIDGE], [:shake_2, :BRIDGE], [:shake_3, :BRIDGE],
    [:shield, :PLAYER], [:collapse, :NEBBY], [:rescue, :TAPU_KOKO]
  ].map(&:freeze).freeze
  SPEAROW = [:SPEAROW, 4, :KEENEYE, [:LEER, :PURSUIT].freeze, nil, false].freeze

  attr_reader :stage

  # The campaign entry is reconstructed from the same trainer's persisted Hau
  # victory, never from a coordinate, a battle loss or the prior QA session.
  PRIMARY_APPROACH = [6028,11,14].freeze
  PRIMARY_TRIGGER = [6028,11,13].freeze

  V01_APPROACH = [6028,41,23].freeze
  V01_TRIGGER = [6028,41,22].freeze
  APPROACHES = { primary: PRIMARY_APPROACH, v01: V01_APPROACH }.freeze

  def self.open_primary(trainer:,journey:,gift:,win:,scene:,position:,facing:,owned_actor:,layout: :primary)
    approach = APPROACHES[layout]
    return nil unless approach && scene && position==approach && facing==8 && owned_actor.equal?(true) &&
      trainer.is_a?(Integer) && journey.is_a?(Hash) && journey["trainer"]==trainer &&
      gift.is_a?(Hash) && win.is_a?(Hash)
    owner,edition = journey.values_at("owner","edition")
    gate = AlolaFirstHauGate.new(owner:owner,edition:edition,starter_receipt:gift,prior:win,layout: :primary)
    return nil unless gate.result && gate.result["outcome"]=="win"
    new(hau_gate:gate,hau_receipt:gate.result,scene:scene,owner:owner,edition:edition)
  end

  def initialize(hau_gate:, hau_receipt:, scene:, owner:, edition:)
    fresh = hau_gate.instance_of?(AlolaFirstHauGate) && hau_receipt.instance_of?(Hash) &&
      hau_gate.result.equal?(hau_receipt) && hau_receipt["owner"] == owner &&
      hau_receipt["edition"] == edition && AlolaStarterTransaction::EDITIONS.include?(edition)
    @scene = scene
    @stage = fresh && scene ? :approach : :closed
    @step = 0
  end

  def accept_lillie_heal(scene:, site:, actor:, before:, after:)
    return false unless @stage == :approach && owns?(scene, site, actor, :LILLIE) &&
      before.is_a?(Array) && after.is_a?(Array) &&
      before.length.between?(1, 6) && before.length == after.length &&
      (before + after).all? { |entry| entry.is_a?(Array) && entry.length == 3 } &&
      before.map { |entry| entry[0].object_id }.uniq.length == before.length &&
      before.zip(after).all? { |a, b| a[0] && a[0].equal?(b[0]) &&
        [a[1], a[2], b[1], b[2]].all?(Integer) && a[2].positive? &&
        a[1].between?(0, a[2]) && a[2] == b[2] && b[1] == b[2] }
    @stage = :healed
    true
  end

  def start_spearow(scene:, site:, actor:, battle:, foe:, profile:, gender:)
    return false unless @stage == :healed && owns?(scene, site, actor, :SPEAROW) &&
      battle && foe && !battle.equal?(foe) && profile == SPEAROW && [:male, :female].include?(gender)
    @battle, @foe = battle, foe
    @stage = :battle
    true
  end

  def battle_result(battle:, foe:, callback:, returned:, defeated:)
    return false unless @stage == :battle && @battle.equal?(battle) && @foe.equal?(foe)
    @battle = @foe = nil
    @stage = callback == 1 && returned == 1 && defeated.equal?(true) ? :sequence : :unresolved
    @stage == :sequence
  end

  def observe(scene:, site:, actor:, signal:)
    return false unless @stage == :sequence && owns?(scene, site, actor, SEQUENCE[@step][1]) &&
      signal == SEQUENCE[@step][0]
    @step += 1
    @stage = :rescued if @step == SEQUENCE.length
    true
  end

  def stone_delivery(scene:, site:, actor:, before:, after:)
    return false unless @stage == :rescued && owns?(scene, site, actor, :LILLIE) &&
      before.instance_of?(Hash) && after.instance_of?(Hash) &&
      (before.to_a + after.to_a).all? { |item, n| item.is_a?(Symbol) && n.is_a?(Integer) && n.positive? } &&
      !before.key?(STONE) && after == before.merge(STONE => 1)
    @stage = :received
    true
  end

  def iki_handoff(scene:, site:, actor:, listener:)
    return false unless @stage == :received && @scene.equal?(scene) &&
      site == IKI && actor == :LILLIE && listener == :HALA
    @stage = :complete
    true
  end

  private

  def owns?(scene, site, actor, expected_actor)
    @scene.equal?(scene) && site == SITE && actor == expected_actor
  end
end
