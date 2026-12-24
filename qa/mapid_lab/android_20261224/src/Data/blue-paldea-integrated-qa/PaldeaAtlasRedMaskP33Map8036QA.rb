# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8036.
module PaldeaAtlasRedMaskP33Map8036QA
  MAP=8036
  SIZE=[115,58].freeze
  OPEN=[[1,11,12],[1,14,51],[1,53,80],[1,97,104],[2,11,11],[2,15,18],[2,20,51],[2,54,55],[2,57,60],[2,64,80],[2,95,108],[3,11,11],[3,15,17],[3,21,51],[3,58,60],[3,65,66],[3,69,80],[3,94,110],[4,11,12],[4,14,15],[4,21,51],[4,59,61],[4,69,69],[4,72,80],[4,93,112],[5,11,14],[5,20,52],[5,55,55],[5,59,59],[5,69,69],[5,72,80],[5,92,112],[6,11,14],[6,21,56],[6,69,69],[6,72,80],[6,91,99],[6,101,113],[7,12,13],[7,21,51],[7,54,55],[7,74,80],[7,90,92],[7,95,102],[7,105,105],[7,107,113],[8,21,51],[8,54,55],[8,74,80],[8,90,94],[8,100,103],[8,108,113],[9,20,51],[9,54,55],[9,69,71],[9,74,80],[9,90,108],[9,110,112],[10,11,11],[10,13,13],[10,15,15],[10,19,51],[10,69,80],[10,90,107],[10,109,112],[11,11,29],[11,42,51],[11,69,69],[11,71,80],[11,91,111],[12,11,26],[12,45,51],[12,74,80],[12,91,93],[12,96,111],[13,17,28],[13,33,41],[13,51,51],[13,75,80],[13,92,100],[13,102,110],[14,19,29],[14,38,44],[14,58,59],[14,70,71],[14,75,80],[14,92,109],[15,21,26],[15,40,48],[15,53,59],[15,70,72],[15,74,80],[15,94,108],[16,23,24],[16,42,60],[16,62,65],[16,70,78],[16,80,80],[16,94,107],[17,48,67],[17,72,72],[17,77,80],[17,95,106],[18,52,69],[18,75,80],[18,96,106],[19,53,70],[19,73,80],[19,96,105],[20,54,80],[20,97,105],[21,55,57],[21,65,80],[21,97,99],[21,101,105],[22,68,80],[23,69,80],[24,70,80],[25,71,80],[26,71,80],[27,72,80],[28,72,80],[29,32,33],[29,42,43],[29,72,80],[30,32,35],[30,38,38],[30,40,41],[30,43,43],[30,72,80],[31,33,40],[31,42,42],[31,72,80],[32,35,37],[32,39,40],[32,72,80],[33,71,80],[34,71,80],[35,9,9],[35,71,80],[36,9,9],[36,72,80],[37,7,9],[37,77,80],[38,6,9],[39,4,10],[40,3,10],[41,1,7],[41,10,11],[41,45,46],[42,1,7],[42,10,12],[42,42,49],[43,1,7],[43,10,15],[43,21,22],[43,39,45],[43,48,48],[44,1,7],[44,10,23],[44,37,45],[44,72,72],[45,1,7],[45,10,27],[45,35,44],[45,72,75],[46,1,43],[46,54,55],[46,69,69],[46,72,79],[47,1,41],[47,51,55],[47,69,80],[48,1,37],[48,44,56],[48,67,80],[49,1,33],[49,42,60],[49,68,68],[49,70,70],[49,72,80],[50,1,27],[50,41,45],[50,47,59],[50,65,65],[50,73,80],[51,1,20],[51,24,27],[51,38,56],[51,65,67],[51,73,73],[51,76,80],[52,1,18],[52,24,27],[52,35,58],[52,66,66],[52,70,70],[52,73,73],[52,77,80],[53,1,16],[53,24,27],[53,31,59],[53,66,67],[53,70,73],[53,76,80],[54,1,16],[54,22,58],[54,65,80],[55,1,16],[55,21,29],[55,31,59],[55,61,80],[56,1,16],[56,21,80]].freeze
  BLOCK=[[0,0,80],[0,87,114],[1,0,10],[1,13,13],[1,52,52],[1,87,96],[1,105,114],[2,0,10],[2,12,14],[2,19,19],[2,52,53],[2,56,56],[2,61,63],[2,87,94],[2,109,114],[3,0,10],[3,12,14],[3,18,20],[3,52,57],[3,61,64],[3,67,68],[3,87,93],[3,112,114],[4,0,10],[4,13,13],[4,16,20],[4,52,58],[4,62,68],[4,70,71],[4,87,92],[4,113,114],[5,0,10],[5,15,19],[5,53,54],[5,56,58],[5,60,68],[5,70,71],[5,87,91],[5,113,114],[6,0,10],[6,15,20],[6,57,68],[6,70,71],[6,87,90],[6,114,114],[7,0,11],[7,14,20],[7,52,53],[7,56,73],[7,87,89],[7,114,114],[8,0,20],[8,52,53],[8,56,73],[8,87,89],[8,114,114],[9,0,19],[9,52,53],[9,56,68],[9,72,73],[9,87,89],[9,113,114],[10,0,10],[10,12,12],[10,14,14],[10,16,18],[10,52,68],[10,87,89],[10,113,114],[11,0,10],[11,30,41],[11,52,68],[11,70,70],[11,87,90],[11,112,114],[12,0,10],[12,27,44],[12,52,73],[12,87,90],[12,112,114],[13,0,16],[13,29,32],[13,42,50],[13,52,74],[13,87,90],[13,111,114],[14,0,18],[14,30,37],[14,45,57],[14,60,69],[14,72,74],[14,87,91],[14,110,114],[15,0,20],[15,27,39],[15,49,52],[15,60,69],[15,73,73],[15,87,93],[15,109,114],[16,0,22],[16,25,41],[16,61,61],[16,66,69],[16,79,79],[16,87,93],[16,108,114],[17,0,47],[17,68,71],[17,73,76],[17,87,94],[17,107,114],[18,0,51],[18,70,74],[18,87,95],[18,107,114],[19,0,52],[19,71,72],[19,87,95],[19,106,114],[20,0,53],[20,87,96],[20,106,114],[21,0,54],[21,58,64],[21,87,96],[21,106,114],[22,0,67],[23,0,68],[24,0,69],[25,0,70],[26,0,70],[27,0,71],[28,0,71],[29,0,31],[29,34,41],[29,44,44],[29,51,56],[29,61,71],[30,0,31],[30,36,36],[30,50,56],[30,61,71],[31,0,30],[31,32,32],[31,43,43],[31,50,56],[31,61,71],[32,0,30],[32,33,34],[32,41,42],[32,51,55],[32,61,71],[33,0,30],[33,36,39],[33,61,70],[34,0,30],[34,61,70],[35,0,8],[35,10,30],[35,61,70],[36,0,8],[36,10,30],[36,61,71],[37,0,6],[37,10,30],[37,61,76],[38,0,5],[38,10,30],[38,61,80],[39,0,3],[39,11,30],[39,61,80],[40,0,2],[40,11,30],[40,61,80],[41,0,0],[41,8,9],[41,12,30],[41,43,44],[41,47,48],[41,61,80],[42,0,0],[42,8,9],[42,13,30],[42,40,41],[42,50,50],[42,60,80],[43,0,0],[43,8,9],[43,16,20],[43,23,30],[43,38,38],[43,46,47],[43,58,80],[44,0,0],[44,8,9],[44,24,30],[44,36,36],[44,46,47],[44,56,71],[44,73,80],[45,0,0],[45,8,9],[45,28,32],[45,34,34],[45,45,47],[45,54,71],[45,76,80],[46,0,0],[46,44,47],[46,52,53],[46,56,68],[46,70,71],[46,80,80],[47,0,0],[47,42,50],[47,56,68],[48,0,0],[48,38,43],[48,57,66],[49,0,0],[49,34,41],[49,61,67],[49,69,69],[49,71,71],[50,0,0],[50,28,40],[50,46,46],[50,60,64],[50,66,72],[51,0,0],[51,21,23],[51,28,37],[51,59,64],[51,68,72],[51,74,75],[52,0,0],[52,19,23],[52,28,34],[52,59,65],[52,67,69],[52,71,72],[52,74,76],[53,0,0],[53,17,23],[53,28,30],[53,60,65],[53,68,69],[53,74,75],[54,0,0],[54,17,21],[54,59,64],[55,0,0],[55,17,20],[55,30,30],[55,60,60],[56,0,0],[56,17,20],[57,0,80]].freeze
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
      if PaldeaAtlasRedMaskP33Map8036QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP33Map8036QA::MAP
          PaldeaAtlasRedMaskP33Map8036QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p33_8036_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP33Map8036QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P33_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P33_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP33Map8036QA.bind!
