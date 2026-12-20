# Read-only evidence for KA02. Ruby sources are tokenized, never executed.
require "ripper"
require "json"

module KalosTransferLex
  CALLS = %w[pbTransferPlayer pbWarpToMap pbSetPlayerPosition reserve_transfer setPlayerLocation].freeze
  DEFAULT = [:numeric_positive, :zero_sentinel, :computed, :computed_calls, :computed_assignments, :selector, :definitions].freeze
  IGNORE = [:on_sp, :on_ignored_nl, :on_comment, :on_embdoc, :on_embdoc_beg, :on_embdoc_end].freeze
  RHS_ROLES = {
    "$game_temp.fly_destination[0]" => "FLY_SELECTION",
    "@parameters[1]" => "DIRECT_EVENT_PARAMETER",
    "$game_variables[@parameters[1]]" => "VARIABLE_EVENT_PARAMETER",
    "point[0]" => "SELECTED_POINT",
    "0" => "ZERO_SENTINEL"
  }.freeze

  def self.rhs_role(suffix)
    return "UNCLASSIFIED" unless suffix
    # Accept only entire, simple published forms. Do not emit source or expressions.
    key = suffix.sub(/\r?\n\z/, "").sub(/[ \t]+#.*\z/, "").strip
    return "UNCLASSIFIED" unless key.match?(/\A[\w.$@\[\] \t]+\z/)
    RHS_ROLES.fetch(key.delete(" \t"), "UNCLASSIFIED")
  end

  def self.summary(source, targets: nil, dynamic: nil)
    counts = DEFAULT.to_h { |key| [key, 0] }
    lines = source.lines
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
      suffix = first && lines[first[0][0]-1]&.byteslice(first[0][1]..)
      assignment_line_literal = suffix&.match?(/\A[0-9]+[ \t]*(?:\#.*)?(?:\r?\n)?\z/)
      if call && prefix.any? { |token| token[1] == :on_kw && token[2] == "def" }
        counts[:definitions] += 1
      elsif call && name == "pbWarpToMap"
        # UI chooser: its first argument is not assumed to be a map destination.
        counts[:selector] += 1
      elsif first && first[1] == :on_int && first[2].match?(/\A[0-9]+\z/) &&
            ((call && terminator && [",", ")"].include?(terminator[2])) ||
              (assign && (assignment_line_literal || (terminator && terminator[1] == :on_semicolon))))
        id = first[2].to_i
        counts[id.zero? ? :zero_sentinel : :numeric_positive] += 1
        targets << id if targets && id.positive?
      else
        counts[:computed] += 1
        counts[assign ? :computed_assignments : :computed_calls] += 1
        dynamic << (assign ? rhs_role(suffix) : "COMPUTED_CALL") if dynamic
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
  computed_roles = Hash.new(0)
  paths.each do |path|
    abort "Invalid source file" unless File.realpath(path) == path && File.size(path) <= 1024 * 1024
    source = File.binread(path).force_encoding("UTF-8").scrub
    wanted = scope == "STAGED_PLUGIN" && File.basename(path) == "[007] Fast Travel Phone Key Item.rb"
    phone_targets = wanted ? [] : nil
    dynamic = []
    summary = KalosTransferLex.summary(source, targets: phone_targets, dynamic: dynamic)
    abort "Incomplete computed inventory" unless dynamic.length == summary[:computed]
    dynamic.each { |role| computed_roles[role] += 1 }
    if wanted
      require "digest"
      raw = File.binread(path)
      upstream_same = Digest::SHA256.hexdigest(raw) == "8214e0a87c8eab299bbc0263a6e461dd1370be4c4084eeb025fb46fb70023618"
      abort "Fast travel phone still has unresolved destinations: #{summary[:computed]}" unless summary[:computed]==0
      abort "Fast travel phone has no observed literal destination" if phone_targets.empty?
      evidence = {entries: phone_targets.length, ids: phone_targets.uniq.sort,
                  digest_matches_upstream: upstream_same,
                  scope: "ACTUAL_STAGED_PHONE_LITERALS_ONLY"}
      File.write(File.join(temp,"kalos-stage-phone-targets.json"),JSON.generate(evidence))
      verified_phone += 1
    end
    files_with_computed += 1 if summary[:computed].positive?
    summary.each { |key, value| combined[key] += value }
  end
  if scope == "STAGED_PLUGIN"
    abort "Expected one exact Fast Travel Phone source" unless verified_phone==1
    puts "KALOS_KA02_EXACT_STAGED_PHONE_FIXED_TARGETS_OBSERVED"
  end
  puts "KALOS_KA02_#{scope}_TRANSFER_SCOPE:" + JSON.generate(combined.merge(files: paths.length, files_with_computed: files_with_computed))
  puts "KALOS_KA02_#{scope}_COMPUTED_ROLES:" + JSON.generate(computed_roles.sort.to_h)
  puts "KALOS_KA02_LEXICAL_ONLY_NO_ALLOCATION"
end
