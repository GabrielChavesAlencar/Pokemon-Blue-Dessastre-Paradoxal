# Read-only evidence for KA02. Ruby sources are tokenized, never executed.
require "ripper"
require "json"

module KalosTransferLex
  CALLS = %w[pbTransferPlayer pbWarpToMap pbSetPlayerPosition reserve_transfer setPlayerLocation].freeze
  DEFAULT = [:numeric_positive, :zero_sentinel, :computed, :computed_calls, :computed_assignments, :selector, :definitions].freeze
  IGNORE = [:on_sp, :on_ignored_nl, :on_comment, :on_embdoc, :on_embdoc_beg, :on_embdoc_end].freeze
  def self.summary(source)
    counts = DEFAULT.to_h { |key| [key, 0] }
    tokens = Ripper.lex(source).filter_map do |pos, role, text, state|
      # A Ruby comment token can consume the real statement terminator.
      # Preserve that boundary so comments cannot turn a numeric ID into an expression.
      if role == :on_comment && text.end_with?("\n")
        [pos, :on_nl, "\n", state]
      elsif !IGNORE.include?(role)
        [pos, role, text, state]
      end
    end
    tokens.each_with_index do |((line, _), role, name, _), at|
      assign = [:on_ivar, :on_ident].include?(role) && name.delete_prefix("@") == "player_new_map_id" &&
               tokens[at + 1]&.[](2) == "="
      call = role == :on_ident && CALLS.include?(name) && tokens[at + 1]&.[](1) == :on_lparen
      next unless assign || call
      first = tokens[at + 2]
      terminator = tokens[at + 3]
      prefix = tokens[0...at].reverse.take_while { |token| token[0][0] == line }
      if call && prefix.any? { |token| token[1] == :on_kw && token[2] == "def" }
        counts[:definitions] += 1
      elsif call && name == "pbWarpToMap"
        # UI chooser: its first argument is not assumed to be a map destination.
        counts[:selector] += 1
      elsif first && first[1] == :on_int && first[2].match?(/\A[0-9]+\z/) &&
            ((call && terminator && [",", ")"].include?(terminator[2])) ||
              (assign && (!terminator || [:on_nl, :on_semicolon].include?(terminator[1]))))
        counts[first[2].to_i.zero? ? :zero_sentinel : :numeric_positive] += 1
      else
        counts[:computed] += 1
        counts[assign ? :computed_assignments : :computed_calls] += 1
      end
    end
    counts
  end
end

if $PROGRAM_NAME == __FILE__
  if ARGV.empty?
    root = File.realpath(Dir.pwd)
    paths = %w[scripts/battle_polish scripts/regions].flat_map do |path|
      Dir.glob(File.join(root, path, "**/*.rb"))
    end.sort
    scope = "FIRST_PARTY"
  else
    abort "No staged runtime audit outside CI" unless ENV["GITHUB_ACTIONS"] == "true" && ARGV == ["--ci-plugins"]
    temp = File.realpath(ENV.fetch("RUNNER_TEMP"))
    root = File.realpath(File.join(temp, "BlueFontes-Compilar-Fontes", "game"))
    abort "Untrusted fixture root" unless File.dirname(File.dirname(root)) == temp &&
                                         !File.exist?(File.join(temp, "BlueFontes"))
    paths = Dir.glob(File.join(root, "Plugins", "**/*.rb")).sort
    scope = "STAGED_PLUGIN"
  end
  abort "Unexpected source corpus" unless (1..2500).cover?(paths.length)
  combined = KalosTransferLex::DEFAULT.to_h { |key| [key, 0] }
  files_with_computed = 0
  verified_phone = 0
  paths.each do |path|
    abort "Invalid source file" unless File.realpath(path) == path && File.size(path) <= 1024 * 1024
    source = File.binread(path).force_encoding("UTF-8").scrub
    summary = KalosTransferLex.summary(source)
    if scope == "STAGED_PLUGIN" && File.basename(path) == "[007] Fast Travel Phone Key Item.rb"
      require "digest"
      raw = File.binread(path)
      abort "Fast travel phone does not match reviewed upstream file" unless
        Digest::SHA256.hexdigest(raw)=="8214e0a87c8eab299bbc0263a6e461dd1370be4c4084eeb025fb46fb70023618"
      abort "Fast travel phone literals classified incorrectly" unless
        summary[:numeric_positive]==141 && summary[:computed]==0
      verified_phone += 1
    end
    files_with_computed += 1 if summary[:computed].positive?
    summary.each { |key, value| combined[key] += value }
  end
  if scope == "STAGED_PLUGIN"
    abort "Expected one exact Fast Travel Phone source" unless verified_phone==1
    puts "KALOS_KA02_EXACT_PHONE_FIXED_141_KNOWN_115_DISTINCT"
  end
  puts "KALOS_KA02_#{scope}_TRANSFER_SCOPE:" + JSON.generate(combined.merge(files: paths.length, files_with_computed: files_with_computed))
  puts "KALOS_KA02_LEXICAL_ONLY_NO_ALLOCATION"
end
