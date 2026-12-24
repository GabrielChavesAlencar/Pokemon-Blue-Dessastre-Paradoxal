# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8001.
module PaldeaAtlasRedMaskP03Map8001QA
  MAP=8001
  SIZE=[50,38].freeze
  OPEN=[[1,1,9],[1,12,48],[2,1,9],[2,13,15],[2,17,30],[2,32,33],[2,36,48],[3,3,4],[3,7,9],[3,13,14],[3,17,17],[3,20,20],[3,22,29],[3,33,33],[3,35,37],[3,40,48],[4,4,4],[4,7,9],[4,13,14],[4,23,29],[4,33,33],[4,35,37],[4,42,43],[4,46,48],[5,7,14],[5,23,29],[5,33,37],[5,41,43],[5,46,48],[6,5,12],[6,15,17],[6,23,24],[6,31,39],[6,41,42],[6,46,48],[7,1,1],[7,4,13],[7,15,17],[7,20,24],[7,31,42],[7,47,48],[8,1,13],[8,15,17],[8,20,24],[8,31,31],[8,34,34],[8,37,42],[8,47,48],[9,1,2],[9,5,12],[9,20,24],[9,27,27],[9,31,31],[9,34,34],[9,37,42],[9,46,48],[10,1,2],[10,5,11],[10,20,25],[10,27,31],[10,34,34],[10,36,41],[10,45,48],[11,1,3],[11,5,11],[11,21,25],[11,27,31],[11,34,34],[11,36,41],[11,45,48],[12,1,11],[12,22,40],[12,46,48],[13,1,11],[13,21,25],[13,30,35],[13,38,40],[13,46,48],[14,1,3],[14,6,11],[14,21,24],[14,30,36],[14,38,40],[14,46,48],[15,1,3],[15,6,9],[15,22,24],[15,30,35],[15,41,42],[15,46,48],[16,1,2],[16,6,9],[16,22,24],[16,30,35],[16,41,43],[16,48,48],[17,1,1],[17,6,9],[17,14,14],[17,22,25],[17,30,36],[17,41,43],[18,1,1],[18,6,9],[18,14,16],[18,22,37],[18,41,44],[19,0,10],[19,13,41],[19,44,44],[20,0,22],[20,25,35],[20,42,42],[20,44,48],[21,0,21],[21,26,34],[21,43,45],[22,1,21],[22,26,34],[22,41,46],[22,48,48],[23,1,22],[23,25,27],[23,31,34],[23,42,46],[23,48,48],[24,1,1],[24,4,19],[24,22,26],[24,32,34],[24,42,48],[25,1,2],[25,6,18],[25,22,26],[25,32,48],[26,1,2],[26,6,18],[26,22,41],[26,44,48],[27,1,2],[27,6,19],[27,23,30],[27,32,34],[27,36,41],[27,44,44],[27,47,48],[28,1,2],[28,6,8],[28,11,13],[28,16,19],[28,23,29],[28,33,33],[28,37,41],[28,44,44],[28,46,48],[29,1,5],[29,12,13],[29,16,19],[29,23,28],[29,33,33],[29,37,44],[29,46,48],[30,1,5],[30,12,14],[30,16,28],[30,33,33],[30,37,44],[30,48,48],[31,1,5],[31,7,7],[31,12,13],[31,18,19],[31,22,29],[31,32,34],[31,38,45],[31,48,48],[32,1,10],[32,13,13],[32,19,19],[32,22,26],[32,29,29],[32,31,34],[32,38,45],[32,47,48],[33,1,10],[33,19,19],[33,22,22],[33,25,26],[33,29,33],[33,38,48],[34,1,9],[34,14,15],[34,19,22],[34,25,26],[34,29,33],[34,38,48],[35,1,9],[35,14,33],[35,37,48],[36,1,33],[36,37,48],[37,39,39]].freeze
  BLOCK=[[0,0,23],[0,25,49],[1,0,0],[1,10,11],[1,49,49],[2,0,0],[2,10,12],[2,16,16],[2,31,31],[2,34,35],[2,49,49],[3,0,2],[3,5,6],[3,10,12],[3,15,16],[3,18,19],[3,21,21],[3,30,32],[3,34,34],[3,38,39],[3,49,49],[4,0,3],[4,5,6],[4,10,12],[4,15,22],[4,30,32],[4,34,34],[4,38,41],[4,44,45],[4,49,49],[5,0,6],[5,15,22],[5,30,32],[5,38,40],[5,44,45],[5,49,49],[6,0,4],[6,13,14],[6,18,22],[6,25,30],[6,40,40],[6,43,45],[6,49,49],[7,0,0],[7,2,3],[7,14,14],[7,18,19],[7,25,30],[7,43,46],[7,49,49],[8,0,0],[8,14,14],[8,18,19],[8,25,30],[8,32,33],[8,35,36],[8,43,46],[8,49,49],[9,0,0],[9,3,4],[9,13,19],[9,25,26],[9,28,30],[9,32,33],[9,35,36],[9,43,45],[9,49,49],[10,0,0],[10,3,4],[10,12,19],[10,26,26],[10,32,33],[10,35,35],[10,42,44],[10,49,49],[11,0,0],[11,4,4],[11,12,20],[11,26,26],[11,32,33],[11,35,35],[11,42,44],[11,49,49],[12,0,0],[12,12,21],[12,41,45],[12,49,49],[13,0,0],[13,12,20],[13,26,29],[13,36,37],[13,41,45],[13,49,49],[14,0,0],[14,4,5],[14,12,20],[14,25,29],[14,37,37],[14,41,45],[14,49,49],[15,0,0],[15,4,5],[15,10,21],[15,25,29],[15,36,40],[15,43,45],[15,49,49],[16,0,0],[16,3,5],[16,10,21],[16,25,29],[16,36,40],[16,44,47],[16,49,49],[17,0,0],[17,2,5],[17,10,13],[17,15,21],[17,26,29],[17,37,40],[17,44,49],[18,0,0],[18,2,5],[18,10,13],[18,17,21],[18,38,40],[18,45,49],[19,11,12],[19,42,43],[19,45,49],[20,23,24],[20,43,43],[20,49,49],[21,22,25],[21,42,42],[21,46,49],[22,0,0],[22,22,25],[22,47,47],[22,49,49],[23,0,0],[23,23,24],[23,28,30],[23,47,47],[23,49,49],[24,0,0],[24,2,3],[24,20,21],[24,27,31],[24,49,49],[25,0,0],[25,3,5],[25,19,21],[25,27,31],[25,49,49],[26,0,0],[26,3,5],[26,19,21],[26,42,43],[26,49,49],[27,0,0],[27,3,5],[27,20,22],[27,31,31],[27,35,35],[27,42,43],[27,45,46],[27,49,49],[28,0,0],[28,3,5],[28,9,10],[28,14,15],[28,20,22],[28,30,32],[28,34,36],[28,42,43],[28,45,45],[28,49,49],[29,0,0],[29,6,11],[29,14,15],[29,20,22],[29,29,32],[29,34,36],[29,45,45],[29,49,49],[30,0,0],[30,6,11],[30,15,15],[30,29,32],[30,34,36],[30,45,47],[30,49,49],[31,0,0],[31,6,6],[31,8,11],[31,14,17],[31,20,21],[31,30,31],[31,35,37],[31,46,47],[31,49,49],[32,0,0],[32,11,12],[32,14,18],[32,20,21],[32,27,28],[32,30,30],[32,35,37],[32,46,46],[32,49,49],[33,0,0],[33,11,18],[33,20,21],[33,23,24],[33,27,28],[33,34,37],[33,49,49],[34,0,0],[34,10,13],[34,16,18],[34,23,24],[34,27,28],[34,34,37],[34,49,49],[35,0,0],[35,10,13],[35,34,36],[35,49,49],[36,0,0],[36,34,36],[36,49,49],[37,0,38],[37,41,49]].freeze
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
      if PaldeaAtlasRedMaskP03Map8001QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP03Map8001QA::MAP
          PaldeaAtlasRedMaskP03Map8001QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p03_8001_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP03Map8001QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P03_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P03_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP03Map8001QA.bind!
