require "digest"
require_relative "BlueAndroidKantoFlash"

module Settings
  HM_SKILLS=[:FLASH].freeze
  MISC_SKILLS=[].freeze
  HEAL_SKILLS=[].freeze
  CUSTOM_SKILLS=[].freeze
  HM_SKILLS_REQUIRE_BADGE=false
  BADGE_FOR_FLASH=0
  def self.bag_pocket_names
    ["Items","Medicine","Poké Balls","TMs & HMs","Berries","Mail","Battle Items","Key Items","Z-Crystals"]
  end
  def self.get_zcrystal_pocket;9;end
end

module GameData
  class Species
    attr_reader :species,:form
    def initialize(key,form=0)
      @species,@form=key,form
      @moves=[];@tutor_moves=[];@egg_moves=[]
    end
    def self.try_get(k);new(k) if $pbs_ids.include?(k);end
  end
  MoveRow=Struct.new(:id,:name)
  module Move
    def self.try_get(m);MoveRow.new(:FLASH,"Flash") if m==:FLASH;end
    def self.exists?(m);!try_get(m).nil?;end
    def self.get(m);try_get(m)||raise;end
  end
  class Item
    attr_reader :id,:pocket,:move,:consumable
    def initialize(id,pocket,move,kind,consumable)
      @id,@pocket,@move,@kind,@consumable=id,pocket,move,kind,consumable
    end
    def is_HM?;@kind==:hm;end
    TABLE={
      BLUE_KANTO_HM_FLASH:new(:BLUE_KANTO_HM_FLASH,9,:FLASH,:hm,false),
      HM05:new(:HM05,9,:WATERFALL,:hm,false), TM70:new(:TM70,9,:FLASH,:tr,true)
    }
    def self.try_get(i);TABLE[i.to_sym] if i.respond_to?(:to_sym);end
  end
end
class Pokemon
  attr_accessor :egg,:fainted
  attr_reader :species_data,:moves
  def initialize(key,form=0)
    @species_data=GameData::Species.new(key,form)
    @moves=[:TACKLE,:GROWL,:QUICKATTACK,:PROTECT]
  end
  def egg?;@egg==true;end
  def fainted?;@fainted==true;end
  def hasMove?(id);@moves.include?(id);end
  def compatible_with_move?(m);m==:TACKLE;end
  def name;species_data.species.to_s;end
end
class Trainer
  attr_reader :party
  def initialize(a);@party=a;end
end
class PokemonBag
  attr_reader :registered_items
  def initialize(data)
    @pockets=data
    @registered_items=[:BLUE_KANTO_HM_FLASH]
  end
  def pockets;rearrange;@pockets;end
  def quantity(id)
    item=GameData::Item.try_get(id)
    @pockets[item.pocket].sum{|a|a[0]==item.id ? a[1] : 0}
  end
  def has?(id);quantity(id)>0;end
  def can_add?(*);true;end
  def add(*);true;end
  def remove(*);true;end
  private
  def rearrange;nil;end
end
module BlueRegions
  def self.field_access(state,region,action,allow)
    raise "invalid field request" unless state["current"]=="KANTO"&&region=="KANTO"&&action=="FLASH"&&!allow
    $badge ? :tool : :badge
  end
end
module BlueRegionalPolicy
  def self.state;{"current"=>$region};end
  def self.field_result(*);:old_handler;end
end
module HiddenMoveHandlers
  def self.hasHandler(move);move==:FLASH;end
  def self.triggerCanUseMove(move,mon,_)
    move==:FLASH&&BlueRegionalPolicy.field_result(move,mon)==:allowed&&$dark&&!$lit
  end
  def self.triggerUseMove(move,mon)
    raise "missing actual Flash handler" unless move==:FLASH
    $uses+=1
    $lit=true
    true
  end
end
module MenuHandlers
  def self.add(area,key,handlers);@m=handlers if area==:party_menu&&key==:field_skill;end
  def self.menu;@m;end
end
def _INTL(x,*);x;end
def pbCanUseHiddenMove?(mon,move,show=true);HiddenMoveHandlers.triggerCanUseMove(move,mon,show);end
def pbCheckHiddenMoveBadge(*);$badge;end
def pbConfirmUseHiddenMove(mon,move);$confirm;end
class TestScreen
  def scene;self;end
  def pbShowCommands(_,choices,_pos)
    raise "Flash not listed" unless choices.any?{|r|r.is_a?(Array)&&r[0]=="Flash"}
    if @count
      return -1
    end
    @count=1
    choices.index{|r|r.is_a?(Array)&&r[0]=="Flash"}
  end
  def pbEndScene;@ended=true;end
