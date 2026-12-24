# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8001.
module PaldeaAtlasRedMaskP03Map8001CentroQA
  MAP=8001
  SIZE=[50,38].freeze
  OPEN=[[20,41,41],[21,35,35],[21,41,41],[22,35,35],[23,35,35],[23,41,41],[24,35,36],[24,39,41]].freeze
  BLOCK=[[20,36,40],[21,36,40],[22,36,40],[23,36,40]].freeze
  EVENTS={1=>[40,37],2=>[37,24],3=>[38,24],4=>[24,0]}.freeze
  PINS={"Graphics/Pictures/PaldeaApproved8001/000.png"=>"fc1cac2025f52616f5872469d8f58cb08f302a19d143a49ae62e7282fd72ab49","Graphics/Pictures/PaldeaApproved8001/001.png"=>"e4174cee25b3476de4161d260d89d1457537a4bb380670b5c49e580af0a0eccc","Graphics/Pictures/PaldeaApproved8001/002.png"=>"85bf74e3a56dc8e5aeaab84de3f15f49c80387d586029aa14afa98559832f5e1","Graphics/Pictures/PaldeaApproved8001/003.png"=>"7a79f682e7dd9e104801f6d5957f596efeab86fccc0df24d63a164cef382382f","Graphics/Pictures/PaldeaApproved8001/004.png"=>"14ba7d35949bb99cd1fc21bd3352e8ab25524cc80543a1351b13838bf1e35499","Graphics/Pictures/PaldeaApproved8001/005.png"=>"239d8452ef2816e9afc8ca0aec4dd96f5c49ba56a6ff9a9f7c3ed0b73936adc4","Graphics/Pictures/PaldeaApproved8001/006.png"=>"e0c3a45bfde0aba38d97e93d32d8fbb2f49631b8b5928c8f79a09d7202cc2c03","Graphics/Pictures/PaldeaApproved8001/007.png"=>"0a8e3e29829684642ce6f6be56dd1869c40443321c66dd2c5705e2cf1fc51614","Graphics/Pictures/PaldeaApproved8001/008.png"=>"e7d7dec7e4637ddba9dca1310ebf8702c84f8cd1887e3473e7a374de42a7e4ea","Graphics/Pictures/PaldeaApproved8001/009.png"=>"d76a5ddc5299aac6edce8a7322317bad9cc1f0b594ae9040f543bb9b14450f6f","Graphics/Pictures/PaldeaApproved8001/010.png"=>"db95b96fffb7b5105b6f5c450bda7a0295cf472f4ac49ff89f55f8d8a72a7b0b","Graphics/Pictures/PaldeaApproved8001/011.png"=>"2020df9b03e532e5d8a06561faf9eb9daa5e6432a482c6949acce1fec7ea8da8","Data/blue-paldea-opening/Map8001.rxdata"=>"8fe17f6b782446e4a94c8e4faeb7c1d6bfd032f73ccc0ab6657b9c7c6ce740fe","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-opening/Raster.rb"=>"97476d38a3eec9616bcc77a9c3518d2eb948246ab8b659789bf0c130dc9d439a"}.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(MAP) &&
      PaldeaIntegrated.zoom(MAP)==1 && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,v| e=raw.events[i]; e && [e.x,e.y]==v}
    occupied={}
    raw.events.each_value{|e| occupied[[e.x,e.y]]=true}
    live.events.each_value{|e| occupied[[e.x,e.y]]=true} if live
    data=raw.data
    changes=[]
    [[OPEN,385],[BLOCK,384]].each do |rows,value|
      rows.each do |y,a,b|
        (a..b).each do |x|
          next if occupied[[x,y]]
          before=data[x,y,0]
          return false unless (before==384 || before==385) && data[x,y,1]==0 && data[x,y,2]==0
          changes << [x,y,before,value] unless before==value
        end
      end
    end
    changed=[]
    begin
      changes.each do |x,y,before,v|
        data[x,y,0]=v
        changed << [x,y,before]
      end
    rescue StandardError,ScriptError
      changed.reverse_each{|x,y,before| data[x,y,0]=before}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P03 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P03_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP03Map8001CentroQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP03Map8001CentroQA::MAP
          PaldeaAtlasRedMaskP03Map8001CentroQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,digest| PaldeaAndroidDisposableProfile.verify!(path,digest,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p03_8001_centroqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP03Map8001CentroQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P03_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P03_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP03Map8001CentroQA.bind!
