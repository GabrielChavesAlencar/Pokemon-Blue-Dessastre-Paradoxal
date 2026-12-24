# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8020.
module PaldeaAtlasRedMaskP22Map8020CentroFinoQA
  MAP=8020
  SIZE=[85,68].freeze
  OPEN=[[7,58,58],[15,78,78],[16,74,74]].freeze
  BLOCK=[].freeze
  EVENTS={1=>[41,33],2=>[45,43]}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8020.rxdata"=>"02ec9c598faab1b1149162498f123f04b3620f5cddd0979db3621fdeff507a3d","Data/blue-paldea-campaign-android/Role8020.rxdata"=>"2970b28958b4b9bc4daa74221cb137f3cfbcaad31cdc413d1b9801e07658741b","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Graphics/Pictures/PaldeaApproved8020/000.png"=>"6ad9478ab2c8bf46a321c123824652020c22204ba142bd68fbaa8afc55b72b53","Graphics/Pictures/PaldeaApproved8020/001.png"=>"43733a69ac0a96256ede47a82bf3e39a865f425c3b45e88e6b763fa2f3d3307c","Graphics/Pictures/PaldeaApproved8020/002.png"=>"1331d90f73cbbe22531875679ff32d3bc271468ee5848052fc3a386c20f06f2e","Graphics/Pictures/PaldeaApproved8020/003.png"=>"1e7d4c0686b105be6d99234df74ae2a089ebf93df783db332fa3dc78def8e146","Graphics/Pictures/PaldeaApproved8020/004.png"=>"c264ec47d7122eabbb6874c903885f1df3e31dddf1eb98bc343c5a97da78b2ad","Graphics/Pictures/PaldeaApproved8020/005.png"=>"ec7e20dbe1d7d300c6ee7e28010e82a0f0036e124f8f87e2c4e51162ba947a9b","Graphics/Pictures/PaldeaApproved8020/006.png"=>"00f0046b0bfc9afe089e37ab4e66fc68ca6e9815050829c648817dcd891421f9","Graphics/Pictures/PaldeaApproved8020/007.png"=>"3519edd5a022b70626eb8686381b8788025b792672e2a1d6d4748b046ecdb4fb","Graphics/Pictures/PaldeaApproved8020/008.png"=>"58d23e2eab1fd193ef726ed82a2c1d623653554209d8f7219a1d80344f7e6788","Graphics/Pictures/PaldeaApproved8020/009.png"=>"c84bc7beaf2440b7cebe1d7f9f6bcf8677466f07d13ddf24076a89839044a2ca","Graphics/Pictures/PaldeaApproved8020/010.png"=>"9d33496495f2b0ad79a838a04ef52a426a4616ba7778f35f14793c2947a360ab","Graphics/Pictures/PaldeaApproved8020/011.png"=>"14afd69eaa708dd17e1378fb3493503f6042f73bc72eb4f0f0ff7fd384c7ab5e","Graphics/Pictures/PaldeaApproved8020/012.png"=>"e730af6b73a61a925fdf9f4e8562c14e521e1af49502c439670fb3991b906bbd","Graphics/Pictures/PaldeaApproved8020/013.png"=>"55fba7e338c7b3f593695a9c724990db8f83a17570d0d45b18102edf67f3e54a","Graphics/Pictures/PaldeaApproved8020/014.png"=>"f1e4284114dd5755254ef46461362a5af73eb50b89855b79976839544f19a966","Graphics/Pictures/PaldeaApproved8020/015.png"=>"dde7f9d8ce555b69e81e3c3922f63996115084afdc6a49d338fd915196009c95","Graphics/Pictures/PaldeaApproved8020/016.png"=>"8cddbf9a29852479b99b31b4c092ca517ffab781387e04e8d66332a7d14b8b16","Graphics/Pictures/PaldeaApproved8020/017.png"=>"dd9ac8a35ad5f227f799eb66fb6e55e960ebe45a407b6c9048a54d8fb75c3db9","Graphics/Pictures/PaldeaApproved8020/018.png"=>"082d9a57ba78732acfa144449bb6c9b23643e8eb6c20bf89b447e61c99c3aece","Graphics/Pictures/PaldeaApproved8020/019.png"=>"ea1f9b38f8831cc0bb2e5fa18db3d12bf7d21f1829c5eb058206d99f6999f32f","Graphics/Pictures/PaldeaApproved8020/020.png"=>"71c27f4341e6bd2ec60951051b09d02f8e3a77762a85a804dc0c24aa72fdc169","Graphics/Pictures/PaldeaApproved8020/021.png"=>"6b01c965bb5186c226598df0af909f4e3e4841cfa963c206bb0fcafcf94ddc74","Graphics/Pictures/PaldeaApproved8020/022.png"=>"dbf91e7691ef2ee7520e041321ea21cee2e8f42938c34d511db7f46514863b66","Graphics/Pictures/PaldeaApproved8020/023.png"=>"882900420fc43825e585df7c90d685c6afcd1f1ac2495067e732afe8f4f250dd","Graphics/Pictures/PaldeaApproved8020/024.png"=>"90d9c9cb198164d6ce8366a33900e2a87b0d29115f959efc1cdb0baf8b8dce62","Graphics/Pictures/PaldeaApproved8020/025.png"=>"dde706826ceb7b8d45574afdd8b68c08c934e9ea33ffd05f38709052383c7ef7","Graphics/Pictures/PaldeaApproved8020/026.png"=>"19f535609b93ac746eabe076e3f7d4188e217c870c5b53a5ab144b27d7401c24","Graphics/Pictures/PaldeaApproved8020/027.png"=>"c61beb862c4c15eb935a422fdb50599448c1ce85d8f8b04d0630a68c4acea542","Graphics/Pictures/PaldeaApproved8020/028.png"=>"c8b9b935ea3c3e5de743bde3d871d4c16023f9301395ead91d94d9dad2106c14","Graphics/Pictures/PaldeaApproved8020/029.png"=>"3e3f9e0955cf778efc47ab25736d2701a45e2ddc378c860119d6de5b72f7150e","Data/blue-paldea-integrated-qa/PaldeaFreeWalkWestTwoThreeQA.rb"=>"93399d6357533af34fae0f41b08a1a6f7ea12851c98784b325e1c5b2fb8964f5","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P22 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P22_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP22Map8020CentroFinoQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP22Map8020CentroFinoQA::MAP
          PaldeaAtlasRedMaskP22Map8020CentroFinoQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p22_8020_centrofinoqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP22Map8020CentroFinoQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P22_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P22_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP22Map8020CentroFinoQA.bind!
