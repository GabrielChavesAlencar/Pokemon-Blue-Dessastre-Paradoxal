# frozen_string_literal: true
require_relative "alola_starter_transaction"

# AL01n: game-side USUM school progression policy. Does not assign an interior
# MapID, install the actors, open either door, grant items or write a save.
class AlolaSchoolProgress
  KEY = "alola:usum:school:wins"
  EARLY = [:hiromi,:joey,:mia].freeze
  STUDENTS = {
    hiromi: [:BONSLY,0,7,nil].freeze,
    joey: [:GRIMER,1,7,nil].freeze,
    mia: [:METAPOD,0,7,:ORANBERRY].freeze,
    joseph: [:EKANS,0,8,nil].freeze
  }.freeze
  COUNTER = {"ROWLET"=>:LITTEN,"LITTEN"=>:POPPLIO,"POPPLIO"=>:ROWLET}.freeze
  ACTORS = (STUDENTS.keys + [:emily]).freeze
  OUTCOMES = [1,2,3,4,5].freeze

  def initialize(owner:, edition:, starter_receipt:, actors:, prior: nil)
    @valid = owner.is_a?(String) && !owner.empty? &&
      AlolaStarterTransaction::EDITIONS.include?(edition) &&
      starter_receipt.instance_of?(Hash) && starter_receipt.size == 4 &&
      starter_receipt["key"] == AlolaStarterTransaction::RECEIPT_KEY &&
      starter_receipt["owner"] == owner && starter_receipt["edition"] == edition &&
      COUNTER.key?(starter_receipt["species"]) &&
      actors.instance_of?(Hash) && actors.keys.sort == ACTORS.sort &&
      actors.values.all? && actors.values.map(&:object_id).uniq.size == ACTORS.size
    @wins = []
    @used_battles = []
    return unless @valid
    @owner, @edition, @starter = [owner,edition,starter_receipt["species"]].map { |v| v.dup.freeze }
    @actors = actors.dup.freeze
    return if prior.nil?
    restored = validate(prior)
    @valid = !restored.nil?
    @wins = restored.dup if restored
  end

  def expected(student)
    return nil unless @valid && !@wins.include?(student)
    return nil unless dependencies(student).all? { |id| @wins.include?(id) }
    # Only species and level are attested for Emily by the source contract.
    return [COUNTER.fetch(@starter),10].freeze if student == :emily
    STUDENTS[student]
  end

  def start(student:, actor:, battle:, foe:, roster:)
    want = expected(student)
    return false unless !@active && want && actor.equal?(@actors[student]) &&
      battle && foe && !battle.equal?(foe) && roster == want &&
      @used_battles.none? { |ended| ended.equal?(battle) }
    @used_battles << battle
    @active = [student,battle,foe]
    true
  end

  # One result is consumed from the exact owned attempt. The engine adapter
  # must obtain the terminal decision and callback from the same battle.
  def finish(battle:, foe:, callback:, returned:, defeated:)
    return :unowned unless @active && @active[1].equal?(battle) && @active[2].equal?(foe)
    student = @active[0]
    @active = nil
    return :retry unless OUTCOMES.include?(callback) && callback == returned &&
      returned == 1 && defeated.equal?(true)
    @wins << student
    :recorded
  end

  def completed_by?(emily)
    @valid && @wins.include?(:emily) && @actors[:emily].equal?(emily)
  end

  def checkpoint
    return nil unless @valid
    {"key"=>KEY,"owner"=>@owner,"edition"=>@edition,"starter"=>@starter,
      "wins"=>@wins.map { |id| id.to_s.freeze }.freeze}.freeze
  end

  private

  def dependencies(student)
    return EARLY if student == :joseph
    return STUDENTS.keys if student == :emily
    []
  end

  def validate(prior)
    return nil unless prior.instance_of?(Hash) && prior.size == 5 && prior["key"] == KEY &&
      prior["owner"] == @owner && prior["edition"] == @edition && prior["starter"] == @starter
    values = prior["wins"]
    return nil unless values.instance_of?(Array) && values.uniq.size == values.size &&
      values.all? { |v| v.instance_of?(String) }
    seen = []
    values.each do |name|
      student = ACTORS.find { |id| id.to_s == name }
      return nil unless student && (dependencies(student) - seen).empty?
      seen << student
    end
    seen
  end
end
