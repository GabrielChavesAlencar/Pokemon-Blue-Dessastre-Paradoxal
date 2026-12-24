# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8036.
module PaldeaAtlasRedMaskP33Map8036BordaQA
  MAP=8036
  SIZE=[115,58].freeze
  OPEN=[[3,111,111],[7,106,106],[8,95,95],[8,104,105],[8,107,107],[10,108,108],[12,94,95]].freeze
  BLOCK=[].freeze
  EVENTS={1=>[38,32],2=>[39,30],3=>[42,30],4=>[41,31],5=>[37,30],6=>[101,13],7=>[100,21],8=>[51,46],9=>[40,33]}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8036.rxdata"=>"a92da523e578b3b77f3c082450b9afcfa85fa652ab8f015d603dc7a688652a30","Data/blue-paldea-campaign-android/Role8036.rxdata"=>"cd58a81e1935e77c2cd2e1ac9405807eba6e2824dab60faf83259cbf0702971d","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Graphics/Pictures/PaldeaApproved8036/000.png"=>"a7064ee524a8383ae4e4c5f592575361b4f03cf90dcb7214924e4de4523e2c74","Graphics/Pictures/PaldeaApproved8036/001.png"=>"6ea1dfbf59c6405cd04febad0f3832566f9870ed4354483fc687a21e17c52fb4","Graphics/Pictures/PaldeaApproved8036/002.png"=>"3eae58e2a3e2d49fb1f2ffb5ebde60c727f187b471225c0e849fd9e360ea1720","Graphics/Pictures/PaldeaApproved8036/003.png"=>"430fdd2b1cb5bb2823f72500c9368c9fa66235f5411efc69ffdd98ec22268221","Graphics/Pictures/PaldeaApproved8036/004.png"=>"77be66332e66ab672248620e363cec0c29b33debb431aa49e9420f44c592c084","Graphics/Pictures/PaldeaApproved8036/005.png"=>"aee18abb19e4a4ed30d0e1716336df8700bd2d055dc68f6fbf0d2c6ddf7fb313","Graphics/Pictures/PaldeaApproved8036/006.png"=>"5dc635b86bb4d4570a4cbee39c0945431cb2b361cd9b3c06395acea26d4298c5","Graphics/Pictures/PaldeaApproved8036/007.png"=>"ac68ed62e35cad8fb61a2d7474a2e96a92b3ec35d8e683cf534d7eb399cdde07","Graphics/Pictures/PaldeaApproved8036/008.png"=>"0450636698234e0650d58bcd233123ce50696f2a73bb87ee9d04d9dcac6a2089","Graphics/Pictures/PaldeaApproved8036/009.png"=>"7472adb8aceae9b1b0dac00a3be6a59f70badb386eb426a3b9122621f2a2c79f","Graphics/Pictures/PaldeaApproved8036/010.png"=>"1a2689b735525b75afdaa625ee51cd1378f8c64397fb67f5f6345c86f4514c70","Graphics/Pictures/PaldeaApproved8036/011.png"=>"b672c3d99c4d1df65b20d06aad850a5a1f912bb9776efc607d1895c4268f783b","Graphics/Pictures/PaldeaApproved8036/012.png"=>"39c2cb2db2946b4916a28b3248afb9398ce04b6aa2c59c4991b0c5804f63f7b1","Graphics/Pictures/PaldeaApproved8036/013.png"=>"5f3facae5683afef30f7f6fa4caf1951735ec0b52c58c6caf247b1e175308960","Graphics/Pictures/PaldeaApproved8036/014.png"=>"d69a733a3a1c6be774051962ca887ec5135c242d00bfac79336315b1d48fde1c","Graphics/Pictures/PaldeaApproved8036/015.png"=>"22c5f98e31b27a8911bdb059d8a0b6d4848a6a10f34ed909c4789b83548b9887","Graphics/Pictures/PaldeaApproved8036/016.png"=>"96e5cfb36cdf690b0237020390adfe4f474942f47ce42521de0526d1d3b962da","Graphics/Pictures/PaldeaApproved8036/017.png"=>"94f0b774ef8422b228ed63ed243dd3ba7fe07d77f9c9f14791ee75b1a14aa739","Graphics/Pictures/PaldeaApproved8036/018.png"=>"4d6d377e6a639e41c389c75f23e0dc5b76dd676f7348a0401ac93391f90801d0","Graphics/Pictures/PaldeaApproved8036/019.png"=>"b62783d6eaf70523cbb2fd0112f79ee5ff397cb5b33719d90e2a02b17e10d89c","Graphics/Pictures/PaldeaApproved8036/020.png"=>"cfdfb1421668300e3b6d32210176b2fa6fa6390b68d8a7fd07f18768ff50d4e9","Graphics/Pictures/PaldeaApproved8036/021.png"=>"96605a5ef3e12350c6e980117fa5a3d858bb337fd44aab8a4330394e9bd99586","Graphics/Pictures/PaldeaApproved8036/022.png"=>"e96d17ba88389c3afa76ba4979afc2a84b69be7655058fc8f75d377b8f58ca5e","Graphics/Pictures/PaldeaApproved8036/023.png"=>"934c33e75b3a2f14635ef1cccc493e2414f8a100d39767965ed8459fc30f4e08","Graphics/Pictures/PaldeaApproved8036/024.png"=>"064e99395d3a5221d9ebd504982e3269ab31ae9e6baff0c489528e0a00be3df5","Graphics/Pictures/PaldeaApproved8036/025.png"=>"9c3dddaba75494e7bda174413f5287af60f5fdf08eca59c5d76668d5b70c004b","Graphics/Pictures/PaldeaApproved8036/026.png"=>"e7ebc0b315fc0296a7026343948fd326ee9a748c285d5b8fbff503ebb9fe7f21","Graphics/Pictures/PaldeaApproved8036/027.png"=>"60bd7e0d6beddb34f3581591baaea9616141bcfe9a810fc3b5a1cc41255fbfdb","Data/blue-paldea-integrated-qa/PaldeaFreeWalkLagoGlaseadoP37QA.rb"=>"068db11352c27f51f9fb391d56b2ba012f321636ca9ef87a03580fc8b3ff9cf5","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P33 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P33_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP33Map8036BordaQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP33Map8036BordaQA::MAP
          PaldeaAtlasRedMaskP33Map8036BordaQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p33_8036_bordaqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP33Map8036BordaQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P33_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P33_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP33Map8036BordaQA.bind!
