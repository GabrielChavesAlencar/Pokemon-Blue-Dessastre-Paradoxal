# frozen_string_literal: true
require_relative "alola_school_progress"

# AL01v: ordered USUM exit from school. The caller must observe the actual
# attributed actor and inventory transaction. This rule never edits a bag,
# opens a warp, creates a school map, starts a trial, or grants Tauros Ride.
class AlolaSchoolExit
  KEY = "alola:usum:school:exit_v1"
  PRIZE = :GREATBALL
  QUANTITY = 5
  ORDER = [
    [:ilima_intro,:ilima,:school_upstairs],
    [:lillie_departure,:lillie,:school_yard],
    [:hala_tauros_request,:hala,:hauoli_approach],
    [:tauros_cleared,:tauros,:hauoli_approach]
  ].map(&:freeze).freeze
  STATES = [:prize,:ilima_intro,:lillie_departure,:hala_tauros_request,:tauros_cleared,:ready].freeze
  ACTORS = [:emily,:ilima,:lillie,:hala,:tauros].freeze
  attr_reader :stage

  def initialize(school:, owner:, edition:, actors:, prior: nil)
    finished = school.instance_of?(AlolaSchoolProgress) && school.checkpoint
    @valid = !!(finished && finished["owner"] == owner && finished["edition"] == edition &&
      finished["wins"].sort == AlolaSchoolProgress::ACTORS.map(&:to_s).sort &&
      actors.instance_of?(Hash) && actors.keys.sort == ACTORS.sort &&
      actors.values.all? && actors.values.map(&:object_id).uniq.size == ACTORS.size &&
      school.completed_by?(actors[:emily]))
    @stage = :closed
    return unless @valid
    @owner,@edition,@starter = [owner,edition,finished.fetch("starter")].map { |s| s.dup.freeze }
    @actors = actors.dup.freeze
    @stage = prior.nil? ? :prize : validated_stage(prior)
  end

  # This validates an observed successful delivery by Emily, not an invitation
  # to generate items. A full bag or failed write leaves the stage unchanged.
  def prize_available?(actor:, scene:)
    @stage == :prize && scene == :school_upstairs && actor.equal?(@actors[:emily])
  end

  def accept_prize(actor:, scene:, before:, after:)
    return false unless prize_available?(actor:actor,scene:scene) &&
      [before,after].all? { |x| x.instance_of?(Hash) && x.all? { |id,n| id.is_a?(Symbol) && n.is_a?(Integer) && n.positive? } } &&
      after == before.merge(PRIZE => before.fetch(PRIZE,0)+QUANTITY)
    @stage = :ilima_intro
    true
  end

  def advance(signal:, actor:, scene:)
    expected = ORDER.find { |entry| entry[0] == @stage }
    return false unless expected && signal == expected[0] && scene == expected[2] &&
      actor.equal?(@actors[expected[1]])
    @stage = STATES[STATES.index(@stage)+1]
    true
  end

  def enter_hauoli?
    @stage == :ready
  end

  # Persistence is a schema only. Native SaveData still needs a separate proof.
  def checkpoint
    return nil if @stage == :closed
    {"key"=>KEY,"owner"=>@owner,"edition"=>@edition,"starter"=>@starter,
      "stage"=>@stage.to_s.freeze}.freeze
  end

  private

  def validated_stage(row)
    return :closed unless row.instance_of?(Hash) && row.size == 5 &&
      row["key"] == KEY && row["owner"] == @owner && row["edition"] == @edition && row["starter"] == @starter
    STATES.find { |step| step.to_s == row["stage"] } || :closed
  end
end
