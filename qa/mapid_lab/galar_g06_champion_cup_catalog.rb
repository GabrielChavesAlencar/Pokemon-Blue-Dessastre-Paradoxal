# Validate or compile the exact 14 Wyndon/Rose story parties, never rematches.
# No scene, battle, installer, species table or global Dynamax state is changed.
require "digest"
require "json"
require "fileutils"
module GameData
  module ClassMethodsSymbols;end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  module Stat
    def self.each_main;end
  end
  class Species;end
  class Ability;end
end

def check(v,msg);raise msg unless v;end
def sha(raw);Digest::SHA256.hexdigest(raw);end
def read_pin(root,path,hash,git:false)
  file=File.join(root,path)
  check(File.file?(file)&&!File.symlink?(file)&&File.realpath(file).start_with?(File.realpath(root)+File::SEPARATOR)&&
    File.size(file).between?(1,16_000_000),"unexpected input "+path)
  raw=File.binread(file)
  calculated=git ? Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw) : sha(raw)
  check(calculated==hash,"input digest mismatch "+path)
  raw
end
roles={
  "wyndon_semifinal_marnie"=>"GRIMMSNARL",
  "wyndon_semifinal_hop"=>nil,
  "rose_tower_oleana"=>"GARBODOR",
  "wyndon_finals_bede"=>"HATTERENE",
  "wyndon_finals_nessa"=>"DREDNAW",
  "wyndon_finals_bea"=>"MACHAMP",
  "wyndon_finals_allister"=>"GENGAR",
  "wyndon_finals_raihan"=>"DURALUDON",
  "energy_plant_rose"=>"COPPERAJAH",
  "wyndon_champion_leon"=>"CHARIZARD"
}.freeze
choice=%w[GROOKEY SCORBUNNY SOBBLE]
rivals=%w[INTELEON RILLABOOM CINDERACE]
leon=%w[CINDERACE INTELEON RILLABOOM]
members=JSON.parse(File.binread(File.join(__dir__,"galar_cup_story_rosters.json")))
r=members.fetch("rows")
check(members["schema"]=="galar-cup-base-story-rosters-v1"&&members["native"]==false&&r.is_a?(Array)&&r.size==14&&
 r.group_by{|x|x["role"]}.keys.sort==roles.keys.sort,"wrong authored Champion Cup source")
r.group_by{|x|x["role"]}.each do |name,lines|
  alternatives=%w[wyndon_semifinal_hop wyndon_champion_leon].include?(name)
  check(alternatives ? lines.map{|x|x["player_starter"]}==choice : lines.size==1&&!lines.first.key?("player_starter"),
    "invalid starter split "+name)
  lines.each_with_index do |x,i|
    edition={"wyndon_finals_bea"=>"sword","wyndon_finals_allister"=>"shield"}.fetch(name,"both")
    expected_size={"wyndon_finals_bede"=>4,"wyndon_champion_leon"=>6}.fetch(name,5)
    check(x["edition"]==edition&&["male","female"].include?(x["gender"])&&x["party"].size==expected_size&&
      x["party"].all?{|p|p.size.between?(2,3)&&p[0].match?(/\A[A-Z_0-9]+\z/)&&
        p[1].is_a?(Integer)&&p[1].between?(47,65)&&
        (p.size==2||(p[0]=="RAPIDASH"&&p[2]==1&&name=="wyndon_finals_bede"))},
        "unexpected team shape "+name)
    check(x["ace"]==(roles.fetch(name)||rivals[i])&&x["party"].last[0]==x["ace"]&&
      x["transform"]==(name=="wyndon_semifinal_hop" ? "dynamax" : "gigantamax"),"wrong ace or transform cue")
    expect={"format"=>"single","species"=>"TORKOAL","ability"=>"DROUGHT","observed_weather"=>"Sun",
      "reference"=>"https://www.youtube.com/watch?v=tFmP9gNzp4w","dynamax_mounted"=>false}
    check(name=="wyndon_finals_raihan" ? (x["native_opening"]==expect&&x["party"].first==["TORKOAL",53]) :
       !x.key?("native_opening"),"opening weather attached to the wrong fight")
    if name=="wyndon_champion_leon"
      check(x["party"][-2][0]==leon[i]&&x["party"][3][0]==%w[SEISMITOAD MRRIME RHYPERIOR][i],
        "incorrect champion variant")
    end
  end
end
puts "MAPID_GALAR_G06_CHAMPION_CUP_STORY_ROSTERS_OK roles=10 parties=14 editions=2 native=false"
puts "MAPID_GALAR_G06_WYNDON_RAIHAN_OPENING_SOURCE_OK format=single torkoal=DROUGHT ability_mounted=false native=false"
exit if ARGV==["--source-only"]

