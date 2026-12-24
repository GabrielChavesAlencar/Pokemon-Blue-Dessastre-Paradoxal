# frozen_string_literal: true
# Paldea base: red collision tiles from final atlas p43; visual art and portals untouched.
module PaldeaAtlasAreaZeroP43QA
  MAP=8051
  WIDTH=83
  HEIGHT=61
  ROW_BYTES=11
  PINS={"Data/blue-paldea-campaign-android/Map8051.rxdata"=>"bbe50475099080b4fcbd3e8c5f8678336f5c4b7731c9db11a7d1a243031e0698","Data/blue-paldea-campaign-android/Role8051.rxdata"=>"d8d14b8d35aa78451a0fcfb490f3dc494fa83eab4a11b50da5606f9edd2e1996","Data/blue-paldea-campaign-android/Info8051.rxdata"=>"c4f2e92176af3c44dfd476ca3582c5da29eb0a6fe393292e97e2c91c53524e03","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8"}.freeze
  CLOSED=384
  OPEN=385
  PDF_RED=["ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07f81f000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000000000002100800000000000000040000000c0070000000016100038010000000000000106000000f004000000800000000000020600000000000000008000000000000000000018400000000000300300084002000000000078200000003f000000000068000001003f000000000038002400003f000000000000000000803f000000000000000000801f000000000000000000801e000000000000000000c01b0000000000001800e0c00f0000000000006800a0c00f000000001f00000000780d000000807f000078e0ff07000000c07f00000ee0ff07000000c03f000081f0ff07000000e03ffc0000c0ff03000000f01ffe07bc00fc03000000f80ffe033800fe07000000fc03e20100001f070000013c08030000f80f000000011e00000000fc0f0000000106f0010000fc000000000100800000000c00400000010000000000020040000001000000000f000260000001000000f0070002c1000000000000fc07000cc00000000000007f00001ee10000001002f81f801f06e00000000080f11f803f11e0000000006080bf010000f000000000008083010008f000000004020003000000f90004000000000300000078000400080000020000003800040000140002000000120004008226e8030000000000040080efff0100000000000000f8fffe0000e00000000400c0ff7f0000f0010000040000fc060000f003000004000000000000000000000400000000000000000000000700002000000000000004"].pack("H*").freeze
  ORIGINAL=["ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffff3fffffffffff07ffffffff3ffeffffffff07ffffffff3ffcffffffff07ffffffff3ff8ffffffff07ffffffff7fe0ffffffff07ffffffffff00ffffffff07ffffffffff01f8ffffff07ffffffffff0ff0ffffff07ffffffffffffffffffff07ffffffffffffffffffff07ffffffffffffffffffff07"].pack("H*").freeze
  EVENTS={1=>[51,57,"Paldea: Area Zero gate_out [QA]"],2=>[50,56,"Paldea: Area Zero lab_in [QA]"],3=>[49,57,"Paldea: Area Zero station_1_in [QA]"],4=>[48,56,"Paldea: Area Zero station_2_in [QA]"],5=>[47,57,"Paldea: Area Zero station_3_in [QA]"],6=>[47,55,"Paldea: Area Zero station_4_in [QA]"]}.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.red?(mask,x,y)
    (mask.getbyte(y*ROW_BYTES+x/8)&(1<<(x%8)))!=0
  end
  def self.apply!(id,rpg,role,live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) &&
      PaldeaIntegrated.zoom(id)==1 && rpg.is_a?(RPG::Map) &&
      [rpg.width,rpg.height]==[WIDTH,HEIGHT]
    return false unless role && (role.passages[CLOSED]&15)==15 &&
      (role.passages[OPEN]&15)==0 && role.priorities[CLOSED]==0 &&
      role.priorities[OPEN]==0 && role.terrain_tags[CLOSED]==0 && role.terrain_tags[OPEN]==0
    return false unless EVENTS.all?{|i,sig| e=rpg.events[i]; e && [e.x,e.y,e.name]==sig}
    table=rpg.data
    occupied={}
    rpg.events.each_value{|v|occupied[[v.x,v.y]]=true}
    live.events.each_value{|v|occupied[[v.x,v.y]]=true} if live
    plan=[]
    HEIGHT.times do |y|
      WIDTH.times do |x|
        cur=table[x,y,0]
        was=red?(ORIGINAL,x,y) ? CLOSED : OPEN
        want=red?(PDF_RED,x,y) ? CLOSED : OPEN
        return false unless table[x,y,1]==0 && table[x,y,2]==0 && (cur==was || cur==want)
        next if cur==want
        return false if occupied[[x,y]]
        plan << [x,y,cur,want]
      end
    end
    committed=[]
    begin
      plan.each do |x,y,cur,want|
        table[x,y,0]=want
        committed << [x,y,cur]
      end
    rescue StandardError,ScriptError
      committed.reverse_each{|x,y,cur|table[x,y,0]=cur}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_P43 map=8051 adjusted=#{committed.length}") unless committed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P43_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasAreaZeroP43QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasAreaZeroP43QA::MAP
          PaldeaAtlasAreaZeroP43QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|f,h|PaldeaAndroidDisposableProfile.verify!(f,h,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p43_8051_qa,
      proc{|id,rpg,role|PaldeaAtlasAreaZeroP43QA.apply!(id,rpg,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P43_READY map=8051")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P43_DISABLED",e)
    false
  end
end
PaldeaAtlasAreaZeroP43QA.bind!
