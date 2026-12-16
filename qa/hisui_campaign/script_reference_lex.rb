# Ruby is used only as a lexer. The input is never evaluated or required.
require "json"
require "ripper"

IGNORED = [:on_sp, :on_comment, :on_embdoc, :on_embdoc_beg, :on_embdoc_end].freeze
CALLS = %w[pbWarpToMap pbTransferPlayer pbTeleportToMap].freeze
SIMPLE_END = [",", ")", ";"].freeze

# Keep generic numeric hints distinct from typed map calls. Constants can
# be coordinates/items, and computed values are not decided by lexing.
def native_number(type, token)
  return nil unless type == :on_int && token.is_a?(String)
  text = token.delete("_")
  return nil if text.length > 10
  value = case text
          when /\A(?:0|[1-9][0-9]*)\z/ then Integer(text, 10)
          when /\A0[xX][0-9a-fA-F]+\z/ then Integer(text[2..], 16)
          when /\A0[bB][01]+\z/ then Integer(text[2..], 2)
          when /\A0[dD][0-9]+\z/ then Integer(text[2..], 10)
          when /\A0(?:[oO])?[0-7]+\z/ then Integer(text.sub(/\A0[oO]?/, ""), 8)
          end
  value if value && value.between?(1, 9999)
end

def next_number(tokens, offset)
  offset += 1 while tokens[offset]&.[](1) == :on_ignored_nl
  type, value = tokens[offset]&.values_at(1, 2)
  number = native_number(type, value)
  return nil unless number
  following = tokens[offset + 1]
  return nil if following && !SIMPLE_END.include?(following[2]) &&
                ![:on_nl, :on_ignored_nl].include?(following[1])
  number
end

def scan(source)
  tokens = Ripper.lex(source).reject { |token| IGNORED.include?(token[1]) }
  literal, opaque, hints = [], [], []
  tokens.each_with_index do |token, i|
    pos, kind, value = token
    number = native_number(kind, value)
    hints << [pos.first, number] if number && number >= 9000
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
  { literal_candidates: literal, opacity: opaque, high_literals: hints }
end

data = JSON.parse(STDIN.read)
raise ArgumentError, "Unexpected lexer input" unless data.is_a?(Array) && data.length <= 2500 && data.all? { |entry| entry.is_a?(String) }
puts JSON.generate(data.map { |entry| scan(entry) })
