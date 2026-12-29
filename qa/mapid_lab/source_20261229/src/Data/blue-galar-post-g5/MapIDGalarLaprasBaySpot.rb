# Native verified scoped source-slot correction; canonical tables unchanged.
module MapIDGalarLaprasBaySpotCandidate
  extend self
  FACES=[[[64,16],[63,16]],[[64,16],[64,15]],[[15,16],[16,16]],[[60,23],[59,23]],[[15,11],[16,11]],[[29,22],[29,21]],[[11,4],[12,4]],[[11,4],[11,3]],[[67,8],[66,8]],[[67,8],[67,7]],[[14,14],[15,14]],[[10,3],[11,3]],[[10,3],[10,2]],[[33,0],[34,0]],[[33,0],[33,1]],[[20,20],[20,19]],[[16,17],[17,17]],[[16,17],[16,16]],[[27,22],[27,21]],[[31,23],[31,22]],[[31,0],[31,1]],[[12,5],[13,5]],[[12,5],[12,4]],[[34,24],[34,23]],[[68,7],[67,7]],[[15,10],[16,10]],[[14,13],[15,13]],[[65,15],[64,15]],[[18,19],[18,18]],[[22,21],[22,20]],[[68,6],[67,6]],[[15,9],[16,9]],[[14,7],[14,6]],[[59,24],[58,24]],[[59,24],[59,23]],[[28,22],[28,21]],[[67,9],[66,9]],[[66,12],[65,12]],[[13,6],[14,6]],[[13,6],[13,5]],[[32,23],[32,22]],[[32,0],[32,1]],[[66,11],[65,11]],[[23,21],[23,20]],[[65,14],[64,14]],[[26,22],[26,21]],[[68,5],[67,5]],[[15,8],[16,8]],[[19,5],[18,5]]].freeze
  PINS={"Data/blue-galar-post-g5/SelectedEncounterReleaseData.rb"=>"ba392a90ee932dcdbab06807332890b8408ba9f994c6577fbfd4cf7a699a9cc2","Data/blue-galar-post-g5/EncounterPendingData.rb"=>"64034746d6f455bfe08c6c15179bd6d84419a1c7a326fb7a58e2f3cea43a7f0c","Data/blue-galar-post-g5/EncounterBridge.rb"=>"30b11000d40e5340e9cecb8d5fb1ac6a32b745a78e87e31a82fd5e5212858f69","Data/blue-galar-post-g5/SelectedEncounterRuntime.rb"=>"198412271df83de277ff8b72017f3dd60eaa39b0275e38d5a97a5736e51d3f05","Data/blue-galar-post-g5/Integrated-ExtraData.rb"=>"8fa592f5e7618d8beed1723a1647e898303e4d533169b746cde0bc7d0ff6f5d0","Data/blue-galar-post-g5/BayBeachNativeOverlay.rb"=>"9af78884fe04f54ecb1df8bec641243f37af33f48e6cb9a43d653b9840bb5d7e","Data/blue-galar-post-g5/BayBeachData.rb"=>"12860d9106c46c1ea667bc255d30ef02e347593887a8310ecb17cf8f5331e9c8","Data/blue-galar-sixth-eighth-gym/G6-8-NATIVE-DATA.rb"=>"b34021ee5b09d766ef415808545d41431c898168ad4bd79b51c3e5e805be8559","Data/blue-galar-complete-encounters/MapIDGalarCompleteNativeAdapter-CANDIDATE.rb"=>"80b5f841d0df3a9807995026356d5b824f7bb046bcbb432d7c23d44e7c28bf82","Data/blue-galar-complete-geometry/Map7147.rxdata"=>"5c7e0c1ffe88ae73aeb01c5a5f99c491bb5604eccfd4355216ee424aaa10569f","Data/blue-galar-complete-geometry/Role7147.rxdata"=>"255c1cb4db57f4486d2b6c8c195db69b9361147a2087b9eb3163439dd323980a","Data/Scripts.rxdata"=>"7d0984d7b811adbe872ee022bad09c1d37a234077d5cb1388d6807bfd774b511"}.freeze
  SOURCE_IDS={"sword"=>"sword:hidden:028:fishing","shield"=>"shield:hidden:028:fishing"}.freeze
  EXPECTED=[[50,:MANTYKE,39,43],[34,:WAILMER,39,43],[10,:MANTINE,39,43],[5,:WAILORD,39,43],[1,:LAPRAS,39,43]].freeze
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def yes(v,m);raise "Galar Lapras spot #{m}" unless v;true;end
  def exact_scope?(type,method,ctx)
    [:OldRod,:GoodRod,:SuperRod].include?(type)&&(method.nil?||method==:fishing)&&ctx&&ctx[:region].to_s=="GALAR"&&ctx[:map]==7147&&ctx[:area]==92&&ctx[:weather].to_s=="any"
  end
  def allowed_face?(xy,d)
    off=D[d];off&&FACES.include?([xy,[xy[0]+off[0],xy[1]+off[1]]])
  end
  # Pure exact contrast. Source list kept immutable; native sampler uses sum99.
  # No proven Lapras face exists in this release; never add one from proximity.
  def filter(type,method,ctx,options,xy,d)
    return options unless exact_scope?(type,method,ctx)
    return [] unless xy==[ctx[:x],ctx[:y]]&&allowed_face?(xy,d)
    return options if options.empty?
    yes(options.size==2&&options.map{|e,_,_|e.to_s}.sort==%w[shield sword],"both exact source editions")
    options.map do |edition,tid,rows|
      yes(tid==SOURCE_IDS.fetch(edition.to_s)&&rows.sort_by{|r|r[0]}==EXPECTED.sort_by{|r|r[0]},"exact native Bay fishing source pool")
      filtered=rows.reject{|r|r[1]==:LAPRAS}.map(&:dup)
      yes(filtered.size==4&&filtered.sum{|r|r[0]}==99,"exclude only source slot1; proportional remaining weights")
      [edition,tid,filtered]
    end
  end
  def pin!
    PINS.each{|path,h|yes(MapIDGalarEncounterBridge.validate_file(path,h),"exact native scope pin #{path}")}
    p=MapIDGalarSelectedEncounterReleaseData::PROOFS.fetch("7147:92:fishing");m=MapIDGalarEncounterPendingData::MASKS.fetch("7147:92:fishing")
    yes(p["approved_after_native_qa"]==true&&p["approved_cells"].size==40&&m["mask_sha256"]=="eb5bf74e5a0a7cb8dcf2321b8bdc29f19487b29c8f3ad8566ec18606c4003edf"&&m["fishing_faces"].select{|a,b|p["approved_cells"].include?(a)}.sort==FACES.sort,"exact installed faces; no eligible source spot invented")
    yes(MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarCompleteEncounters.bound_count==350,"legacy source ownership untouched")
  end
  # Install only once after the pinned source owners are ready.
  def installed?; @installed==true; end
  def install!
    return true if installed?
    pin!
    yes(!MapIDGalarCompleteNativeAdapter.singleton_class.ancestors.include?(Scoped),"no duplicate filter")
    MapIDGalarCompleteNativeAdapter.singleton_class.prepend(Scoped)
    @installed=true
  end
  module Scoped
    def eligible(type,explicit_method=nil)
      original=super
      ctx=context(type)
      return original unless MapIDGalarLaprasBaySpotCandidate.exact_scope?(type,explicit_method,ctx)
      return [] unless $game_map&&$game_map.map_id==7147&&$game_player&&MapIDGalarSelectedEncounterRuntime.verify_live?($game_map)
      MapIDGalarLaprasBaySpotCandidate.filter(type,explicit_method,ctx,original,[$game_player.x,$game_player.y],$game_player.direction)
    end
  end
end
