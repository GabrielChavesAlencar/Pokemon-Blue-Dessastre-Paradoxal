require "minitest/autorun"
require "tmpdir"
require "fileutils"
require_relative "android_m03_explicit_save_root"
require_relative "android_m03_explicit_observer"

module SaveData; end
module System
  def self.data_directory
    raise "do not access the real engine data directory"
  end
end

class ExplicitObserverTest < Minitest::Test
  N = "ab" * 12
  B = "cd" * 12
  O = BlueM03Observer

  def setup
    [:state, :save_requested, :recorded].each do |n|
      key = :"@#{n}"
      O.remove_instance_variable(key) if O.instance_variable_defined?(key)
    end
    SaveData.send(:remove_const, :FILE_PATH) if SaveData.const_defined?(:FILE_PATH, false)
    @tmp = File.realpath(Dir.mktmpdir)
    @root = File.join(@tmp, "BlueMapIDM03-#{N}")
    @saves = File.join(@root, "M03-Synthetic-Saves")
    @evidence = File.join(@root, "M03-Evidence")
    @slot = File.join(@saves, "Game.rxdata")
    FileUtils.mkdir_p([@saves, @evidence])
    File.write(File.join(@root, "m03-profile-owner"), N + "\n")
    SaveData.const_set(:FILE_PATH, @slot)
    $game_map = Struct.new(:map_id).new(10_000)
    $game_player = Struct.new(:x,:y).new(5,6)
    $game_self_switches = {[10_000,3,"A"]=>true}
  end

  def teardown
    FileUtils.remove_entry(@tmp)
  end

  def test_save_and_receipt
    O.bind(@root, N, B, mode: :new)
    assert_equal "#{N},#{B},#{Process.pid},new\n", File.binread(File.join(@evidence,"ui-start-new.txt"))
    assert_empty Dir.children(@saves)
    assert_raises(RuntimeError) { O.after_ui("saved") }
    O.before_save
    assert_raises(RuntimeError) { O.before_save }
    File.write(@slot, "synthetic bytes")
    O.after_ui("saved")
    assert_includes File.read(File.join(@evidence,"ui-saved.txt")), ",saved,10000,5,6,3,A,1"
    assert_raises(RuntimeError) { O.after_ui("saved") }
  end

  def test_continue_rejects_mode_and_guards_digest
    File.write(@slot, "synthetic bytes")
    sha = Digest::SHA256.file(@slot).hexdigest
    O.bind(@root, N, B, mode: :continue, digest: sha)
    assert_equal "#{N},#{B},#{Process.pid},continue\n", File.binread(File.join(@evidence,"ui-start-continue.txt"))
    assert_raises(RuntimeError) { O.before_save }
    assert_raises(RuntimeError) { O.after_ui("saved") }
    O.after_ui("resumed")
    assert_includes File.read(File.join(@evidence,"ui-resumed.txt")), ",resumed,10000,5,6,3,A,1"
    assert_equal sha, Digest::SHA256.file(@slot).hexdigest
  end

  def test_stale_boot_receipt_refuses_without_overwriting
    path = File.join(@evidence,"ui-start-new.txt")
    File.binwrite(path, "old")
    assert_raises(Errno::EEXIST) { O.bind(@root, N, B, mode: :new) }
    assert_equal "old", File.binread(path)
    assert_empty Dir.children(@saves)
  end

  def test_rejects_wrong_native_path_and_wrong_map
    SaveData.send(:remove_const, :FILE_PATH)
    SaveData.const_set(:FILE_PATH, File.join(@tmp, "Game.rxdata"))
    assert_raises(RuntimeError) { O.bind(@root, N, B, mode: :new) }
    SaveData.send(:remove_const, :FILE_PATH)
    SaveData.const_set(:FILE_PATH, @slot)
    O.bind(@root, N, B, mode: :new)
    $game_map.map_id = 999
    assert_raises(RuntimeError) { O.before_save }
    assert_equal ["ui-start-new.txt"], Dir.children(@evidence)
  end
end
