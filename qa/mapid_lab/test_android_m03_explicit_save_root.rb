require "minitest/autorun"
require "tmpdir"
require "fileutils"
require_relative "android_m03_explicit_save_root"

class AndroidExplicitSaveRootTest < Minitest::Test
  M = BlueM03ExplicitSaveRoot
  N = "b3" * 12
  def setup
    @scratch = File.realpath(Dir.mktmpdir)
    @root = File.join(@scratch, "BlueMapIDM03-#{N}")
    @dir = File.join(@root, "M03-Synthetic-Saves")
    @slot = File.join(@dir, M::SLOT)
    @marker = File.join(@root, "m03-profile-owner")
    FileUtils.mkdir_p(@dir)
    File.write(@marker, N + "\n")
  end
  def teardown
    FileUtils.remove_entry(@scratch)
  end
  def test_new_never_writes_and_can_ignore_wrong_working_directory
    Dir.chdir(@scratch) { assert_equal @slot, M.slot!(@root, N, mode: :new) }
    assert_empty Dir.children(@dir)
  end
  def test_continue_requires_exact_synthetic_digest
    File.write(@slot, "disposable")
    assert_equal @slot, M.slot!(@root, N, mode: :continue, expected_sha: Digest::SHA256.hexdigest("disposable"))
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :continue, expected_sha: "0" * 64) }
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :new) }
  end
  def test_absent_backup_and_legacy_names_never_fall_back
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :continue, expected_sha: "0" * 64) }
    File.write(File.join(@dir, "Game.rxdata.bak"), "backup")
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :new) }
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :continue, expected_sha: "0" * 64) }
  end
  def test_wrong_owner_and_different_root_rejected
    File.write(@marker, "wrong")
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :new) }
    assert_raises(M::Refused) { M.slot!(@scratch, N, mode: :new) }
  end
  def test_saves_directory_alias_rejected
    Dir.rmdir(@dir)
    File.symlink(@scratch, @dir)
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :new) }
  end
  def test_slots_cannot_symlink_or_hardlink_outside
    outside = File.join(@scratch, "synthetic-outside")
    File.write(outside, "fixture")
    sha = Digest::SHA256.hexdigest("fixture")
    File.symlink(outside, @slot)
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :continue, expected_sha: sha) }
    File.unlink(@slot)
    File.link(outside, @slot)
    assert_raises(M::Refused) { M.slot!(@root, N, mode: :continue, expected_sha: sha) }
  end
end