end
def check(x);raise "Flash fixture at #{caller_locations(1,1)[0].lineno}" unless x;end
def ghash(x);Digest::SHA1.hexdigest("blob #{x.bytesize}\0"+x);end
menu,pbs,learnset=ARGV
raw=File.binread(learnset)
check(ghash(raw)=="0aa21e85be2f970536c8ed901c556013c16327e5")
frlg=raw.scan(/\[SPECIES_([A-Z0-9_]+)\]\s*=\s*TMHM_LEARNSET\((.*?)\),/m).select{|_,moves|moves.include?("TMHM(HM05_FLASH)")}
normalized=frlg.map{|n,_|{"MR_MIME"=>"MRMIME","HO_OH"=>"HOOH"}.fetch(n,n).to_sym}
check(normalized.size==155&&normalized==BlueAndroidKantoFlash::SPECIES)
original=File.binread(pbs)
check(ghash(original)=="039f1ec8e19aa0cd3328793ffeaf83a68ca9baef")
$pbs_ids=original.scan(/^\[([A-Z0-9_]+)\]\s*$/).flatten.map(&:to_sym)
check((normalized-$pbs_ids).empty?)

load File.expand_path(menu)
check(BlueAndroidKantoFlash.install!&&BlueAndroidKantoFlash.install!)
scope=MenuHandlers.menu
check(scope&&GameData::Item.try_get(:BLUE_KANTO_HM_FLASH).pocket==4)
check(GameData::Item.try_get(:HM05).pocket==9&&GameData::Item.try_get(:HM05).move==:WATERFALL)
check(GameData::Item.try_get(:TM70).pocket==9&&GameData::Item.try_get(:TM70).consumable)
before=Array.new(10){[]}
before[4]=[[:POKEBALL,1],[:BLUE_KANTO_HM_FLASH,2]]
before[9]=[[:HM05,1],[:BLUE_KANTO_HM_FLASH,3],[:TM70,8],[:ZCRYSTAL,5]]
snapshot=Marshal.load(Marshal.dump(before))
$bag=PokemonBag.new(before)
check($bag.quantity(:BLUE_KANTO_HM_FLASH)==5&&$bag.pockets[9]==snapshot[9].reject{|r|r[0]==:BLUE_KANTO_HM_FLASH})
check($bag.pockets[4]==snapshot[4]+[[:BLUE_KANTO_HM_FLASH,3]]&&before==snapshot)
check($bag.quantity(:BLUE_KANTO_HM_FLASH)==5&&$bag.registered_items==[:BLUE_KANTO_HM_FLASH])
voltorb=Pokemon.new(:VOLTORB)
clefairy=Pokemon.new(:CLEFAIRY)
bad=Pokemon.new(:CHARMANDER)
alternate=Pokemon.new(:VOLTORB,1)
check(voltorb.compatible_with_move?(:FLASH)&&clefairy.compatible_with_move?("FLASH")&&
      !bad.compatible_with_move?(:FLASH)&&!alternate.compatible_with_move?(:FLASH)&&bad.compatible_with_move?(:TACKLE))
$player=Trainer.new([voltorb,clefairy,bad])
$region="KANTO";$badge=false;$dark=true;$lit=false;$uses=0
check(BlueRegionalPolicy.field_result(:FLASH,voltorb)==:badge)
$badge=true
check(BlueRegionalPolicy.field_result(:FLASH,bad)==:pokemon)
bad.egg=true
check(BlueRegionalPolicy.field_result(:FLASH,bad)==:pokemon)
clefairy.fainted=true
check(BlueRegionalPolicy.field_result(:FLASH,clefairy)==:pokemon)
clefairy.fainted=false
$confirm=true
[voltorb,clefairy].each do |mon|
  $lit=false
  $dark=true
  check(!mon.hasMove?(:FLASH)&&scope["condition"].call(TestScreen.new,[mon],0))
  ret=scope["effect"].call(TestScreen.new,[mon],0)
  check(ret==[mon,:FLASH]&&HiddenMoveHandlers.triggerUseMove(*ret.reverse))
  check(mon.moves==[:TACKLE,:GROWL,:QUICKATTACK,:PROTECT])
  check(!HiddenMoveHandlers.triggerUseMove(:FLASH,mon))
end
$dark=false;$lit=false
check(!HiddenMoveHandlers.triggerUseMove(:FLASH,voltorb)&&!$lit&&$uses==2)
$region="HOENN"
check(BlueRegionalPolicy.field_result(:FLASH,voltorb)==:old_handler)
$region="KANTO"
legacy=Array.new(10){[]};legacy[9]=[[:HM05,1],[:TM70,1]]
$bag=PokemonBag.new(legacy)
check(BlueRegionalPolicy.field_result(:FLASH,voltorb)==:hm)
puts "MAPID_ANDROID_KANTO_FLASH_POCKET4_OFFSLOT_OK frlg=155 tested=VOLTORB,CLEFAIRY real_phone=false saves=0"
