require "tmpdir"
require "fileutils"
require "minitest/autorun"
require_relative "android_m03_profile_path_draft"

class AndroidProfileTest < Minitest::Test
  def setup
    @tmp = File.realpath(Dir.mktmpdir)
    @nonce = "9d733aca71d34a7bb391d17e1"
    @root = File.join(@tmp, "BlueMapIDM03-#{@nonce}")
    @data = File.join(@root, "UserData", "AppData")
    FileUtils.mkdir_p(@data)
    File.write(File.join(@root, "m03-profile-owner"), "#{@nonce}\n")
  end

  def teardown
    FileUtils.remove_entry(@tmp)
  end

  def classify(path = @data, aliases: [])
    BlueM03AndroidProfile.classify(path, @root, @nonce, aliases: aliases)
  end

  def test_exact_empty
    assert_equal :qa_appdata_empty, classify
  end

  def test_nonempty
    File.write(File.join(@data, "fixture"), "synthetic")
    assert_equal :qa_appdata_nonempty, classify
  end

  def test_unknown_shared_and_traversal_rejected
    assert_equal :unrecognized, classify(@tmp)
    assert_equal :unrecognized, classify("#{@data}/../AppData")
    assert_equal :unrecognized, classify("#{@data}2")
  end

  def test_named_alias_requires_exact_canonical_target
    alias_root = File.join(@tmp, "alias")
    File.symlink(@root, alias_root)
    path = File.join(alias_root, "UserData", "AppData")
    assert_equal :unrecognized, classify(path)
    assert_equal :qa_appdata_empty, classify(path, aliases: [alias_root])
    File.unlink(alias_root)
    File.symlink(@tmp, alias_root)
    assert_equal :unrecognized, classify(path, aliases: [alias_root])
  end

  def test_directory_symlink_rejected
    Dir.rmdir(@data)
    File.symlink(@tmp, @data)
    assert_equal :unrecognized, classify
  end

  def test_missing_and_wrong_ownership_rejected
    marker = File.join(@root, "m03-profile-owner")
    File.write(marker, "x" * 24 + "\n")
    assert_equal :unrecognized, classify
    File.unlink(marker)
    assert_equal :unrecognized, classify
  end
end
