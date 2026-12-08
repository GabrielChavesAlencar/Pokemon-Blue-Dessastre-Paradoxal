# frozen_string_literal: true
require_relative "alola_school_progress"

# Logical rooms only. The eventual engine adapter must observe the owned
# trigger and actor against allocated maps; none are named or assigned here.
class AlolaSchoolSpaces
  ROOM_FOR={hiromi: :yard, joey: :yard, mia: :floor1, joseph: :yard, emily: :floor2}.freeze
  EDGES={
    side_in: [:yard,:floor1], side_out: [:floor1,:yard],
    front_in: [:yard,:floor1], front_out: [:floor1,:yard],
    stairs_up: [:floor1,:floor2], stairs_down: [:floor2,:floor1]
  }.transform_values(&:freeze).freeze
  LATE_ENTRIES=[:front_in,:front_out,:stairs_up].freeze
  attr_reader :room

  def initialize(owner:, edition:, starter_receipt:, actors:, thresholds:, announcement:)
    @school=AlolaSchoolProgress.new(owner:owner,edition:edition,starter_receipt:starter_receipt,actors:actors)
    @valid=!!(@school.checkpoint && thresholds.instance_of?(Hash) && thresholds.keys.sort==EDGES.keys.sort &&
      announcement && thresholds.values.all? && actors.values.all? &&
      all_unique?(thresholds.values + actors.values + [announcement]))
    @room=:yard
    @thresholds=thresholds.dup.freeze if @valid
    @announcer=announcement if @valid
    @announced=false
    @battle_room=nil
  end

  def entrance_announced?
    @valid && @announced
  end

  def announce(actor:, room:)
    return false unless @valid && !@battle_room && !@announced && @room==:yard && room==@room &&
      actor.equal?(@announcer) && four_students?
    @announced=true
  end

  def cross(door:, trigger:, room:)
    edge=EDGES[door]
    return false unless @valid && !@battle_room && edge && room==@room && room==edge[0] &&
      trigger.equal?(@thresholds[door]) && (!LATE_ENTRIES.include?(door) || entrance_announced?)
    @room=edge[1]
    true
  end

  def expected(student, room:)
    return nil unless @valid && !@battle_room && room==@room && ROOM_FOR[student]==@room
    @school.expected(student)
  end

  def start(student:, actor:, room:, battle:, foe:, roster:)
    return false unless expected(student,room:room)
    return false unless @school.start(student:student,actor:actor,battle:battle,foe:foe,roster:roster)
    @battle_room=room
    true
  end

  def finish(room:, battle:, foe:, callback:, returned:, defeated:)
    return :unowned unless @valid && @battle_room && @room==@battle_room && room==@room
    result=@school.finish(battle:battle,foe:foe,callback:callback,returned:returned,defeated:defeated)
    @battle_room=nil unless result==:unowned
    result
  end

  def completed_by?(actor)
    @valid && @room==:floor2 && @school.completed_by?(actor)
  end

  private

  def all_unique?(tokens)
    tokens.map(&:object_id).uniq.size==tokens.size
  end

  def four_students?
    @school.checkpoint.fetch("wins").sort == AlolaSchoolProgress::STUDENTS.keys.map(&:to_s).sort
  end
end