world,stock,engine,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&File.realpath(File.dirname(out))==tmp&&
  File.realpath(File.dirname(world))==tmp&&!File.symlink?(world)&&!File.exist?(out)&&!File.symlink?(out),
  "requires fresh hosted package directory")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |f,h|
  path="Data/Scripts/010_Data/002_PBS data/"+f
  eval(read_pin(engine,path,h,git:true),TOPLEVEL_BINDING,f,1)
end
raw=File.binread(File.join(world,"receipt.json"),65537)
check(raw.bytesize.between?(1,65536),"bad prior world receipt size")
w=JSON.parse(raw)
check(w.values_at("native","mounted","installer")==[false,false,false],"prior source already live")
species=Marshal.load(read_pin(stock,"Data/species.dat","ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",git:true))
abilities=Marshal.load(read_pin(stock,"Data/abilities.dat","9530a79f615f89518861135fe5abec4f4bf9b995",git:true))
check(abilities.key?(:DROUGHT),"stock battle engine has no Drought")
types={}
parties={}
raihan_opening=nil
r.each do |row|
  role=row.fetch("role");tag=:"BLUE_GALAR_CUP_#{role.upcase}"
  # BaseMoney is the existing adaptation's neutral payout multiplier.
  # No official retail payout is claimed by this distinct authored type.
  types[tag]||=GameData::TrainerType.new(id:tag,real_name:"Desafiante de Galar",gender:row["gender"]=="female" ? 1 : 0,
    base_money:80,pbs_file_suffix:"galar_cup_story")
  ver=row["player_starter"] ? choice.index(row["player_starter"]) : 0
  key=[tag,row["name"],ver]
  team=row["party"].each_with_index.map do |entry,poke_index|
    sp,level,form=entry;id=sp.to_sym
    check(species.key?(id)&&(!form||species.values.any?{|v|v.instance_variable_get(:@species)==id&&
      v.instance_variable_get(:@form)==form}),"missing signed stock species/form "+sp)
    obj={species:id,level:level}.merge(form ? {form:form} : {})
    if role=="wyndon_finals_raihan"&&poke_index==0
      stock_torkoal=species.fetch(:TORKOAL)
      slot=stock_torkoal.instance_variable_get(:@abilities)&.index(:DROUGHT)
      if slot.nil?
        hidden=stock_torkoal.instance_variable_get(:@hidden_abilities)&.index(:DROUGHT)
        slot=hidden+2 if hidden.is_a?(Integer)  # Stock Essentials hidden indices start at two.
      end
      check(id==:TORKOAL&&slot.is_a?(Integer),"Drought is absent from the exact normal and hidden ability tables")
      obj.merge!(ability: :DROUGHT,ability_index:slot)
      raihan_opening={format:"single",species:id,ability: :DROUGHT,ability_index:slot,weather_rule:"stock ability only"}
    end
    obj
  end
  check(!parties.key?(key),"duplicate late-game trainer")
  parties[key]=GameData::Trainer.new(id:key,trainer_type:tag,real_name:row["name"],version:ver,
    real_lose_text:"Você venceu!",pokemon:team,items:[],pbs_file_suffix:"galar_cup_story")
end
check(types.size==10&&parties.size==14,"lost scoped trainer roles")
FileUtils.mkdir(out)
receipt={"trainer_types.dat"=>types,"trainers.dat"=>parties}.to_h do |f,entries|
  rel="Data/"+f
  old=w.fetch("files").fetch(rel)
  before=Marshal.load(read_pin(world,rel,old))
  check((before.keys&entries.keys).empty?,"shadowing an existing story trainer: "+f)
  data=Marshal.dump(before.merge(entries));a=Marshal.load(data)
  if f=="trainers.dat"
    row=a.fetch([:BLUE_GALAR_CUP_WYNDON_FINALS_RAIHAN,"Raihan",0])
    check(row.pokemon.first.values_at(:species,:ability,:ability_index)==
      [:TORKOAL,:DROUGHT,raihan_opening.fetch(:ability_index)]&&
      row.pokemon.drop(1).none?{|m|m.key?(:ability)},"unexpected weather assignment")
  end
  check(a.size==before.size+entries.size&&before.all?{|k,v|Marshal.dump(v)==Marshal.dump(a.fetch(k))},
    "stock trainer changed")
  File.binwrite(File.join(out,f),data)
  [f,{before:old,after:sha(data),new:entries.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({source:sha(raw),files:receipt,armed:false,
  raihan_opening:raihan_opening,runtime_weather_executed:false,runtime_dynamax:false,native:false,installer:false,mounted:false})+"\n")
puts "MAPID_GALAR_G06_CHAMPION_CUP_TYPED_CATALOG_OK roles=10 parties=14 no_stock_changes=true native=false"
puts "MAPID_GALAR_G06_WYNDON_RAIHAN_DROUGHT_TYPED_OK lead=TORKOAL ability=DROUGHT no_weather_override=true native=false"
