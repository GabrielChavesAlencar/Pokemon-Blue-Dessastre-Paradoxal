# QA only: classify the Android data path before Main. Never grants save access.
module BlueM03AndroidProfile
  def self.classify(data, root, nonce, aliases: [])
    return :unrecognized unless nonce.is_a?(String) && nonce.match?(/\A[0-9a-f]{24,32}\z/)
    return :unrecognized unless root.is_a?(String) && File.basename(root) == "BlueMapIDM03-#{nonce}"
    segments = ["UserData", "AppData"]
    expected = File.join(root, *segments)
    candidates = [root, *aliases].map { |base| File.join(base, *segments) }
    # Do not resolve or access any out-of-scope path the engine returns.
    return :unrecognized unless candidates.include?(data)
    return :unrecognized unless File.realpath(root) == root && File.lstat(root).directory?
    return :unrecognized unless File.lstat(File.join(root, "UserData")).directory?
    return :unrecognized unless File.lstat(expected).directory? && File.realpath(data) == expected
    marker = File.join(root, "m03-profile-owner")
    info = File.lstat(marker)
    return :unrecognized unless info.file? && info.size == nonce.bytesize + 1
    return :unrecognized unless File.binread(marker, nonce.bytesize + 1) == "#{nonce}\n"
    Dir.empty?(expected) ? :qa_appdata_empty : :qa_appdata_nonempty
  rescue SystemCallError, ArgumentError, TypeError
    :unrecognized
  end
end
