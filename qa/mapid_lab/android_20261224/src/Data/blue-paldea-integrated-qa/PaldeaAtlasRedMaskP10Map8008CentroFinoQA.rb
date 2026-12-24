# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8008.
module PaldeaAtlasRedMaskP10Map8008CentroFinoQA
  MAP=8008
  SIZE=[56,53].freeze
  OPEN=[[1,1,1],[1,10,12],[5,13,13],[21,52,52],[23,51,51],[28,10,10],[31,14,14],[36,5,5],[47,4,4]].freeze
  BLOCK=[].freeze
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
      if PaldeaAtlasRedMaskP10Map8008CentroFinoQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP10Map8008CentroFinoQA::MAP
          PaldeaAtlasRedMaskP10Map8008CentroFinoQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p10_8008_centrofinoqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP10Map8008CentroFinoQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P10_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P10_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP10Map8008CentroFinoQA.bind!
