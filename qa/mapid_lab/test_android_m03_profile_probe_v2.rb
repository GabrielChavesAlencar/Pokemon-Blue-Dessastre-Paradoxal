require "minitest/autorun"
require "tmpdir"
require "open3"
require "rbconfig"
require_relative "build_android_m03_profile_probe_v2"

class AndroidPhoneProbeV2Test < Minitest::Test
  NONCE = "b1" * 12
  ATTEMPT = "a2" * 12
  def setup
    @tmp = File.realpath(Dir.mktmpdir)
    @root = File.join(@tmp, "BlueMapIDM03-#{NONCE}")
    @data = File.join(@root, "UserData", "AppData")
    @receipt = File.join(@root, "m03-isolation-v2-#{ATTEMPT}.txt")
    FileUtils.mkdir_p(@data)
    File.write(File.join(@root, "m03-profile-owner"), "#{NONCE}\n")
    items = Marshal.load(BlueM03PhoneProbe.payload(NONCE, ATTEMPT, [@root]))
    assert_equal [[1, "Main"]], items.map { |r| r[0, 2] }
    @main = Zlib.inflate(items.fetch(0).fetch(2))
  end

  def teardown
    FileUtils.remove_entry(@tmp)
  end

  def run_probe(engine_path, cwd: @root, fail_if_access: false, virtual_cwd: false)
    accessor = fail_if_access ? 'raise "runtime accessor was called"' : engine_path.inspect
    runner = "module System; def self.data_directory; #{accessor}; end; end;\n" + @main
    runner = "class << Dir; def pwd; \"\"; end; end;\n" + runner if virtual_cwd
    stdout, stderr, status = Open3.capture3(RbConfig.ruby, "-e", runner, chdir: cwd)
    assert_equal "", stdout
    [status.exitstatus, stderr]
  end

  def test_records_exact_empty_profile_stays_save_disabled
    assert_equal [0, ""], run_probe(@data + "/")
    assert_includes File.read(@receipt), "classification=qa_appdata_empty"
    assert_includes File.read(@receipt), "actual_save_path_checked=false\nsave_writes=0"
    assert_empty Dir.children(@data)
  end

  def test_empty_virtual_cwd_uses_only_the_fixed_owned_directory
    assert_equal [0, ""], run_probe(@data, virtual_cwd: true)
    assert_includes File.read(@receipt), "cwd_status=unavailable"
    assert_includes File.read(@receipt), "actual_save_path_checked=false"
    assert_empty Dir.children(@data)
  end

  def test_existing_receipt_is_not_overwritten
    assert_equal [0, ""], run_probe(nil)
    before = File.binread(@receipt)
    assert_includes before, "classification=runtime_path_unavailable"
    assert_equal [0, ""], run_probe(@data)
    assert_equal before, File.binread(@receipt)
  end

  def test_refuses_wrong_working_directory_before_engine_accessor
    assert_equal [42, ""], run_probe(nil, cwd: @tmp, fail_if_access: true)
    refute File.exist?(@receipt)
  end

  def test_outside_path_is_not_reported
    private_hint = File.join(@tmp, "private-path-not-a-save")
    assert_equal [0, ""], run_probe(private_hint)
    assert_includes File.read(@receipt), "classification=unrecognized"
    refute_includes File.read(@receipt), private_hint
  end

  def test_invalid_owner_does_not_read_system_or_write
    File.write(File.join(@root, "m03-profile-owner"), "bad")
    assert_equal [42, ""], run_probe(nil, fail_if_access: true)
    refute File.exist?(@receipt)
  end
end
