# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasAcademyFloorsP30QA
  MAP=8031
  SIZE=[108,46].freeze
  GROUPS=[[[[64,36],[64,37],[64,38],[64,39],[65,36],[65,37],[65,38],[65,39],[66,36],[66,37],[66,38],[66,39],[67,36],[67,37],[67,38],[67,39],[68,36],[68,37],[68,38],[68,39],[69,36],[69,37],[69,38],[69,39],[70,37],[70,38],[70,39],[71,37],[71,38],[71,39],[72,37],[72,38],[72,39],[73,37],[73,38],[73,39]],[[70,36],[71,36],[72,36],[73,36]],[[63,36],[63,37],[63,38],[63,39],[64,35],[64,40],[65,35],[65,40],[66,35],[66,40],[67,35],[67,40],[68,35],[68,40],[69,35],[69,40],[70,40],[71,40],[72,40],[73,40],[74,37],[74,38],[74,39]]],[[[81,37],[81,38],[81,39],[82,36],[82,37],[82,38],[82,39],[83,36],[83,37],[83,38],[83,39],[84,36],[84,37],[84,38],[84,39],[85,36],[85,37],[85,38],[85,39],[86,36],[86,37],[86,38],[86,39],[87,36],[87,37],[87,38],[87,39]],[[81,36]],[[80,37],[80,38],[80,39],[81,40],[82,35],[82,40],[83,35],[83,40],[84,35],[84,40],[85,35],[85,40],[86,35],[86,40],[87,35],[87,40],[88,36],[88,37],[88,38],[88,39]]],[[[49,33],[50,33],[51,33],[52,33],[53,33],[54,33],[55,33],[56,33]],[[49,34],[50,34],[51,34],[52,34],[53,34],[54,34],[55,34],[56,34]],[[48,33],[49,32],[50,32],[51,32],[52,32],[53,32],[54,32],[55,32],[56,32],[57,33]]],[[[29,14],[29,15],[29,16],[29,17],[30,14],[30,15],[30,16],[30,17],[31,14],[31,15],[31,16],[31,17],[32,14],[32,15],[32,16],[32,17]],[[28,14],[28,15],[28,16],[28,17]],[[29,13],[29,18],[30,13],[30,18],[31,13],[31,18],[32,13],[32,18],[33,14],[33,15],[33,16],[33,17]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[20,20,"Paldea: return to the Academy stairway [QA]"].freeze,2=>[20,12,"Paldea: Nemona welcomes you to the Academy [QA]"].freeze,5=>[77,41,"Paldea: Academy return from staff [QA]"].freeze,6=>[73,33,"Paldea: Nemona and La Primera in the staff room [QA]"].freeze,11=>[47,39,"Paldea: Academy return from dorm [QA]"].freeze,12=>[45,32,"Paldea: first night in the Academy dorm [QA]"].freeze,13=>[21,9,"Paldea: Academy travel terminal [QA]"].freeze}.freeze
  PINS={"Data/blue-paldea-opening/Map8031.rxdata"=>"015ad02b07dd034a96ba55af0dcabad6bfe8119352c1626fc1cdd7e7326a3c2c","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Graphics/Pictures/PaldeaApproved8031/001.png"=>"d306fc24528e2c4d16dfc20759ae85c0c0810413f9c7e78d90e6a718224d89ce","Graphics/Pictures/PaldeaApproved8031/002.png"=>"2d8e6a1e28e8faf4657199f6f944407641e6fd4a711633be88b738121548aa1c","Graphics/Pictures/PaldeaApproved8031/008.png"=>"8575cba4f2203322ca6e4135588d4fe1bdf611ea4e58fd1fdf9924ef317dae3f","Graphics/Pictures/PaldeaApproved8031/009.png"=>"0dbc6164b2800855fbf4505489f07385c33957d76a1b1160abcbcafc521c5003","Graphics/Pictures/PaldeaApproved8031/017.png"=>"768bebfb70333a93c12a6e5001bb27357cb81080b982a771784be452d4180126","Graphics/Pictures/PaldeaApproved8031/018.png"=>"2a1b16dabb7b7227a3c728b390f34fee377549947554d9bcdbac13690912cfc2","Graphics/Pictures/PaldeaApproved8031/019.png"=>"b6acdbc3e2e2296766c4ad9625e77533641a2386909a1e907cdd5e6ec0346be7"}.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,sig| e=raw.events[i]; e && [e.x,e.y,e.name]==sig}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    data=raw.data
    tile=proc{|x,y| [data[x,y,0],data[x,y,1],data[x,y,2]]}
    planned=[]
    GROUPS.each do |cells,anchors,rim|
      next unless anchors.all?{|x,y| tile.call(x,y)==OPEN} &&
        rim.all?{|x,y| tile.call(x,y)==CLOSED}
      next if occupied.any?{|e| cells.any?{|x,y| (e.x-x).abs+(e.y-y).abs<=2}}
      now=cells.map{|x,y| tile.call(x,y)}
      next if now.all?{|v| v==OPEN}
      next unless now.all?{|v| v==CLOSED}
      planned.concat(cells)
    end
    written=[]
    begin
      planned.each do |x,y|
        data[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError,ScriptError
      written.reverse_each{|x,y| data[x,y,0]=384}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_P30 map=8031 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P30_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasAcademyFloorsP30QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasAcademyFloorsP30QA::MAP
          PaldeaAtlasAcademyFloorsP30QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|f,h| PaldeaAndroidDisposableProfile.verify!(f,h,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p30_8031_qa,
      proc{|id,raw,role| PaldeaAtlasAcademyFloorsP30QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P30_READY map=8031")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P30_DISABLED",e)
    false
  end
end
PaldeaAtlasAcademyFloorsP30QA.bind!
