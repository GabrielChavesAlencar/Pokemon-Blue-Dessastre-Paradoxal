# frozen_string_literal: true
# Inactive M03 QA helper. The isolated assembler would bind this module to
# the two witnessed UI call sites only, after the pre-Main profile gate passes.
module BlueM03Observer
  MAP = 10_000
  POS = [5, 6].freeze
  KEY = [MAP, 3, "A"].freeze
  BASENAMES = { "saved" => "ui-save.txt", "resumed" => "ui-continue.txt" }.freeze

  def self.need(condition, message)
    raise "M03 observer: #{message}" unless condition
  end

  # state is committed once by an isolated assembler, never as a game setting.
  # Android host must separately verify stop, new process, and actual save hash.
  def self.bind(run_token, boot_token, witness_dir)
    need(!defined?(@run_token), "cannot rebind this process")
    need(run_token.is_a?(String) && run_token.match?(/\A[0-9a-f]{24}\z/) &&
         boot_token.is_a?(String) && boot_token.match?(/\A[0-9a-f]{24}\z/) &&
         run_token != boot_token, "invalid per-run or per-boot marker")
    expected_profile = "BlueMapIDM03-#{run_token}"
    path = System.data_directory.to_s
    need(File.directory?(path) && !File.symlink?(path), "invalid profile")
    canonical = File.realpath(path)
    need(File.basename(canonical) == expected_profile, "profile is not disposable")
    save = SaveData::FILE_PATH
    need(File.realpath(File.dirname(save)) == canonical && File.basename(save) == "Game.rxdata" &&
         !File.symlink?(save), "native save slot points outside its own profile")
    allowed = File.join(File.realpath(Dir.pwd), "BlueMapIDM03Evidence")
    need(File.directory?(witness_dir) && !File.symlink?(witness_dir) &&
         File.realpath(witness_dir) == allowed && allowed != canonical, "invalid evidence directory")
    @evidence = allowed
    @save = save
    @run_token = run_token
    @boot_token = boot_token
  end

  def self.before_save
    need(defined?(@run_token), "unbound")
    check_position
    need(!File.exist?(@save) && !File.symlink?(@save), "test save would overwrite an existing slot")
  end

  def self.check_position
    need($game_map && $game_player && $game_self_switches &&
         $game_map.map_id == MAP && [$game_player.x, $game_player.y] == POS &&
         $game_self_switches[KEY] == true, "wrong map, position, or event state")
  end

  def self.after_ui(stage)
    need(defined?(@run_token), "unbound")
    check_position
    need(File.file?(@save) && !File.symlink?(@save), "expected a plain synthetic slot")
    target = File.join(@evidence, BASENAMES.fetch(stage))
    # Only a narrow factual witness. It claims neither a cold restart nor native PASS.
    line = [@run_token, @boot_token, Process.pid, stage, MAP, *POS, 3, "A", 1].join(",")
    File.open(target, File::WRONLY | File::CREAT | File::EXCL, 0o600) { |f| f.write(line + "\n") }
  end
end
