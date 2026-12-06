# frozen_string_literal: true
# QA-only observer for the deliberately plugin-free test. Not wired to boot.
# The assembler loads the explicit save-root helper before this module.
module BlueM03Observer
  MAP = 10_000
  POS = [5, 6].freeze
  KEY = [MAP, 3, "A"].freeze
  STAGE = { new: "saved", continue: "resumed" }.freeze

  def self.need(ok, message)
    raise "M03 observer: #{message}" unless ok
  end

  def self.bind(root, nonce, boot, mode:, digest: nil)
    need(!defined?(@state), "already bound")
    need(STAGE.key?(mode) && boot.is_a?(String) &&
         BlueM03ExplicitSaveRoot::NONCE.match?(boot) && nonce != boot, "wrong boot token or mode")
    slot = BlueM03ExplicitSaveRoot.slot!(root, nonce, mode: mode, expected_sha: digest)
    need(SaveData::FILE_PATH == slot, "native slot does not equal test slot")
    evidence = File.join(root, "M03-Evidence")
    need(File.lstat(evidence).directory? && File.realpath(evidence) == evidence,
         "invalid evidence directory")
    # Announce the isolated engine process before any test save UI. The
    # host must corroborate this PID and kernel start ticks independently.
    pid = Process.pid
    need(pid.is_a?(Integer) && pid.positive?, "invalid runtime process ID")
    File.open(File.join(evidence, "ui-start-#{mode}.txt"), File::WRONLY | File::CREAT | File::EXCL, 0o600) do |f|
      f.write([nonce, boot, pid, mode.to_s].join(",") + "\n")
    end
    @state = [root, nonce, boot, mode, digest, evidence, slot].freeze
  end

  def self.check_position
    need($game_map && $game_player && $game_self_switches &&
         $game_map.map_id == MAP && [$game_player.x, $game_player.y] == POS &&
         $game_self_switches[KEY] == true, "wrong map, position, or event state")
  end

  def self.before_save
    need(defined?(@state) && @state[3] == :new && !defined?(@save_requested), "cannot save in this boot")
    root, nonce, _, _, _, _, slot = @state
    need(BlueM03ExplicitSaveRoot.slot!(root, nonce, mode: :new) == slot &&
         SaveData::FILE_PATH == slot, "test slot changed")
    check_position
    @save_requested = true
  end

  def self.after_ui(stage)
    need(defined?(@state) && !defined?(@recorded), "unbound or already recorded")
    root, nonce, boot, mode, digest, evidence, slot = @state
    need(stage == STAGE.fetch(mode) && (mode != :new || defined?(@save_requested)), "unexpected UI stage")
    check_position
    need(SaveData::FILE_PATH == slot && File.lstat(slot).file? && File.lstat(slot).nlink == 1 &&
         File.realpath(slot) == slot, "synthetic save absent or aliased")
    actual_digest = mode == :continue ? digest : Digest::SHA256.file(slot).hexdigest
    need(BlueM03ExplicitSaveRoot.slot!(root, nonce, mode: :continue, expected_sha: actual_digest) == slot,
         "synthetic slot did not verify")
    need(File.lstat(evidence).directory? && File.realpath(evidence) == evidence, "evidence root changed")
    target = File.join(evidence, "ui-#{stage}.txt")
    line = [nonce, boot, Process.pid, stage, MAP, *POS, 3, "A", 1].join(",")
    File.open(target, File::WRONLY | File::CREAT | File::EXCL, 0o600) { |f| f.write(line + "\n") }
    @recorded = true
  end
end
