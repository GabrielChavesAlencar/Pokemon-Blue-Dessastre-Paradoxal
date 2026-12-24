# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasWestOneDryTerraceP20QA
  MAP=8018
  SIZE=[143,81].freeze
  GROUPS=[[[[35,4],[36,4],[36,5],[36,6],[37,4],[37,5],[37,6],[38,4],[38,5],[38,6],[39,4],[39,5],[39,6],[40,4],[40,5],[40,6],[40,7],[40,8],[40,9],[41,4],[41,6],[41,7],[41,8],[41,9],[42,7],[42,8],[43,7],[43,8],[44,7],[44,8],[45,8]],[[46,8]],[[34,4],[35,3],[35,5],[35,6],[36,3],[36,7],[37,3],[37,7],[38,3],[38,7],[39,3],[39,7],[39,8],[39,9],[40,3],[40,10],[41,3],[41,5],[41,10],[42,4],[42,6],[42,9],[43,6],[43,9],[44,6],[44,9],[45,7],[45,9]]],[[[79,48],[80,46],[80,47],[80,48],[80,49]],[[80,50]],[[78,48],[79,46],[79,47],[79,49],[80,45],[81,46],[81,47],[81,48],[81,49]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={2=>[46,5,"Paldea: West Province One trail to Cascarrafa [QA]"].freeze}.freeze
  PINS={"Data/blue-paldea-opening/Map8018.rxdata"=>"154aa0166136e6bc784656ff73c87f991c13f12e42605e0ccfee0d7e887f01c7","Data/blue-paldea-integrated-qa/PaldeaFreeWalkWestOneQA.rb"=>"d7b6ffb7a8061873091adcf75c578865b68aaf54154a7d894bc7ab240ecf0bf6","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Graphics/Pictures/PaldeaApproved8018/002.png"=>"1e14681f8b28583af65a6f85b85bad1e409a57d5bdfd24c4b863bebc34c655a6","Graphics/Pictures/PaldeaApproved8018/022.png"=>"ece025bff355d65951cc0c5eb38e5bfa014eea744dad84307deae3ec079b4436","Graphics/Pictures/PaldeaApproved8018/023.png"=>"d22ddec58903d4b3a0aad7a8d0f42b054c7ebb2de31143f3dfdd077901710b5f","Graphics/Pictures/PaldeaApproved8018/029.png"=>"381c20fcb7ed1f4c7075a8d0484d3d6ce9c245c4cf72eac8f35c337bed01ffbd","Graphics/Pictures/PaldeaApproved8018/030.png"=>"872644d153c89178a571fe546866f7141623d73a3d6e8455074470244cc4e680"}.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,sig| e=raw.events[i]; e && [e.x,e.y,e.name]==sig}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    data=raw.data
    tile=proc{|x,y| [data[x,y,0],data[x,y,1],data[x,y,2]]}
    planned=[]
    GROUPS.each do |cells,anchors,rim|
      next unless anchors.all?{|x,y| tile.call(x,y)==OPEN} &&
        rim.all?{|x,y| tile.call(x,y)==CLOSED}
      next if occupied.any?{|e| cells.any?{|x,y| (e.x-x).abs+(e.y-y).abs<=2}}
      now=cells.map{|x,y| tile.call(x,y)}
      next if now.all?{|v| v==OPEN}
      next unless now.all?{|v| v==CLOSED}
      planned.concat(cells)
    end
    written=[]
    begin
      planned.each do |x,y|
        data[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError,ScriptError
      written.reverse_each{|x,y| data[x,y,0]=384}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_P20 map=8018 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P20_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasWestOneDryTerraceP20QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasWestOneDryTerraceP20QA::MAP
          PaldeaAtlasWestOneDryTerraceP20QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|f,h| PaldeaAndroidDisposableProfile.verify!(f,h,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p20_8018_qa,
      proc{|id,raw,role| PaldeaAtlasWestOneDryTerraceP20QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P20_READY map=8018")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P20_DISABLED",e)
    false
  end
end
PaldeaAtlasWestOneDryTerraceP20QA.bind!
