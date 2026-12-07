# Headless facades for four exact stock compiler methods and the unmodified
# indexing methods extracted from the pinned game archive and SHA-checked.
class FileLineData
  class << self
    attr_accessor :file
    def setLine(_line, _number); end
    def linereport; "detached QA input"; end
  end
end

module Graphics
  def self.update; end
end

module Settings
  USE_CURRENT_REGION_DEX = false
end

class Game_Temp
  attr_accessor :regional_dexes_data
end

module GameData
  class Species
    Entry = Struct.new(:id, :species)
    class << self
      attr_accessor :entries
      def try_get(value); @entries[value.to_s]; end
      def each_species(&b); @entries.each_value(&b); end
    end
  end
end

def _INTL(message, *args)
  message.gsub(/\{(\d+)\}/) { args.fetch(Regexp.last_match(1).to_i - 1).to_s }
end

def validate(specification)
  raise "unexpected validation args" unless specification.all? { |value, type| value.is_a?(type) }
end

def load_data(path)
  raise "unexpected in-memory load path" unless path == "Data/regional_dexes.dat"
  $qa_captured_data
end

def verify(ok, message)
  raise "detached proof failed: #{message}" unless ok
end

class HeadlessCompiler
  attr_reader :data, :bytes
  def compile_pbs_file_message_start(_path); end
  def process_pbs_file_message_end; end
  def save_data(value, path)
    verify(path == "Data/regional_dexes.dat", "unexpected compiler output path")
    verify(value.is_a?(Array) && value.all? do |row|
      row.is_a?(Array) && row.all? { |species| species.is_a?(Symbol) }
    end, "unexpected compiled shape")
    @data = value.map { |row| row.freeze }.freeze
    @bytes = Marshal.dump(@data)
  end
end

directory = File.realpath(ARGV.fetch(0))
stock_compiler = File.join(directory, "compiler.rb")
stock_player = File.join(directory, "player.rb")
stock_loader = File.join(directory, "loader.rb")
class HeadlessPokedex; end
HeadlessCompiler.class_eval(File.read(stock_compiler), stock_compiler, 1)
HeadlessPokedex.class_eval(File.read(stock_player), stock_player, 1)
Object.class_eval(File.read(stock_loader), stock_loader, 1)
GameData::Species.entries = File.readlines(File.join(directory, "known-species.txt"), chomp: true).to_h do |text|
  [text, GameData::Species::Entry.new(text.to_sym, text.to_sym).freeze]
end.freeze

base_file = File.join(directory, "original.txt")
append_file = File.join(directory, "fragment.txt")
baseline = HeadlessCompiler.new
baseline.compile_regional_dexes(base_file)
verify(baseline.bytes == File.binread(File.join(directory, "old-compiled.dat")), "untouched recompile differs")
index = baseline.data.length
verify(index == 35, "append index not derived from the actual manifest")
$qa_captured_data = baseline.data
$game_temp = nil
old = HeadlessPokedex.new
old.unlock(-1)
verify(old.dexes_count == index + 1 && old.unlocked?(index) && old.unlocked?(-1), "old National alias absent")

candidate = HeadlessCompiler.new
candidate.compile_regional_dexes(base_file, append_file)
verify(candidate.data.length == index + 1 && candidate.data.take(index) == baseline.data, "existing slots differ")
verify(candidate.data[index].length == 151 && candidate.data[index].uniq.length == 151, "new Mountain length/order failed")

# No real save is read, changed or created: these fixtures exist only in memory.
$qa_captured_data = candidate.data
$game_temp = nil
fresh = HeadlessPokedex.new
verify(fresh.dexes_count == index + 2 && !fresh.unlocked?(index) && !fresh.unlocked?(-1), "new array size/default differs")
verify(pbGetRegionalNumber(index, :DIGLETT) == 1 &&
       pbGetRegionalNumber(index, :MEWTWO) == 151 &&
       pbGetRegionalNumber(index, :BULBASAUR) == 0 &&
       pbAllRegionalSpecies(index) == candidate.data[index], "actual number/list methods failed")
fresh.unlock(index)
verify(fresh.unlocked?(index) && !fresh.unlocked?(-1), "fresh Mountain aliases National")
fresh.unlock(-1)
verify(fresh.unlocked?(index) && fresh.unlocked?(-1), "explicit National unlock failed")
verify(old.dexes_count == index + 1 && old.unlocked?(index) && old.unlocked?(-1),
       "legacy object did not expose unsafe alias")

def refuse(directory, base_file, data, error)
  path = File.join(directory, "negative.txt")
  File.write(path, data)
  compiler = HeadlessCompiler.new
  begin
    compiler.compile_regional_dexes(base_file, path)
  rescue RuntimeError => e
    verify(e.message.include?(error) && compiler.data.nil?, "wrong rejection: #{e.message}")
    return
  end
  raise "unexpected acceptance of detached negative case"
end

refuse(directory, base_file, "[29]\nDIGLETT\n", "defined at least twice")
refuse(directory, base_file, "[35]\nDIGLETT\nDIGLETT\n", "listed twice")
refuse(directory, base_file, "[35]\nBLUE_UNKNOWN_NOT_A_SPECIES\n", "Undefined species")
File.binwrite(File.join(directory, "candidate.dat"), candidate.bytes)
puts "KALOS_MOUNTAIN_RUBY_CONSUMER_OK baseline_bytes_equal=true numbering=1..151 " \
     "fresh_separate=true old_national_alias=true invalid_cases=3 real_save=false"
