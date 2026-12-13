# Scratch data only; actual Game.exe save loading is tested separately.
require_relative "../../scripts/regions/GalarSoniaDexSaveGuard"
G=BlueGalarSoniaDexSaveGuard
Owner=Struct.new(:pokedex)
class ProbeDex
  attr_accessor :fault
  attr_reader :resets,:seen,:owned
  def initialize(flags)
    @unlocked_dexes=flags
    @accessible_dexes=[0]
    @seen={SKWOVET:true}
    @owned={GROOKEY:true}
    @resets=0
  end
  def dexes_count;@unlocked_dexes.length;end
  def unlocked?(n); @unlocked_dexes[n]==true;end
  def refresh_accessible_dexes
    @resets+=1
    @accessible_dexes=[0,@unlocked_dexes.last ? -1 : 0].uniq
    raise "fault" if @fault
  end
end
def assert(t)
  raise "failed at #{caller_locations(1,1).first.lineno}" unless t
end
legacy=(0...35).map{|k|[("LEGACY"+k.to_s).to_sym]}
galar=(1..400).map{|k|("GAL"+k.to_s).to_sym}
rows=legacy+[galar]
old_sha=G.digest(legacy)
galar_sha=Digest::SHA256.hexdigest(galar.join("\n")+"\n")
assert(G.catalog?(rows,old_sha,galar_sha))
options={legacy_digest:old_sha,ordered_digest:galar_sha}
[false,true].each do |national|
  flags=Array.new(35){|i| i%3==0}+[national]
  dx=ProbeDex.new(flags)
  $player=Owner.new(dx)
  assert(G.align!($player,dx,rows,**options,attest_previous:proc{false})==:unverified_previous)
  assert(dx.dexes_count==36 && dx.unlocked?(-1)==national && dx.resets==0)
  attest=proc { |owner,d,s| owner.equal?($player)&&d.equal?(dx)&&s==old_sha }
  assert(G.align!($player,dx,rows,**options,attest_previous:attest)==:aligned_locked)
  assert(dx.dexes_count==37 && !dx.unlocked?(35) && dx.unlocked?(-1)==national &&
         Array.new(35){|i|dx.unlocked?(i)}==flags.first(35) &&
         dx.seen=={SKWOVET:true} && dx.owned=={GROOKEY:true} && dx.resets==1)
  assert(G.align!($player,dx,rows,**options,attest_previous:nil)==:ready && dx.resets==1)
end
dx=ProbeDex.new(Array.new(36,false));$player=Owner.new(dx)
assert(G.align!($player,dx,rows.reverse,**options,attest_previous:proc{true})==:unverified)
assert(G.align!(Owner.new(dx),dx,rows,**options,attest_previous:proc{true})==:unverified)
dx.fault=true
begin
  G.align!($player,dx,rows,**options,attest_previous:proc{true})
  raise "missing rollback"
rescue RuntimeError=>e
  assert(e.message=="fault" && dx.dexes_count==36)
end
puts "MAPID_GALAR_G02_DEX_FLAG_LAYOUT_OK legacy36=preserved fresh37=unchanged national_true_false=true installed=false"
