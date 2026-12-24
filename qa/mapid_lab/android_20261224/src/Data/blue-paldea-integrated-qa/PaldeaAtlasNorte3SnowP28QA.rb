# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasNorte3SnowP28QA
  MAP=8026
  SIZE=[48,43].freeze
  GROUPS=[[[[25,34],[25,35]],[[25,36],[26,34],[26,35]],[[24,34],[24,35],[25,33]]],[[[27,34],[28,34],[28,35],[29,34]],[[26,34],[27,35]],[[27,33],[28,33],[28,36],[29,33],[29,35],[30,34]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[27,12,"Paldea: Starfall ruchbah guard [QA]"].freeze,2=>[25,11,"Paldea: Starfall ruchbah camp_door [QA]"].freeze,139=>[26,39,"Paldea: 8026 > 8040"].freeze}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8026.rxdata"=>"ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117","Data/blue-paldea-campaign-android/Role8026.rxdata"=>"7cf3871344d332caa7a1fb778aa2867e7091de521e813db00e7f1c7c16d982e4","Graphics/Pictures/PaldeaApproved8026/007.png"=>"dd1f9a103f44b342c89ace05c707d38ebf22708f91e900b02df99a9dfb910f39","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-integrated-qa/PaldeaFreeWalkRuchbah8026QA.rb"=>"02c4399b00d6e2834a91109a504a50b444a9e5355c8f5be9ecc233b50ad9ad97","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864"}.freeze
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
    return false unless PaldeaIntegrated.zoom(MAP)==1 && (defined?(PaldeaFreeWalkRuchbah8026QA) && PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@verified).is_a?(Hash) && PaldeaFreeWalkRuchbah8026QA.instance_variable_get(:@verified)[MAP]==true)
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
    Paldea02.note("PALDEA_ATLAS_P28 map=8026 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P28_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasNorte3SnowP28QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasNorte3SnowP28QA::MAP
          PaldeaAtlasNorte3SnowP28QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p28_8026_qa,
      proc{|id,raw,role| PaldeaAtlasNorte3SnowP28QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P28_READY map=8026")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P28_DISABLED",e)
    false
  end
end
PaldeaAtlasNorte3SnowP28QA.bind!
