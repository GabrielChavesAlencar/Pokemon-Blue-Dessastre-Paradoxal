# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasEastTwoCanopyP24QA
  MAP=8022
  SIZE=[71,51].freeze
  GROUPS=[[[[30,23],[31,23]],[[30,24]],[[29,23],[30,22],[31,22],[31,24],[32,23]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={113=>[23,48,"Paldea: 8022 > 8021"].freeze,114=>[39,7,"Paldea: 8022 > 8005"].freeze}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8022.rxdata"=>"1f6a13dde66b8fa7d004fb8b6248c097dfd55fadb3587a086d0308481b7a30c0","Data/blue-paldea-campaign-android/Role8022.rxdata"=>"59643935a2d6fdf5fc79b47fc34f2f47aef4aa7a016688fdc73202dea809cff5","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-integrated-qa/PaldeaOpenSurroundings8022QA.rb"=>"d0b4870d447b69da00841d21ee180045554cb2ee4ef781e35f4344574905975f","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864","Graphics/Pictures/PaldeaApproved8022/006.png"=>"7ba7a651087c70eabce0f8c9d5e5993c58cab190b2da8a0ead83550657cbb2b3","Graphics/Pictures/PaldeaApproved8022/007.png"=>"9928ee0e59f15c1c4a9adaeb5a894de4eed9315101bd5fc92c26751a744c6e68"}.freeze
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
    return false unless PaldeaIntegrated.zoom(MAP)==1 && defined?(PaldeaOpenSurroundings8022QA) && PaldeaOpenSurroundings8022QA.instance_variable_get(:@enabled)==true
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
    Paldea02.note("PALDEA_ATLAS_P24 map=8022 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P24_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasEastTwoCanopyP24QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasEastTwoCanopyP24QA::MAP
          PaldeaAtlasEastTwoCanopyP24QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p24_8022_qa,
      proc{|id,raw,role| PaldeaAtlasEastTwoCanopyP24QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P24_READY map=8022")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P24_DISABLED",e)
    false
  end
end
PaldeaAtlasEastTwoCanopyP24QA.bind!
