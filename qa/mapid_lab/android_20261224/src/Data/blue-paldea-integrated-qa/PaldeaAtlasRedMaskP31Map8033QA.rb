# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8033.
module PaldeaAtlasRedMaskP31Map8033QA
  MAP=8033
  SIZE=[137,40].freeze
  OPEN=[[4,66,67],[4,69,76],[4,78,88],[5,65,88],[6,65,88],[7,65,78],[7,80,88],[8,65,72],[8,81,88],[8,100,132],[9,50,50],[9,65,72],[9,81,88],[9,100,132],[10,46,46],[10,48,50],[10,65,88],[10,100,107],[10,109,110],[10,112,113],[10,115,116],[10,118,132],[11,65,89],[11,100,107],[11,109,110],[11,112,113],[11,115,116],[11,118,132],[12,65,76],[12,78,88],[12,100,132],[13,65,76],[13,78,88],[13,100,132],[14,65,88],[14,100,132],[15,17,19],[15,65,88],[15,100,132],[16,14,28],[16,30,40],[16,66,88],[16,100,132],[17,13,41],[17,66,76],[17,78,88],[17,100,132],[18,12,41],[18,78,83],[18,100,132],[19,13,41],[19,100,132],[20,15,42],[20,100,132],[21,16,42],[22,16,42],[23,16,42],[24,16,43],[25,16,43],[26,17,42],[27,18,38],[28,17,38],[29,16,16],[29,18,38],[30,15,15],[30,22,38],[31,22,38],[32,22,38],[33,22,38],[34,22,40],[34,44,44],[35,13,13],[35,21,41],[35,43,44],[36,13,13],[36,20,44],[37,13,13],[37,19,45],[38,13,13],[38,18,26],[38,28,45],[39,16,21],[39,26,26],[39,28,30],[39,36,45]].freeze
  BLOCK=[[0,0,57],[0,64,89],[0,96,136],[1,0,57],[1,64,89],[1,96,136],[2,0,57],[2,64,89],[2,96,136],[3,0,57],[3,64,76],[3,78,89],[3,96,115],[3,117,136],[4,0,57],[4,64,65],[4,68,68],[4,89,89],[4,96,115],[4,117,136],[5,0,57],[5,64,64],[5,89,89],[5,96,115],[5,117,136],[6,0,57],[6,64,64],[6,89,89],[6,96,115],[6,117,136],[7,0,49],[7,51,57],[7,64,64],[7,79,79],[7,89,89],[7,96,115],[7,117,136],[8,0,49],[8,51,57],[8,64,64],[8,74,80],[8,89,89],[8,96,99],[8,133,136],[9,0,49],[9,51,57],[9,64,64],[9,74,80],[9,89,89],[9,96,99],[9,133,136],[10,0,45],[10,51,57],[10,64,64],[10,89,89],[10,96,99],[10,133,136],[11,0,45],[11,48,57],[11,64,64],[11,96,99],[11,133,136],[12,0,57],[12,64,64],[12,89,89],[12,96,99],[12,133,136],[13,0,57],[13,64,64],[13,89,89],[13,96,99],[13,133,136],[14,0,57],[14,64,64],[14,89,89],[14,96,99],[14,133,136],[15,0,16],[15,20,28],[15,30,57],[15,64,64],[15,89,89],[15,96,99],[15,133,136],[16,0,13],[16,41,57],[16,64,65],[16,89,89],[16,96,99],[16,133,136],[17,0,12],[17,42,57],[17,64,65],[17,89,89],[17,96,99],[17,133,136],[18,0,11],[18,42,57],[18,64,76],[18,84,89],[18,96,99],[18,133,136],[19,0,12],[19,42,57],[19,96,99],[19,133,136],[20,0,14],[20,43,57],[20,96,99],[20,133,136],[21,0,15],[21,43,57],[21,96,115],[21,117,136],[22,0,15],[22,43,57],[22,96,115],[22,117,136],[23,0,15],[23,43,57],[23,96,115],[23,117,136],[24,0,15],[24,44,57],[24,96,115],[24,117,136],[25,0,15],[25,44,57],[25,96,115],[25,117,136],[26,0,16],[26,43,57],[27,0,17],[27,39,57],[28,0,16],[28,39,57],[29,0,15],[29,17,17],[29,39,57],[30,0,14],[30,16,21],[30,39,57],[31,0,21],[31,39,57],[32,0,21],[32,39,57],[33,0,21],[33,39,57],[34,0,21],[34,41,43],[34,45,57],[35,0,12],[35,14,20],[35,42,42],[35,45,57],[36,0,12],[36,14,19],[36,45,57],[37,0,12],[37,14,18],[37,46,57],[38,0,12],[38,14,17],[38,46,57],[39,0,15],[39,22,25],[39,31,35],[39,46,57]].freeze
  EVENTS={1=>[27,39],2=>[29,15],3=>[77,18],4=>[77,3],5=>[116,25],6=>[116,3],7=>[47,11],8=>[108,10],9=>[111,10],10=>[114,10],11=>[117,10],12=>[77,12],13=>[50,7]}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8033.rxdata"=>"5ab6f23757dbb6f9aea7e883d6cf39588d98a34fe1c9d1e8565b6e7bf93d2ef3","Data/blue-paldea-integrated-qa/PaldeaFreeWalkLiga8033QA.rb"=>"b14fc29c4ebffc83d1d2a4b4119cca844b220372525f795709dda523d386d883","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8033.rxdata"=>"b8b95349f0246ee56a6d621063848b8e02efc80afd2424ab1cc5175051fc7a6e","Graphics/Pictures/PaldeaApproved8033/000.png"=>"6d6e38f46f2f4ebc6757dd429c92df900baed5b8a3684cf971e42629c12d0751","Graphics/Pictures/PaldeaApproved8033/001.png"=>"1136f4c03d16ce2fedbc1f7912cf2b8e53e9bef757c72ea1aaa05839a89e8485","Graphics/Pictures/PaldeaApproved8033/002.png"=>"0b4e02ecdd3cdf4ac302006d371364f89c0a4448f2cc85c57f8dbcbd8b3040fe","Graphics/Pictures/PaldeaApproved8033/003.png"=>"d72641e658662dae31dbd39dbcef3eb72c24994f3bea44891c893f5a5f2e33ed","Graphics/Pictures/PaldeaApproved8033/004.png"=>"49cb107494302a6d89ec46d1cbbb90dc00bb36393450712c3193261ac276f506","Graphics/Pictures/PaldeaApproved8033/005.png"=>"9a73219d388863cb69261a0074048c74bfaf94bcd0e437418f2564a71ed959b0","Graphics/Pictures/PaldeaApproved8033/006.png"=>"377fa221ca08936429a027fe098cb9666a60b1d853a456f7b50036ce85267cad","Graphics/Pictures/PaldeaApproved8033/007.png"=>"e478d20c59c3d6c58bae6b2151d518c86b0921635ada2bfe3e2761f243dd5ab3","Graphics/Pictures/PaldeaApproved8033/008.png"=>"f470283288105feebdfe4e1d55e47e50b35e5214a585877f0e0ed1485dac3ff8","Graphics/Pictures/PaldeaApproved8033/009.png"=>"4c969d8d3bb8428afd778494f7eec5c7775ad01aca9bd8d9362e1f94761383f5","Graphics/Pictures/PaldeaApproved8033/010.png"=>"7a607d505fb8c99dbc489324fc7bf72a679c1be620569206580ed9d3da578959","Graphics/Pictures/PaldeaApproved8033/011.png"=>"a1a5992739ca590f34cab0b13d5f528564804ebf88b55500a4f7482641cc4f67","Graphics/Pictures/PaldeaApproved8033/012.png"=>"f7ed92cbad8074cfc2f786d6824152a6db133d85770078291e7d0f411d8979df","Graphics/Pictures/PaldeaApproved8033/013.png"=>"6c941f93e5cd0b8771e99fd614856c3851cbc978f711f6e72e6a917ed9f6fa2d","Graphics/Pictures/PaldeaApproved8033/014.png"=>"0fdeda115b2c3a66c930aa28aa315adc44bc81463ebb69662740f7585a724410","Graphics/Pictures/PaldeaApproved8033/015.png"=>"5be0a65f0a54f6202c2020cd70ccbc00bdd23bfd3a72ac1ccef5d92ff923736b","Graphics/Pictures/PaldeaApproved8033/016.png"=>"5f424a17efc1f96ab783e82617a233088bf162ca00233e4f042a9280ac21b5a6","Graphics/Pictures/PaldeaApproved8033/017.png"=>"b113a1b324eaf34c8969945c18ba7b3dd92ae532edd5e506d079dc6211a7d47d","Graphics/Pictures/PaldeaApproved8033/018.png"=>"990597f5ef52681cb4b8f42b431538dadb43c75811faaafd38e8cf82b4ac7f32","Graphics/Pictures/PaldeaApproved8033/019.png"=>"44b79b9192b551e8ce7b2676019d1098ba0b26c421621b656908903d2ef4fa9b","Graphics/Pictures/PaldeaApproved8033/020.png"=>"05c3ff3d6550837cc623c19ac31ba6fc149c8828bbc92698a889304a42f9151b","Graphics/Pictures/PaldeaApproved8033/021.png"=>"9356b66fbe49d210cdc08b134544be3e50ef9f92219b9e061c8a68d16e669d2f"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P31 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P31_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP31Map8033QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP31Map8033QA::MAP
          PaldeaAtlasRedMaskP31Map8033QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p31_8033_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP31Map8033QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P31_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P31_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP31Map8033QA.bind!
