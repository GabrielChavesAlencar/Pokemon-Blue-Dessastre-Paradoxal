# Detached first-Hop compiler, using pinned Essentials 21.1 constructors and
# exact existing binary catalogs. This never rewrites a checkout or opens the game.
require "digest"
require "json"
require "fileutils"
require "pathname"
module GameData
  module ClassMethodsSymbols; end
  module InstanceMethods
    def get_property_for_PBS(_); nil; end
  end
  module Stat
    # This locked source has no explicit IV or EV hashes. Default values apply
    # when the engine instantiates the trainer's party.
    def self.each_main; end
  end
  class Species; end
  class Move; end
  class Ability; end
end

def check(ok,m); raise m unless ok;end
def verified(path,blob)
  p=Pathname.new(path)
  check(p.file?&&!p.symlink?&&p.size.between?(1,18_000_000),"unsafe compiler input")
  raw=p.binread
  check(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==blob,"wrong binary or PBS identity: #{p.basename}")
  raw
end
rows={
  "Data/trainer_types.dat"=>"f21d3c70fb87eb589048d04bb3acb0510166b28d",
  "Data/trainers.dat"=>"591a6285f842f627c43791a0cecede66d9f2b970",
  "Data/species.dat"=>"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",
  "Data/moves.dat"=>"698261511dcc72b5403c39da2e9bea0d57d58ebc",
  "Data/abilities.dat"=>"9530a79f615f89518861135fe5abec4f4bf9b995"
}
repo,essentials,dest=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
out=File.expand_path(dest)
check(ENV["GITHUB_ACTIONS"]=="true"&&!File.exist?(out)&&!File.symlink?(out)&&
      File.realpath(File.dirname(out))==tmp,"only fresh hosted scratch can be modified")
base=File.join(essentials,"Data/Scripts/010_Data/002_PBS data")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |f,pin|
  file=File.join(base,f)
  eval(verified(file,pin),TOPLEVEL_BINDING,file)
end
stock=rows.to_h{|file,pin|[file,Marshal.load(verified(File.join(repo,file),pin))]}
tt=stock.fetch("Data/trainer_types.dat")
tr=stock.fetch("Data/trainers.dat")
check(tt.is_a?(Hash)&&tr.is_a?(Hash)&&tt.size>100&&tr.size>100&&
      tt.all?{|k,v|v.is_a?(GameData::TrainerType)&&k==v.id}&&
      tr.all?{|k,v|v.is_a?(GameData::Trainer)&&k==v.id},"unexpected stock trainer catalogue shape")
pbs=File.expand_path("galar_g01r_pbs",__dir__)
typ=verified(File.join(pbs,"trainer_types_galar_first_hop.txt"),"e0126c161566df389616079689301d17afb53c5c")
ptext=verified(File.join(pbs,"trainers_galar_first_hop.txt"),"c83f529932f155cd899fb988fabefc313f9459b3")
typ.force_encoding("UTF-8")
ptext.force_encoding("UTF-8")
type=:BLUE_GALAR_HOP_QA
type_lines=typ.lines.map(&:strip).reject{|l|l.empty?||l.start_with?("#")}
check(type_lines==["[BLUE_GALAR_HOP_QA]","Name = Treinador Pokémon","Gender = Male",
                    "BaseMoney = 80","SkillLevel = 10"],"wrong signed trainer type")
candidate_type=GameData::TrainerType.new(id:type,real_name:type_lines[1].split(" = ",2).last,
        gender:0,base_money:80,skill_level:10,pbs_file_suffix:"galar_first_hop")
table=ptext.lines.map(&:strip).reject{|l|l.empty?||l.start_with?("#")}
compiled={}
type_rival=type
until table.empty?
  id=/\A\[BLUE_GALAR_HOP_QA,Hop,([012])\]\z/.match(table.shift)
  lose=/\ALoseText = (.+)\z/.match(table.shift)
  check(id&&lose,"invalid trainer header")
  mons=2.times.map do
    row=/\APokemon = ([A-Z]+),(\d+)\z/.match(table.shift)
    moves=/\AMoves = ([A-Z]+(?:,[A-Z]+)*)\z/.match(table.shift)
    ability=/\AAbility = ([A-Z]+)\z/.match(table.shift)
    gender=table.shift
    check(row&&moves&&ability&&gender=="Gender = Male","invalid known Hop member")
    species=row[1].to_sym
    mv=moves[1].split(",").map(&:to_sym)
    ab=ability[1].to_sym
    check(stock.fetch("Data/species.dat").key?(species)&&
          mv.all?{|m|stock.fetch("Data/moves.dat").key?(m)}&&
          stock.fetch("Data/abilities.dat").key?(ab),"Hop roster symbol absent in exact runtime stock")
    {species:species,level:Integer(row[2],10),moves:mv,ability:ab,gender:0}
  end
  version=Integer(id[1],10)
  key=[type_rival,"Hop",version]
  check(!compiled.key?(key),"duplicate roster")
  compiled[key]=GameData::Trainer.new(id:key,trainer_type:type_rival,real_name:"Hop",
      version:version,items:[],real_lose_text:lose[1],pokemon:mons,pbs_file_suffix:"galar_first_hop")
end
check(compiled.keys.map(&:last)==[0,1,2]&&compiled.values.map{|t|t.pokemon.map{|p|p.values_at(:species,:level)}}==
  [[[:WOOLOO,3],[:SOBBLE,5]],[[:WOOLOO,3],[:GROOKEY,5]],[[:WOOLOO,3],[:SCORBUNNY,5]]],"wrong story edition roster")
check(!tt.key?(type)&&(tr.keys & compiled.keys).empty?,"existing stock trainer collision")
FileUtils.mkdir(out)
report={}
[["trainer_types.dat",tt,{type=>candidate_type}],["trainers.dat",tr,compiled]].each do |name,old,added|
  common=old.transform_values{|r|Digest::SHA256.hexdigest(Marshal.dump(r))}
  blob=Marshal.dump(old.merge(added))
  validate=Marshal.load(blob)
  check(validate.keys==old.keys+added.keys&&common.all?{|k,h|Digest::SHA256.hexdigest(Marshal.dump(validate.fetch(k)))==h},
    "append rewrote an existing stock trainer or type")
  check(added.all?{|k,v|Marshal.dump(validate.fetch(k))==Marshal.dump(v)},"compiled record changed on reload")
  File.binwrite(File.join(out,name),blob)
  report[name]={"original_rows"=>old.size,"added_rows"=>added.size,"sha256"=>Digest::SHA256.hexdigest(blob)}
end
File.write(File.join(out,"receipt.json"),JSON.generate({"catalogs"=>report,"existing_rows_changed"=>0,
    "trainer_actual_gameplay"=>false,"profile_written"=>false,"installer"=>false})+"\n")
puts "MAPID_GALAR_G01B_HOP_TRAINER_COMPILE_OK types=1 trainers=3 stock_changed=0 native=false installer=false"
