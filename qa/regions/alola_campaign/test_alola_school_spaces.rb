# frozen_string_literal: true
require "minitest/autorun"
require_relative "alola_school_spaces"

class TestAlolaSchoolSpaces < Minitest::Test
  def build(starter="ROWLET", edition="ULTRA_SUN", clash:false)
    @actors=AlolaSchoolProgress::ACTORS.to_h { |id| [id,Object.new] }
    @doors=AlolaSchoolSpaces::EDGES.keys.to_h { |id| [id,Object.new] }
    @announcer=Object.new
    @doors[:front_in]=@doors[:side_in] if clash
    receipt={"species"=>starter,"owner"=>"detached","edition"=>edition,
             "key"=>AlolaStarterTransaction::RECEIPT_KEY}
    @space=AlolaSchoolSpaces.new(owner:"detached",edition:edition,starter_receipt:receipt,
      actors:@actors,thresholds:@doors,announcement:@announcer)
  end

  def enter(id, room=@space.room)
    @space.cross(door:id,trigger:@doors.fetch(id),room:room)
  end

  def announce
    @space.announce(actor:@announcer,room:@space.room)
  end

  def fight(id, successful:true, guard:nil)
    want=@space.expected(id,room:@space.room)
    refute_nil want
    battle,foe=Object.new,Object.new
    options={student:id,room:@space.room,battle:battle,foe:foe,roster:want}
    refute @space.start(**options,actor:Object.new)
    assert @space.start(**options,actor:@actors.fetch(id))
    refute enter(guard) if guard
    decision=successful ? 1 : 2
    result={battle:battle,foe:foe,callback:decision,returned:decision,defeated:successful}
    assert_equal :unowned,@space.finish(**result,room: :missing)
    assert_equal(successful ? :recorded : :retry,@space.finish(**result,room:@space.room))
  end

  def test_space_and_announcement_gates_for_all_starters
    AlolaSchoolProgress::COUNTER.each do |starter,counter|
      build(starter,starter=="LITTEN" ? "ULTRA_MOON" : "ULTRA_SUN")
      refute enter(:front_in)
      refute enter(:side_in,:floor1)
      refute @space.cross(door: :side_in,trigger:Object.new,room: :yard)
      refute announce
      assert_nil @space.expected(:mia,room: :yard)
      assert_nil @space.expected(:joseph,room: :yard)
      fight(:hiromi)
      fight(:joey)
      assert enter(:side_in)
      assert_nil @space.expected(:joseph,room: :floor1)
      refute enter(:stairs_up)
      fight(:mia,successful:false,guard: :side_out)
      assert enter(:side_out)
      assert_nil @space.expected(:joseph,room: :yard)
      assert enter(:side_in)
      fight(:mia,guard: :side_out)
      assert enter(:side_out)
      fight(:joseph)
      refute enter(:front_in)
      refute @space.announce(actor:Object.new,room: :yard)
      assert announce
      refute announce
      assert enter(:front_in)
      assert_nil @space.expected(:emily,room: :floor1)
      assert enter(:stairs_up)
      assert_equal [counter,10],@space.expected(:emily,room: :floor2)
      fight(:emily)
      assert @space.completed_by?(@actors.fetch(:emily))
      refute @space.completed_by?(Object.new)
      assert enter(:stairs_down)
      assert enter(:front_out)
      assert_equal :yard,@space.room
    end
  end

  def test_duplicate_trigger_fails_closed
    build(clash:true)
    refute enter(:side_in)
    refute announce
    assert_nil @space.expected(:hiromi,room: :yard)
  end
end
