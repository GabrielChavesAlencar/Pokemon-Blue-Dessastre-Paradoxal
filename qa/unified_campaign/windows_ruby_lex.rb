# Ruby is used only as a lexer. The input is never evaluated or required.
require "json"
require "ripper"

IGNORED = [:on_sp, :on_comment, :on_embdoc, :on_embdoc_beg, :on_embdoc_end].freeze
CALLS = %w[pbWarpToMap pbTransferPlayer pbTeleportToMap].freeze
SIMPLE_END = [",", ")", ";"].freeze

def next_number(tokens, offset)
  offset += 1 while tokens[offset]&.[](1) == :on_ignored_nl
  type, value = tokens[offset]&.values_at(1, 2)
  return nil unless type == :on_int && value.match?(/\A[1-9][0-9]{0,2}\z/)
  following = tokens[offset + 1]
  return nil if following && !SIMPLE_END.include?(following[2]) &&
                ![:on_nl, :on_ignored_nl].include?(following[1])
  Integer(value, 10)
end

def scan(source)
  tokens = Ripper.lex(source).reject { |token| IGNORED.include?(token[1]) }
  literal, opaque = [], []
  tokens.each_with_index do |token, i|
    pos, kind, value = token
    if kind == :on_ident && CALLS.include?(value)
      next if tokens[i - 1]&.values_at(1, 2) == [:on_kw, "def"] && i > 0
      offset = tokens[i + 1]&.[](2) == "(" ? i + 2 : i + 1
    elsif kind == :on_ident && value == "player_new_map_id" &&
          tokens[i - 2]&.values_at(1, 2) == [:on_gvar, "$game_temp"] && i >= 2 &&
          tokens[i - 1]&.[](2) == "." && tokens[i + 1]&.[](2) == "="
      offset = i + 2
    elsif kind == :on_ident && value == "map_id" &&
          tokens[i - 2]&.values_at(1, 2) == [:on_gvar, "$game_map"] && i >= 2 &&
          tokens[i - 1]&.[](2) == "." && %w[== != ===].include?(tokens[i + 1]&.[](2))
      offset = i + 2
    else
      next
    end
    result = next_number(tokens, offset)
    # Output positions/method categories only, never source strings.
    if result
      literal << [pos.first, value, result]
    else
      opaque << [pos.first, value]
    end
  end
  { literal_candidates: literal, opacity: opaque }
end

data = JSON.parse(STDIN.read)
raise ArgumentError, "Unexpected lexer input" unless data.is_a?(Array) && data.length <= 2500
puts JSON.generate(data.map { |entry| scan(entry) })
