# frozen_string_literal: true
# INACTIVE, QA-only. Does not patch SaveData or read/write personal slots.
require "digest"

module BlueM03ExplicitSaveRoot
  NONCE = /\A[0-9a-f]{24,32}\z/
  SHA256 = /\A[0-9a-f]{64}\z/
  SLOT = "Game.rxdata"
  MAX_SYNTHETIC_SIZE = 16 * 1024 * 1024

  class Refused < StandardError; end

  def self.require!(condition, message)
    raise Refused, message unless condition
  end

  # Neither boot may use an unproven folder. Only inspect the owned receipt.
  def self.preflight!(root, nonce)
    require!(nonce.is_a?(String) && NONCE.match?(nonce) &&
      File.basename(root) == "BlueMapIDM03-#{nonce}" &&
      File.lstat(root).directory? && File.realpath(root) == root, "invalid preflight root")
    evidence = File.join(root, "M03-Evidence")
    require!(File.lstat(evidence).directory? && File.realpath(evidence) == evidence,
      "invalid preflight evidence directory")
    report = File.join(evidence, "ui-preflight.txt")
    expected = "MAPID_M03_REAL_PATH_OK\nnonce=#{nonce}\nsave_writes=0\n"
    info = File.lstat(report)
    require!(info.file? && info.nlink == 1 && info.size == expected.bytesize &&
      File.realpath(report) == report, "invalid preflight receipt")
    require!(File.binread(report, expected.bytesize + 1) == expected, "preflight receipt differs")
    true
  rescue SystemCallError, ArgumentError
    raise Refused, "preflight receipt unavailable"
  end

  # deployment_root is pinned by the assembler, never taken from System, cwd,
  # a config file, or a user save. The setup owns and seeds this root separately.
  def self.slot!(deployment_root, nonce, mode:, expected_sha: nil)
    require!(nonce.is_a?(String) && NONCE.match?(nonce), "invalid nonce")
    require!(deployment_root.is_a?(String) &&
      deployment_root.start_with?("/") &&
      File.expand_path(deployment_root) == deployment_root &&
      File.basename(deployment_root) == "BlueMapIDM03-#{nonce}", "wrong deployment root")
    require!((mode == :new && expected_sha.nil?) ||
      (mode == :continue && expected_sha.is_a?(String) && SHA256.match?(expected_sha)), "wrong mode")
    require!(File.lstat(deployment_root).directory? && File.realpath(deployment_root) == deployment_root,
      "deployment root is not canonical")
    marker = File.join(deployment_root, "m03-profile-owner")
    st = File.lstat(marker)
    require!(st.file? && st.nlink == 1 && st.size == nonce.bytesize + 1 &&
      File.binread(marker, nonce.bytesize + 1) == nonce + "\n", "deployment is not owned")
    saves = File.join(deployment_root, "M03-Synthetic-Saves")
    require!(File.lstat(saves).directory? && File.realpath(saves) == saves, "invalid synthetic saves directory")
    file = File.join(saves, SLOT)
    # Refuse even a legacy or backup-only file, rather than falling back.
    names = Dir.children(saves)
    require!(names == (mode == :new ? [] : [SLOT]), "unexpected synthetic profile contents")
    if mode == :continue
      st = File.lstat(file)
      require!(st.file? && st.nlink == 1 && st.size.between?(1, MAX_SYNTHETIC_SIZE) &&
        File.realpath(file) == file, "invalid synthetic save")
      require!(Digest::SHA256.file(file).hexdigest == expected_sha, "unexpected synthetic save digest")
    end
    file.freeze
  rescue SystemCallError, ArgumentError
    raise Refused, "synthetic save path unavailable"
  end
end
