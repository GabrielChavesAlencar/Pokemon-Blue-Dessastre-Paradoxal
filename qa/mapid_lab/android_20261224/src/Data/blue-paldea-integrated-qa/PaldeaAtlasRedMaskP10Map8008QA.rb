# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8008.
module PaldeaAtlasRedMaskP10Map8008QA
  MAP=8008
  SIZE=[56,53].freeze
  OPEN=[[0,16,17],[1,2,9],[1,13,17],[2,0,13],[2,15,17],[3,0,12],[3,16,17],[4,0,6],[4,8,12],[4,16,16],[5,0,5],[5,9,12],[5,15,16],[6,0,5],[6,9,16],[7,0,15],[8,0,0],[8,6,15],[9,0,0],[9,7,15],[10,1,3],[10,7,15],[11,0,14],[12,0,16],[13,0,8],[13,13,16],[13,18,19],[14,0,7],[14,13,16],[14,20,22],[15,0,7],[15,13,16],[15,20,24],[16,0,8],[16,11,16],[16,18,26],[17,0,25],[18,0,22],[19,0,22],[19,42,45],[20,0,15],[20,18,18],[20,21,21],[20,28,28],[20,44,45],[21,3,10],[21,12,12],[21,14,19],[21,21,22],[21,24,24],[21,33,33],[21,47,51],[21,53,53],[22,0,22],[22,24,24],[22,28,37],[22,42,51],[22,54,55],[23,0,28],[23,30,39],[23,41,50],[23,54,55],[24,0,40],[24,46,50],[24,54,55],[25,0,9],[25,11,29],[25,35,36],[25,46,55],[26,0,8],[26,12,28],[26,35,36],[26,43,55],[27,0,8],[27,12,12],[27,14,26],[27,35,36],[27,43,53],[28,0,9],[28,11,11],[28,15,26],[28,35,36],[28,42,55],[29,0,11],[29,15,26],[29,34,36],[29,42,55],[30,0,10],[30,14,15],[30,18,26],[30,32,32],[30,38,39],[30,42,55],[31,0,10],[31,15,15],[31,19,22],[31,26,30],[31,35,35],[31,38,55],[32,0,14],[32,20,22],[32,26,32],[32,38,55],[33,0,14],[33,21,22],[33,25,32],[33,38,55],[34,0,15],[34,21,21],[34,24,33],[34,37,45],[34,51,55],[35,0,15],[35,20,21],[35,24,44],[35,52,55],[36,0,0],[36,2,4],[36,6,15],[36,20,21],[36,24,26],[36,32,43],[36,54,55],[37,0,0],[37,7,24],[37,33,40],[37,55,55],[38,0,0],[38,7,23],[38,34,38],[39,0,14],[39,18,21],[39,34,37],[40,0,14],[40,18,20],[40,35,38],[41,0,14],[41,17,19],[41,36,38],[42,0,18],[42,37,40],[43,0,17],[43,37,41],[44,0,15],[44,38,43],[45,0,12],[45,39,44],[46,0,9],[46,40,45],[47,0,1],[47,3,3],[47,5,5],[47,42,45],[48,0,0]].freeze
  BLOCK=[[0,0,15],[0,18,55],[1,18,55],[2,14,14],[2,18,55],[3,13,15],[3,18,55],[4,7,7],[4,13,15],[4,17,55],[5,6,8],[5,14,14],[5,17,55],[6,6,8],[6,17,55],[7,17,55],[8,1,5],[8,16,55],[9,1,6],[9,16,55],[10,4,6],[10,17,55],[11,15,55],[12,17,55],[13,9,12],[13,17,17],[13,20,55],[14,8,12],[14,17,19],[14,23,55],[15,8,12],[15,17,19],[15,25,55],[16,9,10],[16,17,17],[16,27,55],[17,30,55],[18,31,55],[19,32,41],[19,46,55],[20,23,23],[20,33,40],[20,46,49],[20,52,55],[21,31,31],[21,34,42],[21,46,46],[21,54,55],[22,52,53],[23,52,53],[24,51,53],[25,10,10],[25,30,34],[26,9,11],[26,29,34],[27,9,11],[27,13,13],[27,27,34],[28,12,14],[28,27,34],[29,12,14],[29,27,33],[30,11,13],[30,16,17],[30,27,31],[30,33,33],[31,11,13],[31,16,18],[31,23,25],[31,31,31],[31,33,33],[32,15,19],[32,23,25],[33,15,20],[33,23,24],[34,16,20],[34,22,23],[34,46,50],[35,16,19],[35,22,23],[35,45,51],[36,1,1],[36,16,19],[36,22,23],[36,27,31],[36,44,53],[37,1,6],[37,25,32],[37,41,54],[38,1,6],[38,24,33],[38,39,55],[39,15,17],[39,22,33],[39,38,55],[40,15,17],[40,21,34],[40,39,55],[41,15,16],[41,20,35],[41,39,55],[42,19,36],[42,41,55],[43,18,36],[43,42,55],[44,16,37],[44,44,55],[45,13,38],[45,45,55],[46,10,39],[46,46,55],[47,2,2],[47,6,41],[47,46,55],[48,1,55],[49,0,55],[50,0,55],[51,0,55],[52,0,55]].freeze
  EVENTS={}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8008.rxdata"=>"51c7f7ccda470a39f7e3f557f2df84dffeb9ae1a5010713ac3c4fab3f6b8bc00","Data/blue-paldea-integrated-qa/PaldeaFreeWalkZapapico8008QA.rb"=>"97564b2d0c9a630eda7f2a0276bc747a5369531f2dff5c3a915cf05cba2b6a86","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8008.rxdata"=>"72ee77d28181aa81acf790b47ca8e4d39960d32e9e0c3e358d4b9bfbbbfcb698","Graphics/Pictures/PaldeaApproved8008/000.png"=>"ab7be457e8db1da0a96268def87db82d961eaa040802cd3418b15c12dd31d2a0","Graphics/Pictures/PaldeaApproved8008/001.png"=>"fd03ed5608918de9ec98419cd8fb5bfa04193e9b39e13ea08405caf5b83221dd","Graphics/Pictures/PaldeaApproved8008/002.png"=>"ba33b03b0364ffba436872b2736dd510395852736ac46da31c4c6d093f394b21","Graphics/Pictures/PaldeaApproved8008/003.png"=>"1dc535a77f453d881a3f56bcd62c311e48fb50cab48410582af3479c7b646da3","Graphics/Pictures/PaldeaApproved8008/004.png"=>"ee9a9f42d1021ae81c96dd7f8c0dc1731e8caa4ef374a2416e5700dc89173dfd","Graphics/Pictures/PaldeaApproved8008/005.png"=>"6805c9d3a4427f9c62f41f0679e0d1f5b288577593f83bc9090398279f888b7c","Graphics/Pictures/PaldeaApproved8008/006.png"=>"d4fc39ffbf0b063efbe1b4a1bd3e74b144b33eca56e3e705a839088c70a3e07d","Graphics/Pictures/PaldeaApproved8008/007.png"=>"fe46849407b0fbd96883713e752b78e1e9086c3ed6da222f35bc418153518633","Graphics/Pictures/PaldeaApproved8008/008.png"=>"a497efc21acdb5461963b4502791e211a42486a3473ed1f9614df0835deb88c0","Graphics/Pictures/PaldeaApproved8008/009.png"=>"8c620842f75c181e58fe98acd9418b70eeb24e9cb3effb9800d8a154ea0f246b","Graphics/Pictures/PaldeaApproved8008/010.png"=>"262343101b7aa4ec51e7eb0a278f8462a3d8198d8381eb96ab5ec03008559f23","Graphics/Pictures/PaldeaApproved8008/011.png"=>"46e1629e98586c71250f16a2fcf2e653efdae4db45383876be89517468580aba","Graphics/Pictures/PaldeaApproved8008/012.png"=>"b6eb7617737aa3cb1793852f959afbcbffff8b96d8cd44d284b4d52b0fd11383","Graphics/Pictures/PaldeaApproved8008/013.png"=>"35ef6c0ab6aae65dc838ba777f259ccdd5e71c61af235ea5da828914ea46ac06","Graphics/Pictures/PaldeaApproved8008/014.png"=>"f7f89358657c5d4b823a7ce34b80d2ceba3df7092b9761d72d80e846a76cfc80","Graphics/Pictures/PaldeaApproved8008/015.png"=>"05c833f9558e06d316a9beb09c8c8a1c66c59841bf8193bed4bce9e3775bf751"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P10 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P10_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP10Map8008QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP10Map8008QA::MAP
          PaldeaAtlasRedMaskP10Map8008QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p10_8008_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP10Map8008QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P10_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P10_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP10Map8008QA.bind!
