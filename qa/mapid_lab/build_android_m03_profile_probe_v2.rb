# GitHub QA only. Outputs one script archive and no game or save assets.
require "zlib"
require "fileutils"
require_relative "android_m03_profile_path_draft"

module BlueM03PhoneProbe
  NONCE = /\A[0-9a-f]{24,32}\z/
  def self.source(nonce, attempt, roots)
    raise ArgumentError, "invalid identifiers" unless NONCE.match?(nonce) && NONCE.match?(attempt)
    name = "BlueMapIDM03-#{nonce}"
    raise ArgumentError, "invalid QA roots" unless roots.uniq == roots && !roots.empty? &&
      roots.all? { |p| p.start_with?("/") && File.basename(p) == name && File.expand_path(p) == p }
    classifier = File.read(File.join(__dir__, "android_m03_profile_path_draft.rb"))
    classifier + "\n" + <<~RUBY
      expected_roots = #{roots.inspect}
      nonce = #{nonce.inspect}
      attempt = #{attempt.inspect}
      # Validate the launch folder before using the engine's data-path accessor.
      begin
        cwd = Dir.pwd
      rescue SystemCallError
        cwd = nil
      end
      # JoiPlay can supply a virtual (or empty) working directory.
      # The diagnostic only accesses the fixed, separately owned QA root.
      exit(42) if cwd && cwd.start_with?("/") && !expected_roots.include?(cwd)
      root = expected_roots.first
      exit(42) unless File.lstat(root).directory?
      cwd_status = expected_roots.include?(cwd) ? "expected" : "unavailable"
      marker = File.join(root, "m03-profile-owner")
      marker_stat = File.lstat(marker)
      exit(42) unless marker_stat.file? && marker_stat.size == nonce.bytesize + 1 &&
        File.binread(marker, nonce.bytesize + 1) == nonce + "\\n"
      raw = defined?(System) && System.respond_to?(:data_directory) ? System.data_directory : nil
      if raw.nil? || raw == ""
        classification = :runtime_path_unavailable
      elsif !raw.is_a?(String)
        classification = :unrecognized
      else
        classification = BlueM03AndroidProfile.classify(raw.sub(%r{/$}, ""), root, nonce,
          aliases: expected_roots - [root])
      end
      output = File.join(root, "m03-isolation-v2-" + attempt + ".txt")
      begin
        File.open(output, File::WRONLY | File::CREAT | File::EXCL, 0o600) do |f|
          f.write("suite=isolation-only-v2\\nnonce=" + nonce + "\\nattempt=" + attempt +
            "\\nclassification=" + classification.to_s + "\\ncwd_status=" + cwd_status + "\\nactual_save_path_checked=false\\nsave_writes=0\\n")
        end
      rescue Errno::EEXIST
        # A second launch must preserve the original receipt.
      end
      exit(0)
    RUBY
  end

  def self.payload(nonce, attempt, roots)
    Marshal.dump([[1, "Main".b, Zlib.deflate(source(nonce, attempt, roots)).b]])
  end
end

if $PROGRAM_NAME == __FILE__
  abort "usage: ruby build_android_m03_profile_probe_v2.rb NONCE ATTEMPT NEW_OUTPUT_DIR" unless ARGV.length == 3
  nonce, attempt, output = ARGV
  name = "BlueMapIDM03-#{nonce}"
  roots = ["/storage/emulated/0/Download/#{name}", "/sdcard/Download/#{name}"]
  archive = BlueM03PhoneProbe.payload(nonce, attempt, roots)
  Dir.mkdir(output)
  Dir.mkdir(File.join(output, "Data"))
  File.binwrite(File.join(output, "Data", "Scripts.rxdata"), archive)
  File.binwrite(File.join(output, "m03-profile-owner"), "#{nonce}\n")
end
