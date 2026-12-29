# Inactive candidate: source-backed representative mainland shore, not copied retail coordinate.
module MapIDGalarEastLakeShoreRodCandidate
 extend self
 PINS={"Data/blue-galar-post-g5/MapIDGalarEastLakePureWater.rb"=>"c2fb598db23bc580f5d74be290128a32cbd2d32f6782c61215fb6abb69ec2868","Data/blue-galar-post-g5/EastLakePureWaterBoot.rb"=>"09c1057da833874ccb9783c3d24742963c5e57dc469f214928d0f9c21df973ca","Data/blue-galar-post-g5/SelectedEncounterRuntime.rb"=>"198412271df83de277ff8b72017f3dd60eaa39b0275e38d5a97a5736e51d3f05","Data/blue-galar-post-g5/EncounterBridge.rb"=>"30b11000d40e5340e9cecb8d5fb1ac6a32b745a78e87e31a82fd5e5212858f69","Data/blue-galar-complete-encounters/MapIDGalarCompleteNativeAdapter-CANDIDATE.rb"=>"80b5f841d0df3a9807995026356d5b824f7bb046bcbb432d7c23d44e7c28bf82","Data/blue-galar-first-gym/Map7042.rxdata"=>"61bfc4fd62e91aa18ae09eea5310f82f55528ac076f55d7b2395a1c8c0bba3c3","Data/blue-galar-first-gym/Role7042.rxdata"=>"b75ba5698d78067bbca2990564f5486ab42eb6bb43ee448e8cdfd2694818c2d4","Data/Scripts.rxdata"=>"7d0984d7b811adbe872ee022bad09c1d37a234077d5cb1388d6807bfd774b511"}.freeze
 MID=7042;AREA=128;ENTRY=[13,57].freeze;WET=[13,56].freeze;RODS=[:OldRod,:GoodRod,:SuperRod].freeze
 TABLES={sword:"sword:hidden:005:fishing",shield:"shield:hidden:005:fishing"}.freeze
 ROWS=[[50,:MAGIKARP,8,12],[25,:GOLDEEN,8,12],[20,:SHELLDER,8,12],[5,:WISHIWASHI,8,12]].map(&:freeze).freeze
 def ready?;@ready==true;end
 def managed?(type)
  ready?&&RODS.include?(type)&&$game_map&&$game_map.map_id==MID&&MapIDGalarEncounterBridge.region?
 end
 def context(type)
  return nil unless managed?(type)&&$game_player&&$PokemonGlobal&&($PokemonGlobal.encounter_version||0)==0
  return nil unless MapIDGalarCompleteNativeAdapter.party_ready?&&$PokemonGlobal.surfing!=true
  return nil unless [$game_player.x,$game_player.y]==ENTRY&&$game_player.direction==8
  return nil unless MapIDGalarEastLakePureWater.safe_entry?($game_map,ENTRY)&&MapIDGalarEastLakePureWater.candidate?($game_map,WET)
  return nil unless MapIDGalarSelectedEncounterRuntime.dry?($game_map,ENTRY)&&MapIDGalarSelectedEncounterRuntime.fishable?($game_map,WET)&&MapIDGalarSelectedEncounterRuntime.event_free?($game_map,WET)
  {map:MID,area:AREA,x:ENTRY[0],y:ENTRY[1],region:"GALAR",weather: :any,width:$game_map.width,height:$game_map.height,gate_ok:true,gate_receipts:{}}
 end
 def options(type,method=nil)
  return [] unless (method.nil?||method==:fishing)&&context(type)
  TABLES.map{|edition,id|[edition,id,ROWS.map(&:dup)]}
 end
 def install!
  return true if ready?
  raise "prior East Lake/350 source ownership" unless MapIDGalarEastLakePureWaterBoot.ready?&&MapIDGalarEastLakePureWater.ready?&&MapIDGalarEastLakePureWater::CELLS.size==763&&MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarCompleteEncounters.bound_count==350
  raise "exact EastLake rod source pins" unless PINS.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}
  raise "already scoped rod adapter" if MapIDGalarCompleteNativeAdapter.singleton_class.ancestors.include?(NativeScope)
  MapIDGalarCompleteNativeAdapter.singleton_class.prepend(NativeScope);@ready=true
 end
 module NativeScope
  def owned?(type);MapIDGalarEastLakeShoreRodCandidate.managed?(type) ? true : super;end
  def context(type);MapIDGalarEastLakeShoreRodCandidate.managed?(type) ? MapIDGalarEastLakeShoreRodCandidate.context(type) : super;end
  def eligible(type,method=nil);MapIDGalarEastLakeShoreRodCandidate.managed?(type) ? MapIDGalarEastLakeShoreRodCandidate.options(type,method) : super;end
  def chance(type,map);MapIDGalarEastLakeShoreRodCandidate.managed?(type) ? 0 : super;end
 end
end
