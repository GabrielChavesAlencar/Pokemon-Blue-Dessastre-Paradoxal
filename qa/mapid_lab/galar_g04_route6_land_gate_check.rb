require_relative "../../scripts/regions/GalarRoute6Story"
require_relative "../../scripts/regions/GalarRoute6LandGate"
terra,comb=ARGV.map{|f|File.binread(f)}
actual=JSON.parse(terra)
combined=JSON.parse(comb)
h=->(x){Digest::SHA256.hexdigest(x)}
band,group=actual["bands"].find{|_,d|!d["cells"].empty?}
pt=group["cells"].first
band=band.to_i
$game_map=Object.new
$game_player=Struct.new(:x,:y).new(*pt)
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
ledger=Struct.new(:road_open) do
  def road_open?;road_open;end
end.new(false)
arm=true
signature=true
step=Object.new
actor=Object.new
mark=10
def ck(v);raise "Route 6 habitat gate accepted invalid point or receipts" unless v;end
build=->(pin){
  BlueGalarRoute6LandGate.prepare(terrain:terra,terrain_pin:h.call(terra),combined:comb,combined_pin:pin,
    edition: :shield,ledger:ledger,verify_map:->(m,k,p){signature&&m.equal?($game_map)&&k==band&&
      p==combined["bands"][k.to_s].values_at("candidate_sha256","role_sha256","atlas_sha256")},
    verify_step:->(m,a,from,to,r){m.equal?($game_map)&&a.equal?($game_player)&&r.equal?(step)},
    verify_actor:->(m,a,c,r){m.equal?($game_map)&&a.equal?($game_player)&&r.equal?(actor)},
    terrain_tag:->(_m,_c){mark},armed:->{arm})
}
ck(build.call("e"*64).nil?)
x=build.call(h.call(comb))
prev=[pt[0]-1,pt[1]]
ck(x&&!x.hidden_for(band,prev,step)&&!x.visible_for(band,pt,actor))
ledger.road_open=true
ck(x.hidden_for(band,prev,step)==BlueGalarRoute6Story.land(:shield,:hidden))
ck(x.visible_for(band,pt,actor)==BlueGalarRoute6Story.land(:shield,:visible))
ck(!x.hidden_for(band,pt,step)&&!x.hidden_for(band,prev,Object.new)&&!x.visible_for(band,pt,step))
mark=0
ck(!x.hidden_for(band,prev,step))
mark=10
signature=false
ck(!x.visible_for(band,pt,actor))
signature=true
arm=false
ck(!x.hidden_for(band,prev,step))
puts "MAPID_GALAR_G04_ROUTE6_COMBINED_LAND_GATE_OK hidden=1 visible=1 guarded=true native=false"
