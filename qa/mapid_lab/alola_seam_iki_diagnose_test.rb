require "minitest/autorun"
require "tmpdir"
require_relative "alola_seam_iki_diagnose"

module Game
  def self.auto_save; save("Auto1",true); end
  def self.save(slot,auto=false); SaveData.save_to_file(SaveData.get_full_path(slot)); end
end
module SaveData
  class << self
    attr_accessor :root,:writes
  end
  def self.get_full_path(slot); File.join(root,slot+".rxdata"); end
  def self.save_to_file(_path); self.writes+=1; end
end

class TestAlolaScratchSaveFence < Minitest::Test
  D=AlolaIkiSeamSaveBoundary
  def setup
    @root=Dir.mktmpdir
    SaveData.root=@root
    SaveData.writes=0
    @fence=D::Fence.new(@root)
    D.install!
  end
  def teardown
    Dir.rmdir(@root)
  end
  def test_native_autosave_caller_slot_and_path_are_observed_before_actual_write
    e=assert_raises(D::SaveAttempt) { D.with(@fence) { Game.auto_save } }
    assert_match(/:api=>:Game_save/,e.message)
    assert_match(/:slot=>"Auto1", :auto=>true, :file=>"Auto1.rxdata", :scoped=>true/,e.message)
    assert_match(/:auto_caller=>\[\["alola_seam_iki_diagnose_test.rb"/,e.message)
    assert_equal 0,SaveData.writes
    assert_empty Dir.children(@root)
    refute D.active
  end
  def test_a_direct_storage_call_cannot_escape_boundary
    e=assert_raises(D::SaveAttempt) { D.with(@fence) { SaveData.save_to_file(File.join(@root,"..","unsanctioned.rxdata")) } }
    assert_match(/:api=>:SaveData_save_to_file/,e.message)
    assert_match(/:file=>"unsanctioned.rxdata", :scoped=>false/,e.message)
    assert_equal 0,SaveData.writes
    refute D.active
  end
  def test_outside_scratch_scope_observer_leaves_apis_unchanged
    Game.auto_save
    assert_equal 1,SaveData.writes
    assert_nil D.active
  end
end
