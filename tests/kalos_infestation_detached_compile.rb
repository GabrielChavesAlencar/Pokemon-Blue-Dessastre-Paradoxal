# Tests only the isolation contract with a stand-in compiler. The GitHub
# Windows Game.exe proof separately invokes the real installed PBS parser.
module GameData
  class Item
    PBS_BASE_FILENAME="items"
    DATA={}
    attr_reader :id
    def self.schema; :native_item_schema; end
    def initialize(attrs); @id=attrs.fetch(:id); end
  end
end
module Compiler
  class << self; attr_accessor :rows,:received,:validated; end
  def self.compile_PBS_file_generic(target,path)
    @received=[target,path]
    target::DATA.clear
    raise "wrong schema/base" unless target.schema==:native_item_schema && target::PBS_BASE_FILENAME=="items"
    @rows.each do |key|
      attrs={id:key}
      yield(false,attrs)
      raise "duplicate item" if target.exists?(key)
      target.register(attrs)
    end
    yield(true,nil)
    target.save
  end
  def self.validate_compiled_item(attrs); (@validated||=[]) << attrs.fetch(:id); end
end
require_relative "../qa/kalos_r17_native/check_viola_battle"
Q=KalosR17DryWindowsProof
base=GameData::Item::DATA
old=GameData::Item.new(id: :TM83)
base[:TM83]=old
base_before=Marshal.dump(base.dup)
draft="PBS/items_kalos_infestation_draft.txt"
Compiler.rows=[Q::ITEM]
product=Q.compile_one_test_item(draft)
raise unless product.is_a?(GameData::Item) && product.id==Q::ITEM &&
             Compiler.received==[Q::DetachedItemCompile,draft] && Compiler.validated==[Q::ITEM]
raise unless Q::DetachedItemCompile::DATA.empty? && GameData::Item::DATA.equal?(base) &&
             base.fetch(:TM83).equal?(old) && Marshal.dump(base.dup)==base_before
[[Q::ITEM,:TM83],[Q::ITEM,Q::ITEM],[],[:REPEL]].each do |bad|
  Compiler.rows=bad
  begin
    Q.compile_one_test_item(draft)
  rescue RuntimeError
    raise unless Q::DetachedItemCompile::DATA.empty? && Marshal.dump(base.dup)==base_before
  else
    raise "detached compiler accepted unexpected input"
  end
end
puts "KALOS_INFESTATION_DETACHED_COMPILER_ISOLATION_UNIT_ONLY"
