# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8033.
module PaldeaAtlasRedMaskP31Map8033CentroFinoQA
  MAP=8033
  SIZE=[137,40].freeze
  OPEN=[[8,73,73],[9,73,73]].freeze
  BLOCK=[].freeze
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
      if PaldeaAtlasRedMaskP31Map8033CentroFinoQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP31Map8033CentroFinoQA::MAP
          PaldeaAtlasRedMaskP31Map8033CentroFinoQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p31_8033_centrofinoqa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP31Map8033CentroFinoQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P31_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P31_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP31Map8033CentroFinoQA.bind!
